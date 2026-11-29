# Stacklight

**Независимый каталог AI-инструментов для малого бизнеса и фрилансеров.**  
Честные обзоры, реальная стоимость в BYN и USD, готовые рабочие стеки — без рекламных обещаний.

[![GitHub Pages](https://img.shields.io/badge/demo-GitHub%20Pages-2ea44f)](https://kiraschima.github.io/stacklight/)
[![CI](https://github.com/Kiraschima/stacklight/actions/workflows/ci.yml/badge.svg)](https://github.com/Kiraschima/stacklight/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)](https://www.python.org/)
[![PHP](https://img.shields.io/badge/PHP-8.1%2B-777BB4)](https://www.php.net/)
[![License](https://img.shields.io/badge/license-proprietary-lightgrey)](LICENSE)

[Демо](https://kiraschima.github.io/stacklight/) · [Каталог](https://kiraschima.github.io/stacklight/tools/) · [Методология](https://kiraschima.github.io/stacklight/methodology.html) · [Telegram](https://t.me/stachkligh)

---

## Что это

Stacklight — статический сайт-каталог, который собирается из JSON и Markdown одним Python-скриптом. Никаких фреймворков, CDN и сборщиков: только стандартная библиотека Python, один CSS-файл и один JS-файл.

Сейчас в каталоге:

- 60 AI-инструментов с оценками, ценами и ограничениями для Беларуси;
- 34 сравнения и 60 страниц альтернатив;
- готовые стеки для маркетинга, контента, поддержки и разработки;
- гайды, глоссарий, калькулятор подписок и квиз;
- тёмная и светлая темы, поиск, фильтры, сохранённые инструменты и сравнение.

> **Статус:** pre-launch. Домен `stacklight.by` ещё не подключён. GitHub Pages — публичное статическое демо. Основной хостинг — hoster.by, PHP API и формы заработают после запуска домена.

![Stacklight](assets/og.png)

## Быстрый старт

```bash
git clone https://github.com/Kiraschima/stacklight.git
cd stacklight

python build.py
python -m http.server 4173 --directory docs
```

Откройте <http://127.0.0.1:4173/>.

Требования: Python 3.11+. Для сборки не нужны `pip`, Node.js или Composer.

## Структура

```text
stacklight/
├── build.py                 # сборка сайта: HTML, sitemap, RSS, robots, .htaccess
├── content/                 # данные и тексты
│   ├── site.json            # бренд, URL, контакты, аналитика
│   ├── tools.json           # каталог инструментов
│   ├── categories.json
│   ├── comparisons.json
│   ├── stacks.json
│   ├── glossary.json
│   ├── changelog.json
│   ├── guides/              # Markdown-гайды
│   └── pages/               # служебные страницы
├── src/
│   ├── pages.py             # шаблоны страниц
│   └── site_lib.py          # общие компоненты, SEO, JSON-LD
├── assets/                  # CSS, JS, шрифты, логотипы, OG-картинки
├── backend/                 # PHP API: подписка, контакты, админка, экспорт
├── scripts/                 # проверки, смоук-тест, деплой, IndexNow
├── docs/                    # готовая сборка для хостинга
└── .github/workflows/       # CI и публикация на GitHub Pages
```

## Как менять контент

- **Инструмент:** добавьте объект в `content/tools.json`, положите логотип в `assets/logos/`, пересоберите сайт.
- **Гайд:** создайте Markdown-файл в `content/guides/` с frontmatter (`title`, `slug`, `description`, `date`, `tag`, `reading`).
- **Служебная страница:** `content/pages/*.md`.
- **Сравнение:** `content/comparisons.json`; страницы и OG-карточки создаются автоматически.
- **Тексты интерфейса:** `src/pages.py` и `src/site_lib.py`.

После правок:

```bash
python build.py
python scripts/check_site.py
python scripts/check_links.py
```

`build.py` полностью пересобирает `docs/`. Файл `.htaccess` генерируется только для обычного домена; для GitHub Pages создаётся заглушка, потому что Pages не читает Apache-правила.

## Проверка

```bash
python scripts/check_site.py   # данные, страницы, логотипы, sitemap, RSS, manifest
python scripts/check_links.py  # локальные ссылки, og:image, twitter:card, JSON-LD
```

Обе проверки работают без браузера и сети. Их же запускает CI на каждый push и pull request.

Смоук-тест проверяет интерфейс в headless Chrome: темы, меню, поиск, фильтры, сохранённое, сравнение, таблицы, OG-теги, мобильную вёрстку и ошибки JS.

```bash
python -m http.server 4173 --directory docs
python scripts/smoke_test.py
```

## GitHub Pages

Демо публикуется из ветки `main`, папка `/docs` (Settings → Pages → Deploy from a branch). Сборка уже в репозитории, отдельный workflow не нужен.

Канонический URL демо — `https://kiraschima.github.io/stacklight`. Он записан в `content/site.json`, поэтому canonical, Open Graph, sitemap и robots указывают на Pages.

Формы на Pages требуют PHP API и на статическом хостинге не работают. Для production верните в `content/site.json` адрес `https://stacklight.by`, пересоберите сайт и выложите `docs/` на hoster.by по [DEPLOY.md](DEPLOY.md).

## Публикация на hoster.by

Production-сборка лежит в `docs/` и рассчитана на Apache/PHP 8.1+. Подробная инструкция — в [DEPLOY.md](DEPLOY.md).

Коротко:

```bash
python build.py
python scripts/check_site.py
python scripts/check_links.py

$env:STACKLIGHT_HOST="ftp.example.com"
$env:STACKLIGHT_USER="your-login"
$env:STACKLIGHT_REMOTE_DIR="/public_html"
python scripts/deploy.py --dry-run
python scripts/deploy.py
```

Пароль FTPS/SFTP скрипт спрашивает интерактивно. Не храните его в репозитории.

## Безопасность и приватность

- Весь пользовательский контент экранируется; raw HTML из Markdown не исполняется.
- API использует подготовленные SQL-запросы, CSRF, rate limit, honeypot и проверку Origin.
- Секреты (`config.php`, база, токены) исключены через `.gitignore`.
- В публичном репозитории нет личных email, телефонов, адресов и платёжных данных. Контакт проекта — `hello@stacklight.by`.

Если вы нашли секрет или персональные данные в репозитории, напишите на [hello@stacklight.by](mailto:hello@stacklight.by).

## Лицензия

Код и материалы проекта принадлежат Stacklight. Публикация репозитория не даёт права на переиспользование, перепродажу или размещение копий без письменного разрешения.

Шрифты **Onest** и **Lora** распространяются по SIL Open Font License 1.1. Названия и логотипы упомянутых сервисов принадлежат их правообладателям.

---

Сделано для малого бизнеса и фрилансеров в Беларуси.  
Вопросы и партнёрство: [hello@stacklight.by](mailto:hello@stacklight.by)
