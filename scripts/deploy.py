"""Upload the generated site to hoster.by over FTPS or SFTP.

The script never stores credentials: pass them through environment variables
or enter them interactively. It does not delete remote files.

Usage:
    python scripts/deploy.py --dry-run
    python scripts/deploy.py
    python scripts/deploy.py --indexnow
    python scripts/deploy.py --protocol sftp --remote-dir /public_html

Environment:
    STACKLIGHT_HOST        FTP/SFTP server, e.g. ftp.stacklight.by
    STACKLIGHT_USER        hosting account login
    STACKLIGHT_PASS        password (optional; otherwise asked interactively)
    STACKLIGHT_PORT        21 for FTPS, 22 for SFTP
    STACKLIGHT_REMOTE_DIR  site root; hoster.by uses /public_html by default
    STACKLIGHT_PROTOCOL    ftps (default) or sftp
    STACKLIGHT_KNOWN_HOSTS optional known_hosts file for SFTP host-key checks

SFTP needs paramiko: ``pip install paramiko``. FTPS uses the standard library.
FTPS certificates and SFTP host keys are verified; the script never disables TLS
or host-key checks. Add the server key to known_hosts before the first SFTP run.
"""
from __future__ import annotations

import argparse
import ftplib
import getpass
import os
import ssl
import subprocess
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from build import API_FILES, is_link, is_release_file  # noqa: E402

DEFAULT_DOCS = ROOT / "dist"
DEFAULT_REMOTE_DIR = "/public_html"


def human_size(size: int) -> str:
    value = float(size)
    for unit in ("Б", "КБ", "МБ", "ГБ"):
        if value < 1024 or unit == "ГБ":
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} ГБ"


def collect_files(docs: Path) -> list[Path]:
    if not docs.is_dir():
        raise SystemExit(f"Нет папки {docs}. Сначала выполните: python build.py")
    for required in ("index.html", ".htaccess", "404.html", "api/admin.php"):
        if not (docs / required).is_file():
            raise SystemExit(f"В {docs} нет {required}. Сначала выполните: python build.py")
    for name in API_FILES:
        if not (docs / "api" / name).is_file():
            raise SystemExit(f"В production-сборке нет api/{name}. Пересоберите сайт.")
    files = []
    for path in sorted(docs.rglob("*")):
        if is_link(path):
            raise SystemExit(f"В сборке найдена ссылка: {path}")
        if not path.is_file():
            continue
        relative = path.relative_to(docs)
        if not is_release_file(relative):
            raise SystemExit(f"Файл отсутствует в списке ресурсов для публикации: {relative}")
        files.append(path)
    return files


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def ask(value: str, prompt: str, *, secret: bool = False) -> str:
    if value:
        return value
    if not sys.stdin.isatty():
        raise SystemExit(f"Не задано значение: {prompt.strip()}")
    if secret:
        return getpass.getpass(prompt)
    return input(prompt).strip()


def ensure_ftp_dir(ftp: ftplib.FTP, remote_dir: str) -> None:
    parts = [part for part in remote_dir.strip("/").split("/") if part]
    current = ""
    for part in parts:
        current += "/" + part
        try:
            ftp.mkd(current)
        except ftplib.error_perm:
            pass
    try:
        ftp.cwd(remote_dir)
    except ftplib.error_perm as exc:
        raise SystemExit(
            f"Не удалось перейти в {remote_dir}: {exc}\n"
            "Проверьте путь в панели hoster.by. Если FTP-логин уже открывается "
            "в public_html, укажите --remote-dir /"
        ) from exc


def connect_ftp(host: str, port: int, user: str, password: str) -> ftplib.FTP_TLS:
    ftp = ftplib.FTP_TLS(context=ssl.create_default_context(), timeout=45)
    ftp.encoding = "utf-8"
    ftp.connect(host, port)
    ftp.login(user, password)
    ftp.prot_p()
    ftp.set_pasv(True)
    return ftp


def upload_ftp(
    ftp: ftplib.FTP,
    files: list[Path],
    docs: Path,
    remote_dir: str,
    *,
    verbose: bool,
) -> tuple[int, int]:
    parents = sorted(
        {
            str(PurePosixPath(remote_dir) / path.relative_to(docs).parent)
            for path in files
            if path.relative_to(docs).parent != Path(".")
        }
    )
    for directory in parents:
        ensure_ftp_dir(ftp, directory)
    ftp.cwd(remote_dir)

    uploaded = 0
    total = 0
    count = len(files)
    for index, path in enumerate(files, start=1):
        relative = path.relative_to(docs).as_posix()
        remote = str(PurePosixPath(remote_dir) / relative)
        with path.open("rb") as handle:
            ftp.storbinary(f"STOR {remote}", handle)
        size = path.stat().st_size
        uploaded += 1
        total += size
        if verbose or index == count or index % 25 == 0:
            print(f"[{index:>3}/{count}] {relative} — {human_size(size)}")
    return uploaded, total


def sftp_makedirs(sftp, remote_dir: str) -> None:
    parts = [part for part in remote_dir.strip("/").split("/") if part]
    current = ""
    for part in parts:
        current += "/" + part
        try:
            sftp.stat(current)
        except IOError:
            sftp.mkdir(current)
    try:
        sftp.chdir(remote_dir)
    except IOError as exc:
        raise SystemExit(f"Не удалось перейти в {remote_dir}: {exc}") from exc


def upload_sftp(
    host: str,
    port: int,
    user: str,
    password: str,
    files: list[Path],
    docs: Path,
    remote_dir: str,
    *,
    verbose: bool,
) -> tuple[int, int]:
    try:
        import paramiko
    except ImportError:
        raise SystemExit("Для SFTP установите paramiko: pip install paramiko") from None

    client = paramiko.SSHClient()
    client.load_system_host_keys()
    known_hosts = env("STACKLIGHT_KNOWN_HOSTS")
    if known_hosts:
        client.load_host_keys(known_hosts)
    client.set_missing_host_key_policy(paramiko.RejectPolicy())

    sftp = None
    try:
        try:
            client.connect(
                host,
                port=port,
                username=user,
                password=password,
                timeout=45,
                banner_timeout=45,
                auth_timeout=45,
                look_for_keys=False,
                allow_agent=False,
            )
        except paramiko.SSHException as exc:
            raise SystemExit(
                f"Не удалось проверить SSH-ключ {host}: {exc}\n"
                "Добавьте ключ сервера в known_hosts или укажите файл в "
                "STACKLIGHT_KNOWN_HOSTS. Пример: ssh-keyscan -H "
                f"{host} >> ~/.ssh/known_hosts"
            ) from exc

        sftp = client.open_sftp()
        parents = sorted(
            {
                str(PurePosixPath(remote_dir) / path.relative_to(docs).parent)
                for path in files
                if path.relative_to(docs).parent != Path(".")
            },
            key=lambda value: value.count("/"),
        )
        for directory in parents:
            sftp_makedirs(sftp, directory)
        sftp.chdir(remote_dir)

        uploaded = 0
        total = 0
        count = len(files)
        for index, path in enumerate(files, start=1):
            relative = path.relative_to(docs).as_posix()
            remote = str(PurePosixPath(remote_dir) / relative)
            sftp.put(str(path), remote)
            size = path.stat().st_size
            uploaded += 1
            total += size
            if verbose or index == count or index % 25 == 0:
                print(f"[{index:>3}/{count}] {relative} — {human_size(size)}")
        return uploaded, total
    finally:
        if sftp is not None:
            sftp.close()
        client.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Выгрузка dist/ на hoster.by")
    protocol = env("STACKLIGHT_PROTOCOL", "ftps")
    parser.add_argument("--protocol", choices=("ftps", "sftp"), default=protocol)
    parser.add_argument("--host", default=env("STACKLIGHT_HOST"))
    parser.add_argument("--user", default=env("STACKLIGHT_USER"))
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--remote-dir", default=env("STACKLIGHT_REMOTE_DIR", DEFAULT_REMOTE_DIR))
    parser.add_argument("--docs", default=str(DEFAULT_DOCS))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--indexnow", action="store_true", help="submit sitemap URLs to IndexNow after upload")
    args = parser.parse_args()
    if args.protocol not in ("ftps", "sftp"):
        parser.error("STACKLIGHT_PROTOCOL должен быть ftps или sftp")

    docs = Path(args.docs).resolve()
    files = collect_files(docs)
    total_size = sum(path.stat().st_size for path in files)
    port = args.port or int(env("STACKLIGHT_PORT", "22" if args.protocol == "sftp" else "21"))

    print("Stacklight -> hoster.by")
    print(f"Протокол: {args.protocol.upper()}")
    print(f"Каталог:  {args.remote_dir}")
    print(f"Файлов:   {len(files)} ({human_size(total_size)})")

    if args.dry_run:
        for path in files:
            print(f"  {path.relative_to(docs).as_posix()}")
        print("Dry-run: соединение не открывалось.")
        return 0

    host = ask(args.host, "FTP/SFTP сервер: ")
    user = ask(args.user, "Логин: ")
    password = ask(env("STACKLIGHT_PASS"), "Пароль: ", secret=True)

    print(f"Сервер:   {host}:{port}")
    try:
        if args.protocol == "sftp":
            uploaded, uploaded_size = upload_sftp(
                host, port, user, password, files, docs, args.remote_dir, verbose=args.verbose
            )
        else:
            ftp = connect_ftp(host, port, user, password)
            try:
                uploaded, uploaded_size = upload_ftp(
                    ftp, files, docs, args.remote_dir, verbose=args.verbose
                )
            finally:
                try:
                    ftp.quit()
                except Exception:  # noqa: BLE001 - connection may already be closed
                    ftp.close()
    except Exception as exc:  # noqa: BLE001 - сеть и FTP/SFTP дают разные типы ошибок
        print(f"Ошибка выгрузки: {exc}", file=sys.stderr)
        return 1

    print(f"Готово: {uploaded} файлов, {human_size(uploaded_size)}.")
    print("Проверьте https://stacklight.by/ и код ответа 301 для http/www.")
    if args.indexnow:
        print("IndexNow: отправляю sitemap…")
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "indexnow.py"), "--docs", str(docs)],
            check=False,
        )
        if result.returncode:
            print("IndexNow завершился с ошибкой; сайт уже загружен.", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
