# Stacklight API

Небольшой backend для форм сайта: подписка на рассылку с двойным подтверждением,
заявки на внедрение AI и сообщения из контактов. Это PHP 8.1+ приложение без
фреймворка и Composer: на hoster.by достаточно включённых `pdo_sqlite` и
`mbstring`, остальное — стандартные расширения PHP.

## Что умеет

- `POST /api/subscribe.php` — подписка `{email}`. По умолчанию отправляет письмо
  подтверждения (double opt-in), после перехода по ссылке — приветственное
  письмо. Ответ не раскрывает, был ли адрес подписан раньше; повторная заявка
  не перезаписывает источник уже подтверждённой подписки.
- `GET /api/confirm.php?token=...` — страница подтверждения, `POST /api/confirm.php` — подтверждение подписки. Ссылка живёт 48 часов.
- `GET|POST /api/unsubscribe.php?token=...` — GET показывает кнопку подтверждения,
  статус меняется только по POST (включая `List-Unsubscribe-Post`), поэтому
  почтовые сканеры не отписывают людей.
- `POST /api/lead.php` — заявка `{name, contact, consent, task, budget, timeline, message}`.
- `POST /api/contact.php` — сообщение `{name, email, topic, message}`.
- `POST /api/metrics.php` — событие сайта `{"event":"..."}` после согласия на аналитику.
- `GET /api/admin.php` — панель: заявки, сообщения, подписчики, смена статуса,
  статистика по дням, экспорт JSON (POST с CSRF). Пароль + опциональная 2FA (TOTP), сессия
  HttpOnly/SameSite=Strict.
- `GET /api/health.php` — проверка БД и прав на запись для UptimeRobot.
- `GET /api/backup.php` с заголовком `X-Backup-Key` — согласованный снимок SQLite
  (`VACUUM INTO`). Ключ в URL не принимается.
- `GET /api/cron.php` с заголовком `X-Cron-Key` — приветственная серия писем
  (шаги 2 и 3). В ответе только счётчики, без адресов.
- SQLite-хранилище, rate limit по IP, honeypot, проверка Origin, лимит размера
  запроса, уведомления на email и/или в Telegram.

Все ответы API — JSON. Успех: `{"ok": true, ...}`. Ошибка: `{"ok": false, "error":
"code", "message": "..."}`. API отдаёт `X-Robots-Tag: noindex, nofollow` и
закрыт в `robots.txt`.

## Структура

```
backend/
  lib.php              общие функции, конфиг, SQLite, миграции, письма, TOTP
  subscribe.php        подписка и double opt-in
  confirm.php          подтверждение подписки
  unsubscribe.php      отписка
  lead.php             заявки
  contact.php          сообщения
  metrics.php          дневные счётчики сайта
  admin.php            панель, 2FA и экспорт
  cron.php             приветственная серия
  health.php           health-check
  backup.php           снимок SQLite
  reset_2fa.php        сброс 2FA из CLI
  config.example.php   пример конфигурации
```

`build.py` копирует рабочие PHP-файлы в `dist/api/` при сборке для хостинга. Образец конфигурации находится в `backend/config.example.php`.

## Установка на hoster.by

1. В панели включите поддерживаемую версию PHP и расширения `pdo_sqlite`, `mbstring`, `openssl`.
2. Задайте `STACKLIGHT_SITE_URL=https://stacklight.by` и запустите `python build.py`.
3. Создайте `stacklight-config.php` **рядом с `public_html`**, то есть в домашнем
   каталоге аккаунта, а не внутри сайта. Скопируйте туда `config.example.php` и
   заполните `admin_token`, `ip_salt`, `notify_email`, `from_email`.
4. Если положить конфиг рядом с сайтом нельзя, скопируйте его в
   `public_html/api/config.php`. Этот файл закрыт `.htaccess`, но вариант вне
   `public_html` надёжнее.
5. Выгрузите `dist/` командой `python scripts/deploy.py`.
6. Проверьте `https://stacklight.by/api/subscribe.php` — на GET должен вернуться
   JSON с ошибкой `method_not_allowed`, а не исходник PHP.
7. Откройте `https://stacklight.by/api/admin.php`, войдите с `admin_token` и
   сразу включите 2FA в разделе «Безопасность».

Права: PHP должен иметь возможность создать `stacklight-data/` и файл
`stacklight.sqlite`. Если каталог создать нельзя, укажите в конфиге абсолютный
`data_dir` вне корня сайта. Каталог должен быть доступен PHP на запись.

### Конфигурация

| Ключ | Назначение |
|---|---|
| `admin_token` | Пароль панели. Случайная строка 24+ символа или `password_hash()`. |
| `ip_salt` | Соль для хеширования IP и (если не задан `secret_key`) ключ шифрования TOTP. |
| `secret_key` | Отдельный ключ для шифрования TOTP-секрета в SQLite. Пусто — используется `ip_salt` или сгенерированный `ip-salt`. |
| `data_dir` | Каталог SQLite вне корня сайта. По умолчанию используется `stacklight-data/` рядом с сайтом. |
| `notify_email` | Куда присылать уведомления о заявках и подписках. |
| `from_email` | Отправитель писем. Должен быть ящиком на домене. |
| `mail_transport` | `mail` — PHP `mail()`; `log` — писать письма в `mail.log` (только локально). |
| `newsletter.double_opt_in` | `true` — подписка только после перехода по ссылке из письма. |
| `newsletter.welcome_sequence` | `true` — приветственное письмо и шаги 2/3 через cron. |
| `newsletter.site_url` | Обязательный базовый URL для ссылок в письмах, например `https://stacklight.by`. Без него API не отправляет письма с непроверенным Host. |
| `newsletter.from_name` | Имя отправителя в письмах. |
| `backup_key` | Секрет для заголовка `X-Backup-Key` в `GET /api/backup.php`. Пусто — веб-доступ закрыт. |
| `cron_key` | Секрет для заголовка `X-Cron-Key` в `GET /api/cron.php`. Пусто — веб-доступ закрыт. |
| `telegram_bot_token` | Токен бота для уведомлений. |
| `telegram_chat_id` | Чат или канал для уведомлений. |
| `trust_proxy` | `true` только вместе с непустым `trusted_proxies`; иначе `X-Forwarded-*` игнорируются. |
| `trusted_proxies` | Список IP доверенных прокси. Прокси должен устанавливать `X-Forwarded-Proto` сам и добавлять IP предыдущего узла в конец `X-Forwarded-For`. |
| `rate_limits` | Лимиты `[запросов, секунд]` для `subscribe`, `lead`, `contact`, `metrics`, `admin_login`, `admin_2fa`. |

Секреты не попадают в git: `config.php` и `stacklight-config.php` есть в
`.gitignore`. Не коммитьте реальные токены и не вставляйте их в `site.json`.

## Статистика

После согласия на аналитику сайт отправляет `quiz_complete`, `quiz_tool_click`
и `search_no_results` на `/api/metrics.php` в пределах того же источника.
Сервер отдельно считает подтверждённые подписки при успешном переходе в
`subscribed`, в том числе при отключённом double opt-in. Повтор существующей
подписки не увеличивает счётчик.

В SQLite записываются только дата UTC, тип события и число событий за день.
Поисковые запросы, адреса страниц, email, геоданные и идентификаторы в эти
записи не попадают. Для защиты от частых запросов отдельная таблица ограничений
использует хеш IP с солью. Раздел «Статистика» доступен после входа в панель и
показывает числа за последние 30 дней.

## Рассылка

Схема по умолчанию:

1. Пользователь отправляет email.
2. API создаёт запись `pending` и отправляет письмо со ссылкой на 48 часов.
3. После перехода по ссылке статус меняется на `subscribed`, уходит приветствие.
4. Через 24 и 72 часа cron отправляет шаги 2 и 3 (если включена серия).
5. Ссылка «Отписаться» есть в каждом письме и работает без входа.

Проверить поток локально можно с `mail_transport: 'log'`: письма пишутся в
`stacklight-data/mail.log`, откуда видно ссылки подтверждения и отписки.

### Cron на hoster.by

Добавьте задание раз в час:

```
/usr/local/bin/php /home/ЛОГИН/public_html/api/cron.php
```

Или откройте защищённый URL из панели cron, передав ключ заголовком:

```
curl -fsS -H "X-Cron-Key: ВАШ_CRON_KEY" https://stacklight.by/api/cron.php
```

CLI-запуск не требует ключа. Скрипт берёт файловую блокировку, поэтому два
одновременных запуска не отправят письмо дважды.

## 2FA

- После входа откройте «Безопасность» → «Включить 2FA».
- Отсканируйте QR/введите секрет в Google Authenticator, Aegis, 1Password или
  другом TOTP-приложении.
- Сохраните 8 резервных кодов: каждый работает один раз.
- Секрет и хеши кодов лежат в таблице `settings`, а не в конфиге. Секрет
  шифруется AES-256-GCM ключом `secret_key` (или `ip_salt`), поэтому дампа
  одной SQLite недостаточно для обхода 2FA.
- Повторно использованный TOTP-код отклоняется, а ввод кода после пароля
  ограничен 15 минутами.
- Если сохранённый секрет невозможно расшифровать, вход блокируется. Проверьте прежний ключ и расширение OpenSSL. При переносе базы сохраните прежние `secret_key`, `ip_salt` или файл `ip-salt`, в зависимости от конфигурации.
- Если телефон потерян и коды утеряны, выполните на сервере:
  `php backend/reset_2fa.php` (только CLI) и войдите по паролю.

Сессия панели завершается после 2 часов бездействия.

## Безопасность

- Пароль панели не хранится в коде; сравнение через `hash_equals()` или
  `password_verify()`.
- CSRF-токен на всех POST в панели; экспорт JSON тоже POST и не принимает токен из URL.
- Cookie сессии: `HttpOnly`, `SameSite=Strict`, `Secure` при HTTPS (и когда `site_url` начинается с `https://`), путь `/api/`.
- Проверка `Origin`/`Sec-Fetch-Site` для публичных POST.
- Ограничение размера тела запроса — 32 КБ.
- Honeypot `website` и минимальное время заполнения `elapsed_ms`.
- Заявка принимается только с явным согласием `consent: true`.
- Rate limit в SQLite; IP хранится только как SHA-256 с солью.
- SQL только через подготовленные выражения; таблицы и статусы — по whitelist.
- Токены подтверждения хранятся как SHA-256; токен отписки нужен для ссылки в
  каждом письме.
- Ссылки подписки и отписки показывают форму. Статус меняется после POST.
- Повторный запрос подтверждения для того же адреса ждёт 10 минут. Если отправка письма завершилась ошибкой, повтор доступен сразу в пределах лимита запросов.
- `.htaccess` запрещает `config.php`, `lib.php`, `*.sqlite`, `*-wal`, `*-shm`,
  `data/`, `stacklight-data/`, `backups/`, `*.md` и `*.py` внутри `api/`.
- Админка, cron, backup и API не индексируются.

Для HTML-ответов API (страницы отписки) задаётся строгий CSP
`default-src 'none'`; для JSON дополнительно `X-Frame-Options: DENY`,
`X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer` и
`X-Robots-Tag: noindex, nofollow`. Статический сайт получает CSP из
`docs/.htaccess`.

## Резервные копии

Рекомендуемый способ — снимок через API, а не копирование файла на работающем
сайте:

```powershell
$env:STACKLIGHT_BACKUP_URL = "https://stacklight.by/api/backup.php"
$env:STACKLIGHT_BACKUP_KEY = "ваш backup_key"
python scripts/backup.py --keep 30
```

Скрипт скачивает `VACUUM INTO`-снимок, проверяет заголовок SQLite,
`PRAGMA integrity_check` и количество записей, кладёт файл в `backups/` с
правами `0600` и удаляет копии старше 30 дней. Ключ передаётся только в
заголовке `X-Backup-Key` и не попадает в URL, логи и историю shell.

> [!warning] Резервные копии нельзя коммитить
> В снимке лежат подписчики, заявки, сообщения и секрет 2FA. Каталог
> `backups/`, `*.sqlite`, `*-wal`, `*-shm` и `mail.log` исключены из git.
> Не запускайте `git add -f` для этих файлов: публичный репозиторий сохранит
> их в истории навсегда.

Без `backup_key` endpoint отвечает 404; CLI-режим `backend/backup.php` работает
всегда. Для ручного снимка на сервере:

```
php /home/ЛОГИН/public_html/api/backup.php --out=/home/ЛОГИН/backup.sqlite
```

Восстановление: остановите сайт, замените `stacklight.sqlite` снимком, удалите
`-wal`/`-shm`, запустите сайт и проверьте `health.php`.

## Health-check

`GET /api/health.php` возвращает:

```json
{"ok":true,"service":"stacklight-api","db":true,"writable":true,"time":"..."}
```

Если БД недоступна или каталог не пишется — `503`. Добавьте URL в UptimeRobot
или другой монитор с интервалом 5 минут. Endpoint не раскрывает конфиг и
количество записей.

## Как это связано с фронтендом

В `content/site.json`:

```json
"monetization": {
  "newsletterEndpoint": "/api/subscribe.php",
  "leadEndpoint": "/api/lead.php",
  "contactEndpoint": "/api/contact.php"
}
```

`app.js` отправляет `POST` с `Content-Type: application/json`, добавляет
`website` (honeypot), `elapsed_ms` и `page`. Если endpoint пустой, формы
возвращаются к `mailto:` — это резервный режим, а не основной.

Смена адресов API: поправьте значения в `site.json`, пересоберите сайт. Сами
файлы можно переименовать, но тогда обновите и `.htaccess`, и `check_site.py`.

## Проверка

```powershell
# синтаксис всех файлов (нужен PHP 8.1+)
php -l backend/lib.php
php -l backend/subscribe.php
php -l backend/confirm.php
php -l backend/unsubscribe.php
php -l backend/lead.php
php -l backend/contact.php
php -l backend/admin.php
php -l backend/cron.php
php -l backend/health.php
php -l backend/backup.php

# smoke-тест на hoster.by или локальном PHP
python scripts/test_api.py https://stacklight.by
```

`scripts/test_api.py` проверяет GET-запросы, неверный метод, honeypot и
валидацию, не создавая реальных записей. Лимит проверяется отдельно флагом
`--rate-limit` (он оставляет только служебные записи rate limit). Для
локального запуска:

```powershell
$env:STACKLIGHT_CONFIG = "$env:TEMP\stacklight-test-config.php"
$env:STACKLIGHT_SITE_URL = "https://stacklight.by"
python build.py
php -S 127.0.0.1:8080 -t dist
python scripts/test_api.py http://127.0.0.1:8080
```

Для проверки подписки от письма до отписки используйте временную базу и `mail_transport=log`, затем добавьте к тесту `--mail-log <путь к mail.log>`.

Не запускайте тест с `--rate-limit` против боевой базы: он намеренно
израсходует лимит подписок с вашего IP. Обычный запуск безопасен и создаёт
только служебные записи rate limit.

## Частые проблемы

- **502/500 на API** — не включён `pdo_sqlite`, нет прав на запись или PHP
  старше 8.1. Смотрите `error_log` в панели hoster.by.
- **`Data directory is not writable`** — задайте `data_dir` в конфиге на
  каталог, куда PHP точно может писать.
- **Панель пишет «Пароль не задан»** — конфиг не найден. Проверьте путь
  `stacklight-config.php` рядом с `public_html` или `api/config.php`.
- **Письма не приходят** — `mail()` на shared-хостинге часто ограничен.
  Настройте `from_email` на ящик домена, проверьте «Спам» и `mail.log`; для
  надёжности используйте Telegram-уведомления.
- **Подписка остаётся `pending`** — пользователь не перешёл по ссылке или
  письмо попало в спам. Повторная отправка формы создаёт новую ссылку.
- **Cron не отправляет шаги 2/3** — проверьте `welcome_sequence`, `site_url`,
  доступ к `cron.php` и `mail.log`. Запустите вручную и посмотрите JSON-ответ.
- **Форма снова открывает почтовый клиент** — в `site.json` пустой endpoint
  или сайт собран без `python build.py` после правки.
