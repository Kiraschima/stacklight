"""Download and verify a Stacklight SQLite backup.

The API exposes a consistent snapshot via ``/api/backup.php`` (the endpoint
uses SQLite ``VACUUM INTO``). Configure ``backup_key`` in the server config
and pass it in the ``X-Backup-Key`` header; the key is never put into a URL.

Examples:
    python scripts/backup.py --url https://stacklight.by/api/backup.php
    STACKLIGHT_BACKUP_KEY=... python scripts/backup.py --keep 30
    python scripts/backup.py --from-file stacklight-data/stacklight.sqlite
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_URL = "https://stacklight.by/api/backup.php"


class RejectRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def download(url: str, key: str, target: Path) -> None:
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username is not None or parts.fragment:
        raise SystemExit("Backup URL must be a direct HTTPS endpoint without credentials or a fragment")
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.sqlite3, application/octet-stream",
            "User-Agent": "Stacklight-Backup/1.0",
            "X-Backup-Key": key,
        },
    )
    try:
        opener = urllib.request.build_opener(RejectRedirects())
        with opener.open(request, timeout=120) as response:
            header = response.read(16)
            if header != b"SQLite format 3\x00":
                raise SystemExit("Backup request returned something that is not SQLite")
            with target.open("wb") as handle:
                handle.write(header)
                shutil.copyfileobj(response, handle, length=1024 * 1024)
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"Backup request failed: HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise SystemExit(f"Backup request failed: {exc.reason}") from exc


def verify(path: Path) -> str:
    if not path.is_file() or path.stat().st_size < 512:
        raise SystemExit(f"Backup is empty: {path}")
    with path.open("rb") as handle:
        if handle.read(16) != b"SQLite format 3\x00":
            raise SystemExit(f"Not a SQLite database: {path}")
    # as_uri() percent-encodes spaces and Cyrillic characters, which the
    # sqlite3 URI parser needs on Windows and OneDrive paths.
    uri = f"{path.resolve().as_uri()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    try:
        integrity = conn.execute("PRAGMA integrity_check").fetchone()
        if not integrity or integrity[0] != "ok":
            raise SystemExit(f"Integrity check failed: {integrity}")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        counts = {}
        for table in ("subscribers", "leads", "messages"):
            if table in tables:
                counts[table] = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    except sqlite3.DatabaseError as exc:
        raise SystemExit(f"Cannot open backup: {exc}") from exc
    finally:
        conn.close()
    details = ", ".join(f"{name}={count}" for name, count in sorted(counts.items()))
    return details or "no application tables yet"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=os.environ.get("STACKLIGHT_BACKUP_URL", DEFAULT_URL))
    parser.add_argument("--key", default=os.environ.get("STACKLIGHT_BACKUP_KEY", ""))
    parser.add_argument("--from-file", type=Path, help="verify an existing local file instead of downloading")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "backups")
    parser.add_argument("--keep", type=int, default=30, help="delete .sqlite backups older than N days")
    args = parser.parse_args()

    if args.from_file:
        details = verify(args.from_file)
        print(f"OK {args.from_file} ({details})")
        return 0

    if not args.key:
        raise SystemExit(
            "Set STACKLIGHT_BACKUP_KEY or pass --key. The key is configured as backup_key on the server."
        )

    args.out_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    target = args.out_dir / f"stacklight-{stamp}.sqlite"
    fd, temp_name = tempfile.mkstemp(prefix=".stacklight-backup-", suffix=".tmp", dir=args.out_dir)
    os.close(fd)
    temp = Path(temp_name)
    try:
        download(args.url, args.key, temp)
        details = verify(temp)
        temp.replace(target)
        target.chmod(0o600)
    finally:
        temp.unlink(missing_ok=True)

    removed = 0
    cutoff = dt.datetime.now().timestamp() - max(1, args.keep) * 86400
    for old in args.out_dir.glob("stacklight-*.sqlite"):
        if (
            re.fullmatch(r"stacklight-\d{8}-\d{6}(?:-\d{6})?\.sqlite", old.name)
            and not old.is_symlink()
            and old.is_file()
            and old.stat().st_mtime < cutoff
        ):
            old.unlink(missing_ok=True)
            removed += 1

    print(f"OK {target} ({details}); removed_old={removed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
