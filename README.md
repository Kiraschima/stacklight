# Stacklight

**AI-стек, в котором видно смысл.** Независимый каталог AI-инструментов для малого бизнеса, фрилансеров и небольших команд: обзоры, реальные цены, готовые стеки и гайды.

**Сайт:** [https://stacklight.by/](https://stacklight.by/) · зеркало: [https://stacklight.site/](https://stacklight.site/)

![Stacklight](assets/og.png)

## Что внутри

- **60 инструментов в 8 категориях** — от AI-ассистентов до поддержки клиентов, с отметками доступа из РФ, оплаты и русского интерфейса.
- **Официальные логотипы всех 60 сервисов** — в каталоге, обзорах, сравнениях, стеках и OG-карточках, с запасным буквенным знаком.
- **9 гайдов, 8 готовых стеков, 34 сравнения и 60 страниц альтернатив** — от бюджета до внедрения.
- **Квиз, калькулятор экономии, словарь терминов и подборка бесплатных тарифов** — помогают выбрать инструмент под задачу.
- **Поиск, сохранённое, сравнение до трёх инструментов** — работают локально, без сервера; формы отправляются в небольшой PHP API.
- **Тёмная и светлая темы**, адаптивная вёрстка, доступность, `prefers-reduced-motion`.
- **Своя OG-карточка у каждой из 207 страниц**, блоки о подготовке материала и расширенная Schema.org-разметка.
- **Монетизация из коробки:** партнёрские ссылки, платные размещения, AdSense, аналитика, рассылка.
- **Статический генератор без зависимостей** — Python 3.12, готовый сайт в `docs/` для любого статического хостинга.

Каталог, поиск, сравнение, квиз и темы работают без сервера: сохранённые инструменты и настройки лежат в `localStorage`. Для форм добавлен минимальный PHP API (`backend/`, на хостинге `/api/`): подписка, заявки, сообщения, SQLite и защищённая панель. Если API не настроен или недоступен, формы откатываются к `mailto:`.

## Быстрый старт

```bash
python build.py
python -m http.server 4173 --directory docs
```

Откройте `http://127.0.0.1:4173/`.

Для сборки достаточно Python 3.10+ и стандартной библиотеки. Сторонние пакеты нужны только для генерации изображений (`Pillow`).

## Структура проекта

```text
stacklight/
├─ build.py                 # сборка docs/
├─ content/
│  ├─ site.json             # бренд, URL, навигация, стеки, монетизация
│  ├─ categories.json       # 8 категорий
│  ├─ tools.json            # 60 инструментов
│  ├─ stacks.json           # 8 готовых стеков
│  ├─ comparisons.json      # 34 сравнения
│  ├─ newsletter.json       # 3 выпуска рассылки
│  ├─ glossary.json         # 24 термина
│  ├─ changelog.json        # история версий
│  ├─ guides/*.md           # гайды с frontmatter
│  └─ pages/*.md            # about, methodology, privacy, terms, disclosure
├─ src/
│  ├─ site_lib.py           # layout, компоненты, markdown, SEO
│  └─ pages.py              # рендер страниц
├─ assets/                  # CSS, JS, шрифты, иконки, logos/, og.png, og/ с карточками
├─ backend/                 # PHP API: формы, SQLite, админка; копируется в docs/api/
├─ static/                  # TTF-шрифты для генерации изображений
├─ scripts/
│  ├─ generate_images.py    # favicon, app icons, og.png
│  ├─ fetch_logos.py        # официальные логотипы инструментов
│  ├─ build_og.py           # OG-карточки для всех страниц
│  ├─ check_site.py         # проверка контента и артефактов
│  ├─ check_links.py        # ссылки, OG-теги, JSON-LD
│  ├─ test_api.py           # smoke-тест PHP API без реальных записей
│  ├─ deploy.py             # выгрузка docs/ на hoster.by по FTPS или SFTP
│  └─ smoke_test.py         # браузерный смоук-тест через CDP
└─ docs/                    # готовый сайт (коммитится, выгружается на хостинг)
```

`docs/` генерируется целиком. Не редактируйте файлы там вручную — изменения потеряются при следующей сборке. Исходники лежат в `content/`, `src/`, `assets/` и `backend/`.

## Backend для форм

`backend/` — минимальный PHP 8.1+ API без Composer и фреймворка. `build.py` копирует его в `docs/api/`.

| Endpoint | Назначение |
| --- | --- |
| `POST /api/subscribe.php` | Подписка `{email}`. Повторная подписка обновляет запись. |
| `POST /api/lead.php` | Заявка на внедрение AI. |
| `POST /api/contact.php` | Сообщение из формы контактов. |
| `GET /api/admin.php` | Панель заявок, сообщений и подписчиков, экспорт JSON. |

Данные хранятся в SQLite в каталоге `stacklight-data/` вне `public_html` (или в `api/data/`), доступ к нему закрыт `.htaccess`. Пароль панели, соль для хеша IP и уведомления задаются в `stacklight-config.php` рядом с `public_html` или в `api/config.php`. Пример — `backend/config.example.php`. Реальные конфиги исключены из git.

На hoster.by включите PHP 8.1+ и `pdo_sqlite`, затем:

```powershell
python build.py
python scripts/deploy.py
```

После выгрузки откройте `https://stacklight.by/api/admin.php`. Письма и Telegram-уведомления опциональны; без них данные всё равно сохраняются и доступны в панели. Подробности, лимиты и troubleshooting — в [`backend/README.md`](backend/README.md).

Проверка API без создания записей:

```powershell
php -S 127.0.0.1:8080 -t docs
python scripts/test_api.py http://127.0.0.1:8080
```

Если PHP локально нет, тест можно запустить на staging-копии хостинга. Не направляйте его на боевую базу с реальными заявками.

## Контент

### Инструменты — `content/tools.json`

Каждый инструмент — объект в массиве. Обязательные поля:

| Поле | Что это |
| --- | --- |
| `slug` | Уникальный латинский идентификатор: `chatgpt`, `notion-ai`. Используется в URL. |
| `name`, `mark`, `logo`, `color` | Название, 2–4 символа для запасного знака, путь к официальному логотипу и цвет бренда. |
| `category` | `slug` категории из `categories.json`. |
| `tagline` | Одна строка для карточки. |
| `summary` | Подзаголовок на странице обзора. |
| `pricing`, `pricingType`, `freePlan` | Цена текстом, тип (`free`, `freemium`, `paid`, `trial`) и наличие бесплатного тарифа. |
| `rating` | Оценка от 1 до 5 с одним знаком после запятой. |
| `scores` | Четыре критерия: `value`, `ease`, `depth`, `transparency` (1–10). |
| `bestFor` | Кому подходит: «Первый AI-инструмент в команде». |
| `review` | Массив абзацев обзора. |
| `pros`, `cons` | Плюсы и минусы. |
| `verdict` | Итоговый вывод. |
| `useCases` | Теги сценариев. |
| `alternatives` | Массив `slug` других инструментов. |
| `website` | Официальный сайт. |
| `updated` | Дата проверки в формате `YYYY-MM-DD`. |

Дополнительно:

- `featured: true` — приоритет в редакционном рейтинге, поиске и блоке «Короткий список».
- `sponsored: true` — карточка получает пометку «Партнёр» и рамку. Оценка и позиция в рейтинге не меняются.
- `badges` — произвольные метки, например `"Выбор редакции"`.
- `affiliateUrl` — партнёрская ссылка. Если заполнена, исходящая ссылка получает `rel="sponsored nofollow noopener"`, а на странице появляется раскрытие о комиссии.
- `affiliate: true` — пометить ссылку партнёрской, даже если используется обычный `website`.

### Категории — `content/categories.json`

`slug`, `name`, `job` (короткая фраза для карточки), `short` и `description` (тексты страницы), `icon`, `accent` (цвет), `featured`.

### Гайды — `content/guides/*.md`

Frontmatter:

```yaml
---
title: "Заголовок"
slug: "zagolovok"
description: "Описание для карточки и SEO"
date: "2026-11-08"
updated: "2026-11-14"
tag: "Бюджет"
reading: 7
featured: false
tools: "chatgpt, claude, canva"
---
```

В тексте поддерживаются заголовки `##`/`###`, списки, таблицы, цитаты, код, ссылки и вставка карточки инструмента отдельной строкой:

```md
[[tool:chatgpt]]
```

`tools` во frontmatter используется для связи гайда с инструментами, `[[tool:slug]]` — для визуального блока внутри текста.

### Страницы — `content/pages/*.md`

Пять юридических и редакционных страниц: `about`, `methodology`, `privacy`, `terms`, `disclosure`. У каждой — `title`, `slug`, `description`, опционально `eyebrow`, `updated`. Файл автоматически становится страницей `slug.html`.

### Бренд и навигация — `content/site.json`

Здесь меняются название, описание, URL, контактный email, навигация, статистика на главной, стеки, hero-блок и партнёрские форматы.

Основной адрес проекта — `https://stacklight.by`, зеркало `https://stacklight.site` уходит на него 301-редиректом. Проверьте поля:

| Поле | Значение |
| --- | --- |
| `url` | `https://stacklight.by` — без слэша в конце |
| `contactEmail` | `hello@stacklight.by` |
| `verification.yandex` | Код подтверждения Яндекс.Вебмастера. Попадёт в `<meta name="yandex-verification">`. |
| `verification.google` | Код Google Search Console. Попадёт в `<meta name="google-site-verification">`. |
| `monetization.yandexMetrikaId` | Номер счётчика Яндекс.Метрики. Только цифры. |
| `telegram` | Ссылка на Telegram-канал вида `https://t.me/name`. Выводится в подвале и Schema.org `sameAs`. |
| `social.instagram` | Ссылка на Instagram вида `https://www.instagram.com/name/`. Выводится в подвале и Schema.org `sameAs`. |
| `social.youtube`, `social.x`, `social.linkedin` | Зарезервированы для будущих соцсетей; пустые ссылки не выводятся. |
| `cname` | Оставьте пустым: на Apache/hoster.by файл `CNAME` не нужен. |

После изменений пересоберите сайт: `python build.py`. Сборка создаёт `docs/.htaccess` с HTTPS/www-редиректами, зеркалом `.site`, 404, gzip, кэшем и security-заголовками.

## Монетизация

Все настройки — в `content/site.json` → `monetization`.

| Ключ | Действие |
| --- | --- |
| `adsenseClient` | ID AdSense (`ca-pub-...`). Включает скрипт, рекламный блок и cookie-баннер. |
| `adsenseSlot` | ID рекламного слота. |
| `plausibleDomain` | Домен для Plausible Analytics. |
| `ga4Id` | ID Google Analytics 4 (`G-...`). |
| `yandexMetrikaId` | Номер счётчика Яндекс.Метрики. Включает сниппет, вебвизор и cookie-баннер. |
| `newsletterEndpoint` | URL эндпоинта рассылки. По умолчанию `/api/subscribe.php`. Если пусто — открывается `mailto:` с готовым письмом. |
| `leadEndpoint` | URL эндпоинта заявок. По умолчанию `/api/lead.php`. |
| `contactEndpoint` | URL эндпоинта формы контактов. По умолчанию `/api/contact.php`. |
| `showHouseAds` | Показывать собственный блок «Партнёрское место», пока нет рекламной сети. |
| `consentBanner` | Принудительно показать cookie-баннер (также включается автоматически при заданных AdSense, Метрике, GA4 или Plausible). |

**Партнёрские ссылки:** заполните `affiliateUrl` у инструмента. Пометка и `rel="sponsored"` появятся автоматически. Правила раскрытия — `content/pages/disclosure.md`.

**Платные размещения:** включите `sponsored: true` у инструмента и при необходимости `featured: true`. Цены и форматы для страницы «Партнёрам» задаются в `partnerFormats`.

**Рассылка:** по умолчанию работает встроенный `/api/subscribe.php` с SQLite и панелью. Для внешнего сервиса (Buttondown, ConvertKit, Mailchimp) укажите его URL в `newsletterEndpoint`; сервис должен принимать `POST JSON {"email": "..."}` и разрешать запросы с домена сайта.

## Изображения и иконки

```bash
python -m pip install Pillow
python scripts/fetch_logos.py
python scripts/generate_images.py
python scripts/build_og.py --force
```

`fetch_logos.py` скачивает официальные иконки 60 сервисов в `assets/logos/*.png` и пересобирает их в PNG до 256 px. Повторный запуск без `--force` оставляет уже скачанные файлы. Логотипы — товарные знаки правообладателей и используются только для идентификации продуктов; оговорка есть на странице [«Раскрытие партнёрских ссылок»](content/pages/disclosure.md).

`generate_images.py` создаёт в `assets/` favicon, иконки приложения и общий `og.png` (1200×630). `build_og.py` собирает отдельную карточку для каждой страницы в `assets/og/` — 207 файлов для инструментов, категорий, гайдов, стеков, сравнений, альтернатив, рассылки и служебных страниц.

После генерации пересоберите сайт: `python build.py`. Шрифты для картинок берутся из `static/` (Onest и Lora, лицензия SIL OFL).

## Проверка

```bash
python build.py
python scripts/check_site.py    # данные, страницы, логотипы, sitemap, RSS, manifest
python scripts/check_links.py   # локальные ссылки, og:image, twitter:card, JSON-LD
```

Обе проверки не требуют браузера и сети. Их же запускает GitHub Actions (`.github/workflows/ci.yml`) на каждый push и pull request, а также проверяет, что `docs/` пересобран и закоммичен.

Смоук-тест запускает headless Chrome через DevTools Protocol и проверяет 151 сценарий: темы и `aria-pressed`, меню и Escape, поиск, фильтры каталога, сохранённое, сравнение, подписи таблиц, логотипы, OG-теги, мобильную вёрстку и ошибки JS.

```bash
# в одном терминале
python -m http.server 4173 --directory docs

# в другом
python scripts/smoke_test.py
```

Скриншоты сохраняются в `%TEMP%\stacklight-shots` (Windows) или `/tmp/stacklight-shots`. Путь к Chrome и адрес сайта заданы константами в начале `scripts/smoke_test.py`.

## Публикация на hoster.by

Сайт рассчитан на тариф «Лайт»: 5 сайтов, 3 ГБ NVMe, почта на домене и бесплатный Let's Encrypt. Корень сайта на hoster.by — `public_html/` (симлинк `www/`).

### 1. Домены и площадка

1. Зарегистрируйте `stacklight.by`. По акции к нему бесплатно прилагаются `stacklight.site`, `.online` и `.xyz` на первый год.
2. Закажите хостинг «Лайт» и привяжите основной домен к сайту.
3. Добавьте `stacklight.site` как алиас (зеркало) того же сайта в ispmanager.
4. Включите Let's Encrypt для `stacklight.by`, `www.stacklight.by` и `stacklight.site`.
5. DNS: оставьте серверы hoster.by или пропишите A-запись на IP хостинга.

`docs/.htaccess` из сборки сам делает `http → https`, `www → без www` и `stacklight.site → stacklight.by` (301), а также отдаёт `404.html`, включает gzip, кэш и security-заголовки.

### 2. Сборка и проверка

```bash
python build.py
python scripts/check_site.py
python scripts/check_links.py
```

### 3. PHP и API

В панели hoster.by выберите PHP 8.1+ и включите `pdo_sqlite` (обычно уже включён). Создайте `stacklight-config.php` рядом с `public_html` по образцу `backend/config.example.php` и задайте `admin_token` (24+ случайных символа), `ip_salt`, `notify_email`, при необходимости Telegram. Если положить файл рядом с сайтом нельзя, используйте `public_html/api/config.php` — он закрыт `.htaccess`.

Права на запись нужны для `stacklight-data/` (API создаст его сам). Не размещайте базу внутри `public_html` без защиты: `.htaccess` в `api/` уже запрещает `.sqlite`, `config.php` и каталоги данных.

### 4. Выгрузка

FTPS (рекомендуется, только стандартная библиотека):

```powershell
$env:STACKLIGHT_HOST="ftp.stacklight.by"
$env:STACKLIGHT_USER="ваш_логин"
$env:STACKLIGHT_REMOTE_DIR="/public_html"
python scripts/deploy.py --dry-run
python scripts/deploy.py
```

Пароль скрипт спросит интерактивно. Его также можно передать через `STACKLIGHT_PASS`, но не храните пароль в репозитории. Если FTP-логин уже открывается внутри `public_html`, укажите `--remote-dir /`.

SFTP (нужен `pip install paramiko`):

```powershell
# один раз: добавьте ключ сервера в known_hosts
New-Item -ItemType Directory -Force $HOME\.ssh | Out-Null
ssh-keyscan -H ftp.stacklight.by | Out-File -Append -Encoding ascii $HOME\.ssh\known_hosts

python scripts/deploy.py --protocol sftp --port 22 --remote-dir /public_html
```

FTPS проверяет TLS-сертификат, SFTP — SSH-ключ хоста. Скрипт не отключает эти проверки. Если ключ лежит в отдельном файле, укажите `STACKLIGHT_KNOWN_HOSTS=/путь/к/known_hosts`.

Скрипт не удаляет файлы на сервере. Если нужно убрать устаревшие страницы, очистите `public_html` в панели или через SSH перед первой выгрузкой.

### 5. Проверка после выгрузки

- `https://stacklight.by/` открывается по HTTPS;
- `http://stacklight.by/` и `https://www.stacklight.by/` отдают 301 на основной адрес;
- `https://stacklight.site/` отдаёт 301 на `https://stacklight.by/`;
- `https://stacklight.by/no-such-page` показывает `404.html`;
- `sitemap.xml` и `robots.txt` доступны, а `.htaccess` — нет;
- `https://stacklight.by/api/subscribe.php` на GET отдаёт JSON `method_not_allowed`, а не исходник PHP;
- `https://stacklight.by/api/admin.php` открывает вход, а `https://stacklight.by/api/config.php` отдаёт 403;
- cookie-баннер появляется до загрузки аналитики, «Только необходимое» не включает счётчики, а «Настройки cookies» в подвале возвращает выбор.

Если сайт отдаёт 500, временно уберите блок `Options -Indexes` из `.htaccess`: на некоторых конфигурациях `AllowOverride` запрещает `Options`.

### 6. Индексация и аналитика

1. **Яндекс.Вебмастер:** добавьте `https://stacklight.by`, подтвердите meta-тегом. Вставьте код в `site.json` → `verification.yandex`, пересоберите и выгрузите сайт.
2. **Google Search Console:** то же самое, `verification.google`.
3. Отправьте `https://stacklight.by/sitemap.xml` в обоих сервисах.
4. **Яндекс.Метрика:** создайте счётчик, укажите номер в `monetization.yandexMetrikaId`, пересоберите и выгрузите. Настройте цели: клик по партнёрской ссылке, отправка формы, прохождение квиза.
5. **IndexNow:** `build.py` создаёт в корне файл `<indexNowKey>.txt` из `site.json`. После выгрузки отправьте URL: `python scripts/indexnow.py --dry-run`, затем `python scripts/indexnow.py`. То же можно сделать сразу после деплоя: `python scripts/deploy.py --indexnow`.
6. Заведите `hello@stacklight.by` в панели hoster.by и проверьте приём почты.

Скрипт IndexNow отправляет sitemap в `api.indexnow.org` (Bing и партнёры) и `yandex.com/indexnow`. Запускайте его только после того, как DNS и HTTPS уже работают: поисковики сразу запрашивают страницы. Не отправляйте весь сайт чаще нескольких раз в неделю — квота ограничена.

### Обновление сайта

```bash
python build.py
python scripts/check_site.py
python scripts/check_links.py
git add -A
git commit -m "content: update catalog"
git push
python scripts/deploy.py --indexnow
```

GitHub Pages не используется: репозиторий приватный, публикация идёт только на hoster.by.

## Маркетинг и запуск

Папка `marketing/` не участвует в сборке сайта. Это рабочие материалы для запуска:

| Файл | Что внутри |
| --- | --- |
| [`marketing/launch-plan.md`](marketing/launch-plan.md) | План на 14 дней: чек-лист до публикации, день 0, первая и вторая недели, UTM, цели Метрики, чего не делать. |
| [`marketing/where-to-list.md`](marketing/where-to-list.md) | Площадки для размещения, ограничения, единая карточка продукта и дневник размещений. |
| [`marketing/announcements.md`](marketing/announcements.md) | Готовые тексты: Telegram, vc.ru, Habr, Product Radar, TenChat, письма партнёрам и площадкам. |

События `affiliate_click`, `newsletter_signup`, `quiz_complete`, `lead_submit` и `contact_form` уходят в Метрику через `reachGoal`, а также в Plausible, GA4 и `dataLayer`. Создайте в Метрике цели типа «JavaScript-событие» с этими же идентификаторами.

## Технические детали

- **Без зависимостей:** сборка использует только стандартную библиотеку Python; API — PHP 8.1+ без Composer.
- **Безопасность:** весь пользовательский контент экранируется, raw HTML из markdown не исполняется, внешние ссылки получают `noopener`, редиректы в `.htaccess` всегда ведут на канонический домен, FTPS/SFTP проверяют сертификат и ключ хоста, API использует подготовленные SQL-запросы, CSRF, rate limit, honeypot и проверку Origin.
- **SEO:** canonical, Open Graph, Twitter Card, отдельная OG-карточка для каждой страницы, JSON-LD (`Organization`, `WebSite`, `CollectionPage`, `ItemList`, `Product`/`Review`, `Article`, `FAQPage`, `HowTo`, `BreadcrumbList`), `sitemap.xml`, `rss.xml`, `robots.txt`, meta-подтверждения Яндекс.Вебмастера и Google.
- **Хостинг:** `.htaccess` с HTTPS/www-редиректами, зеркалом `.site`, 404, gzip, кэшем и security-заголовками; выгрузка `docs/` по FTPS или SFTP.
- **Производительность:** один CSS-файл, один JS-файл, self-hosted woff2, без фреймворков и внешних CDN.
- **Доступность:** skip-link, aria-атрибуты, фокус-стили, подписи и `scope` у таблиц, `aria-pressed` у переключателя темы, закрытие меню по Escape с возвратом фокуса, `prefers-reduced-motion`.

## Лицензии

- Код и структура проекта — собственность проекта Stacklight.
- Шрифты **Onest** и **Lora** распространяются по лицензии SIL Open Font License 1.1.
- Названия и логотипы упомянутых инструментов принадлежат их правообладателям.

---

Вопросы и партнёрство: [hello@stacklight.by](mailto:hello@stacklight.by)
