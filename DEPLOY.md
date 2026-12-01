# Публикация Stacklight на hoster.by

> Перед production-деплоем верните в `content/site.json` поле `url` на `https://stacklight.by` и пересоберите сайт: сейчас там стоит адрес GitHub Pages, поэтому `.htaccess` создаётся как заглушка.

Production-сборка — папка `docs/`. Она рассчитана на Apache, PHP 8.1+ и тариф «Лайт»: 5 сайтов, 3 ГБ NVMe, почта на домене и бесплатный Let's Encrypt. Корень сайта на hoster.by — `public_html/` (симлинк `www/`).

## 1. Домен и площадка

1. Зарегистрируйте основной домен и привяжите его к сайту в панели hoster.by.
2. Добавьте зеркала как алиасы того же сайта в ispmanager.
3. Включите Let's Encrypt для основного домена и `www`-версии.
4. DNS: оставьте серверы hoster.by или пропишите A-запись на IP хостинга.

`docs/.htaccess` из сборки делает `http → https`, `www → без www`, перенаправляет зеркала на основной домен, отдаёт `404.html`, включает gzip, кэш и security-заголовки.

## 2. Сборка и проверка

```bash
python build.py
python scripts/check_site.py
python scripts/check_links.py
```

## 3. PHP и API

В панели hoster.by выберите PHP 8.1+ и включите `pdo_sqlite`. Создайте `stacklight-config.php` рядом с `public_html` по образцу `backend/config.example.php`.

Задайте:

- `admin_token` — 24+ случайных символа;
- `ip_salt` — случайная строка;
- `notify_email` — рабочий адрес для уведомлений;
- при необходимости — Telegram-бота.

Если положить файл рядом с сайтом нельзя, используйте `public_html/api/config.php` — он закрыт `.htaccess`.

Права на запись нужны для `stacklight-data/` (API создаст его сам). Не размещайте базу внутри `public_html` без защиты: `.htaccess` в `api/` уже запрещает `.sqlite`, `config.php` и каталоги данных.

## 4. Выгрузка

### FTPS (рекомендуется)

```powershell
$env:STACKLIGHT_HOST="ftp.example.com"
$env:STACKLIGHT_USER="your-login"
$env:STACKLIGHT_REMOTE_DIR="/public_html"
python scripts/deploy.py --dry-run
python scripts/deploy.py
```

Пароль скрипт спросит интерактивно. Его также можно передать через `STACKLIGHT_PASS`, но не храните пароль в репозитории. Если FTP-логин уже открывается внутри `public_html`, укажите `--remote-dir /`.

### SFTP

```powershell
pip install paramiko

# один раз: добавьте ключ сервера в known_hosts
New-Item -ItemType Directory -Force $HOME\.ssh | Out-Null
ssh-keyscan -H ftp.example.com | Out-File -Append -Encoding ascii $HOME\.ssh\known_hosts

python scripts/deploy.py --protocol sftp --port 22 --remote-dir /public_html
```

FTPS проверяет TLS-сертификат, SFTP — SSH-ключ хоста. Скрипт не отключает эти проверки. Если ключ лежит в отдельном файле, укажите `STACKLIGHT_KNOWN_HOSTS`.

Скрипт не удаляет файлы на сервере. Если нужно убрать устаревшие страницы, очистите `public_html` в панели или через SSH перед первой выгрузкой.

## 5. Проверка после выгрузки

- основной домен открывается по HTTPS;
- `http://` и `www` отдают 301 на канонический адрес;
- зеркала отдают 301 на основной домен;
- несуществующая страница показывает `404.html`;
- `sitemap.xml` и `robots.txt` доступны, а `.htaccess` — нет;
- `api/subscribe.php` на GET отдаёт JSON `method_not_allowed`, а не исходник PHP;
- `api/admin.php` открывает вход, `api/config.php` отдаёт 403;
- cookie-баннер появляется до загрузки аналитики;
- «Только необходимое» не включает счётчики;
- «Настройки cookies» в подвале возвращает выбор.

Если сайт отдаёт 500, временно уберите блок `Options -Indexes` из `.htaccess`: на некоторых конфигурациях `AllowOverride` запрещает `Options`.

## 6. Индексация и аналитика

1. **Яндекс.Вебмастер:** добавьте домен, подтвердите meta-тегом, вставьте код в `content/site.json` → `verification.yandex`.
2. **Google Search Console:** то же самое, `verification.google`.
3. Отправьте `sitemap.xml` в обоих сервисах.
4. **Яндекс.Метрика:** создайте счётчик, укажите номер в `monetization.yandexMetrikaId`.
5. **IndexNow:** `build.py` создаёт файл `<indexNowKey>.txt` из `site.json`. После деплоя: `python scripts/indexnow.py --dry-run`, затем `python scripts/indexnow.py`.
6. Заведите почтовый ящик на домене и проверьте приём.

Скрипт IndexNow отправляет sitemap в `api.indexnow.org` (Bing и партнёры) и `yandex.com/indexnow`. Запускайте его только после того, как DNS и HTTPS работают. Не отправляйте весь сайт чаще нескольких раз в неделю — квота ограничена.

## Обновление сайта

```bash
python build.py
python scripts/check_site.py
python scripts/check_links.py
git add -A
git commit -m "content: update catalog"
git push
python scripts/deploy.py --indexnow
```
