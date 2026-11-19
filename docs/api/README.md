# Stacklight API

Небольшой backend для форм сайта: подписка на рассылку, заявки на внедрение AI
и сообщения из контактов. Это PHP 8.1+ приложение без фреймворка и Composer:
на hoster.by достаточно включённого `pdo_sqlite`, остальное — стандартные
расширения PHP.

## Что умеет

- `POST /api/subscribe.php` — подписка `{email}`. Повторная подписка обновляет
  запись, а не создаёт дубль.
- `POST /api/lead.php` — заявка `{name, contact, consent, task, budget, timeline, message}`.
- `POST /api/contact.php` — сообщение `{name, email, topic, message}`.
- `GET /api/admin.php` — панель: заявки, сообщения, подписчики, смена статуса,
  экспорт JSON. Доступ по паролю, сессия HttpOnly/SameSite=Strict.
- SQLite-хранилище, rate limit по IP, honeypot, проверка Origin, лимит размера
  запроса и количества ссылок.
- Уведомления на email и/или в Telegram, если заданы в конфигурации.

Все ответы — JSON. Успех: `{"ok": true, ...}`. Ошибка: `{"ok": false, "error":
"code", "message": "..."}`. API отдаёт `X-Robots-Tag: noindex, nofollow` и
закрыт в `robots.txt`.

## Структура

```
backend/
  lib.php              общие функции, конфиг, SQLite, rate limit, уведомления
  subscribe.php        подписка
  lead.php             заявки
  contact.php          сообщения
  admin.php            панель и экспорт
  config.example.php   пример конфигурации
```

`build.py` копирует эти файлы в `docs/api/`, поэтому в репозитории исходники
лежат отдельно, а на хостинг уезжает готовый каталог.

## Установка на hoster.by

1. В панели включите PHP 8.1+ и расширение `pdo_sqlite` (обычно включено).
2. Соберите сайт: `python build.py`.
3. Создайте `stacklight-config.php` **рядом с `public_html`**, то есть в домашнем
   каталоге аккаунта, а не внутри сайта. Скопируйте туда `config.example.php`,
   заполните `admin_token`, `ip_salt`, `notify_email`, при необходимости
   Telegram.
4. Если положить конфиг рядом с сайтом нельзя, скопируйте его в
   `public_html/api/config.php`. Этот файл закрыт `.htaccess`, но вариант вне
   `public_html` надёжнее.
5. Выгрузите сайт: `python scripts/deploy.py`. Каталог `docs/api` уже содержит
   PHP-файлы.
6. Проверьте `https://stacklight.by/api/subscribe.php` — на GET должен вернуться
   JSON с ошибкой `method_not_allowed`, а не исходник PHP.
7. Откройте `https://stacklight.by/api/admin.php` и войдите с `admin_token`.

Права: PHP должен иметь возможность создать `stacklight-data/` и файл
`stacklight.sqlite`. Если каталог создать нельзя, укажите в конфиге абсолютный
`data_dir`, доступный на запись. Внутри него API сам создаёт `.htaccess` с
запретом веб-доступа.

### Конфигурация

| Ключ | Назначение |
|---|---|
| `admin_token` | Пароль панели. Случайная строка 24+ символа или `password_hash()`. |
| `ip_salt` | Соль для хеширования IP. Пусто — API создаст `stacklight-data/ip-salt`. |
| `data_dir` | Каталог SQLite. Пусто — `stacklight-data/` рядом с сайтом или `api/data/`. |
| `notify_email` | Куда присылать уведомления о заявках. |
| `from_email` | Отправитель писем. Должен быть ящиком на домене. |
| `telegram_bot_token` | Токен бота для уведомлений. |
| `telegram_chat_id` | Чат или канал для уведомлений. |
| `trust_proxy` | `true` только если сайт стоит за доверенным reverse proxy. |
| `rate_limits` | Лимиты `[запросов, секунд]` для `subscribe`, `lead`, `contact`, `admin_login`. |

Секреты не попадают в git: `config.php` и `stacklight-config.php` есть в
`.gitignore`. Не коммитьте реальные токены и не вставляйте их в `site.json`.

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

## Безопасность

- Пароль панели не хранится в коде; сравнение через `hash_equals()` или
  `password_verify()`.
- CSRF-токен на всех POST в панели и на экспорте.
- Cookie сессии: `HttpOnly`, `SameSite=Strict`, `Secure` при HTTPS, путь `/api/`.
- Проверка `Origin`/`Sec-Fetch-Site` для публичных POST.
- Ограничение размера тела запроса — 32 КБ.
- Honeypot `website` и минимальное время заполнения `elapsed_ms`.
- Заявка принимается только с явным согласием `consent: true`.
- Rate limit в SQLite; IP хранится только как SHA-256 с солью.
- SQL только через подготовленные выражения; таблицы и статусы — по whitelist.
- `.htaccess` запрещает `config.php`, `lib.php`, `*.sqlite`, `data/`,
  `stacklight-data/`, `*.md` и `*.py` внутри `api/`.
- Админка и API не индексируются.

CSP для API не задаётся: ответы JSON, а `api/.htaccess` добавляет
`X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`,
`Referrer-Policy: no-referrer` и `X-Robots-Tag: noindex, nofollow` ко всем
ответам, включая ошибки.

## Резервные копии

Данные лежат в `stacklight-data/stacklight.sqlite` (плюс `-wal` и `-shm`).
Скачивайте каталог целиком или делайте экспорт JSON в админке. При переносе
останавливать сайт не нужно, но для целостности лучше копировать после
`PRAGMA wal_checkpoint(TRUNCATE)` через SQLite CLI, если он доступен.

## Проверка

Локально PHP может не быть. Тогда:

```powershell
# синтаксис всех файлов (нужен PHP 8.1+)
php -l backend/lib.php
php -l backend/subscribe.php
php -l backend/lead.php
php -l backend/contact.php
php -l backend/admin.php

# smoke-тест на hoster.by или локальном PHP
python scripts/test_api.py https://stacklight.by
```

`scripts/test_api.py` проверяет GET-запросы, неверный метод, honeypot и
валидацию, не создавая реальных записей. Лимит проверяется отдельно флагом
`--rate-limit` (он оставляет только служебные записи rate limit). Для
локального запуска:

```powershell
php -S 127.0.0.1:8080 -t docs
python scripts/test_api.py http://127.0.0.1:8080
```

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
  Настройте `notify_email` на ящик домена и проверьте папку «Спам»; для
  надёжности используйте Telegram-уведомления.
- **Форма снова открывает почтовый клиент** — в `site.json` пустой endpoint
  или сайт собран без `python build.py` после правки.
