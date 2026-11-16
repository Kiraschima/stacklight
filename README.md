# Stacklight

**AI-стек, в котором видно смысл.** Независимый каталог AI-инструментов для малого бизнеса, фрилансеров и небольших команд: обзоры, реальные цены, готовые стеки и гайды.

**Сайт:** [https://kiraschima.github.io/stacklight/](https://kiraschima.github.io/stacklight/)

![Stacklight](assets/og.png)

## Что внутри

- **26 инструментов в 8 категориях** — от AI-ассистентов до поддержки клиентов.
- **8 практических гайдов** — бюджеты, сравнения, автоматизация заявок, безопасность.
- **Поиск, сохранённое, сравнение до трёх инструментов** — всё работает локально, без бэкенда.
- **Тёмная и светлая темы**, адаптивная вёрстка, доступность, `prefers-reduced-motion`.
- **Монетизация из коробки:** партнёрские ссылки, платные размещения, AdSense, аналитика, рассылка.
- **Статический генератор без зависимостей** — Python 3.12, готовый сайт в `docs/` для GitHub Pages.

Сайт полностью статический: нет базы данных, личного кабинета и серверной части. Сохранённые инструменты, сравнение и тема хранятся в `localStorage`.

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
│  ├─ tools.json            # 26 инструментов
│  ├─ guides/*.md           # гайды с frontmatter
│  └─ pages/*.md            # about, methodology, privacy, terms, disclosure
├─ src/
│  ├─ site_lib.py           # layout, компоненты, markdown, SEO
│  └─ pages.py              # рендер страниц
├─ assets/                  # CSS, JS, шрифты, иконки, og.png
├─ static/                  # TTF-шрифты для генерации изображений
├─ scripts/
│  ├─ generate_images.py    # favicon, app icons, og.png
│  └─ smoke_test.py         # браузерный смоук-тест через CDP
└─ docs/                    # готовый сайт (коммитится, GitHub Pages)
```

`docs/` генерируется целиком. Не редактируйте файлы там вручную — изменения потеряются при следующей сборке. Исходники лежат в `content/`, `src/` и `assets/`.

## Контент

### Инструменты — `content/tools.json`

Каждый инструмент — объект в массиве. Обязательные поля:

| Поле | Что это |
| --- | --- |
| `slug` | Уникальный латинский идентификатор: `chatgpt`, `notion-ai`. Используется в URL. |
| `name`, `mark`, `color` | Название, 2–4 символа для логотипа-заглушки и цвет фона. |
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

Перед публикацией на своём домене:

1. Измените `url` на реальный адрес без слэша в конце.
2. При необходимости добавьте `"cname": "example.com"` — сборка создаст `docs/CNAME`.
3. Пересоберите сайт: `python build.py`.

## Монетизация

Все настройки — в `content/site.json` → `monetization`.

| Ключ | Действие |
| --- | --- |
| `adsenseClient` | ID AdSense (`ca-pub-...`). Включает скрипт, рекламный блок и cookie-баннер. |
| `adsenseSlot` | ID рекламного слота. |
| `plausibleDomain` | Домен для Plausible Analytics. |
| `ga4Id` | ID Google Analytics 4 (`G-...`). |
| `newsletterEndpoint` | URL эндпоинта рассылки. Формы отправляют `POST JSON {"email": "..."}`. Если пусто — открывается `mailto:` с готовым письмом. |
| `showHouseAds` | Показывать собственный блок «Партнёрское место», пока нет рекламной сети. |
| `consentBanner` | Принудительно показать cookie-баннер (также включается автоматически при заданном AdSense). |

**Партнёрские ссылки:** заполните `affiliateUrl` у инструмента. Пометка и `rel="sponsored"` появятся автоматически. Правила раскрытия — `content/pages/disclosure.md`.

**Платные размещения:** включите `sponsored: true` у инструмента и при необходимости `featured: true`. Цены и форматы для страницы «Партнёрам» задаются в `partnerFormats`.

**Рассылка:** подключите Buttondown, ConvertKit, Mailchimp или собственный обработчик. Формам нужен CORS-эндпоинт, принимающий JSON `{"email": "..."}`.

## Изображения и иконки

```bash
python -m pip install Pillow
python scripts/generate_images.py
```

Скрипт создаёт в `assets/`:

- `favicon.ico`
- `icon-180.png`, `icon-192.png`, `icon-512.png`
- `icon-maskable-512.png`
- `og.png` (1200×630)

После генерации пересоберите сайт. Шрифты для картинок берутся из `static/` (Onest и Lora, лицензия SIL OFL).

## Проверка

Смоук-тест запускает headless Chrome через DevTools Protocol и проверяет 29 сценариев: темы, поиск, фильтры каталога, сохранённое, сравнение, мобильную вёрстку и ошибки JS.

```bash
# в одном терминале
python -m http.server 4173 --directory docs

# в другом
python scripts/smoke_test.py
```

Скриншоты сохраняются в `%TEMP%\stacklight-shots` (Windows) или `/tmp/stacklight-shots`. Путь к Chrome и адрес сайта заданы константами в начале `scripts/smoke_test.py`.

## Деплой на GitHub Pages

Сайт уже собран в `docs/`. Деплой:

1. Закоммитьте изменения и запушьте в `main`.
2. В репозитории: **Settings → Pages → Source: Deploy from a branch → Branch: `main`, folder: `/docs`**.
3. Дождитесь публикации: `https://<user>.github.io/<repo>/`.

Через GitHub CLI:

```bash
gh api -X POST repos/<owner>/<repo>/pages \
  -f source[branch]=main -f source[path]=/docs
```

Файл `docs/.nojekyll` уже создаётся сборкой, поэтому GitHub Pages не обрабатывает сайт через Jekyll.

### Обновление сайта

```bash
python build.py
git add -A
git commit -m "content: update catalog"
git push
```

GitHub Pages подхватит новый `docs/` автоматически.

## Технические детали

- **Без зависимостей:** сборка использует только стандартную библиотеку Python.
- **Безопасность:** весь пользовательский контент экранируется, HTML из markdown ограничен, внешние ссылки получают `noopener`.
- **SEO:** canonical, Open Graph, Twitter Card, JSON-LD (`Organization`, `WebSite`, `Product`/`Review`, `Article`, `BreadcrumbList`), `sitemap.xml`, `rss.xml`, `robots.txt`.
- **Производительность:** один CSS-файл, один JS-файл, self-hosted woff2, без фреймворков и внешних CDN.
- **Доступность:** skip-link, aria-атрибуты, фокус-стили, поддержка клавиатуры в поиске и меню, `prefers-reduced-motion`.

## Лицензии

- Код и структура проекта — собственность проекта Stacklight.
- Шрифты **Onest** и **Lora** распространяются по лицензии SIL Open Font License 1.1.
- Названия и логотипы упомянутых инструментов принадлежат их правообладателям.

---

Вопросы и партнёрство: [hello@stacklight.site](mailto:hello@stacklight.site)
