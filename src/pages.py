from __future__ import annotations

import json
from urllib.parse import quote

from site_lib import (
    Ctx,
    access_fact_rows,
    access_pills,
    ad_slot,
    article_schema,
    breadcrumb_schema,
    category_card,
    date_ru,
    esc,
    icon,
    inline_md,
    layout,
    logo_mark,
    md_to_html,
    newsletter_form,
    newsletter_inline,
    organization_schema,
    plural,
    reading_label,
    rub_price,
    score_bars,
    tool_card,
    tool_mark,
    tool_review_schema,
    website_schema,
)


def home(ctx: Ctx) -> str:
    site = ctx.site
    hero = site["hero"]
    weekly = site["weekly_stack"]
    weekly_items = []
    for item in weekly["items"]:
        tool = ctx.tool(item["slug"])
        weekly_items.append(
            f"""
<div class="stack-item">
  <div class="stack-item-left">{tool_mark(tool, "sm")}<div><a href="{ctx.u('tools/' + tool['slug'] + '.html')}">{esc(tool['name'])}</a><span>{esc(item['role'])}</span></div></div>
  <span class="stack-item-price">{esc(tool['pricing'].split('·')[0].strip())}</span>
</div>"""
        )
    featured = ctx.featured_tools()[:6]
    total = len(ctx.tools)
    featured_cards = "".join(tool_card(ctx, t) for t in featured)
    category_cards = "".join(category_card(ctx, c) for c in ctx.categories)
    latest = ctx.latest_guides()
    featured_guide = next((g for g in latest if g.get("featured")), latest[0] if latest else None)
    side_guides = [g for g in latest if g is not featured_guide][:2]

    stack_cards = []
    for stack in site["stacks"]:
        marks = "".join(tool_mark(ctx.tool(s), "xs") for s in stack["tools"])
        stack_cards.append(
            f"""
<a class="stack-card" href="{ctx.u(stack['href'])}">
  <span class="stack-number">{esc(stack['number'])}</span>
  <div class="stack-card-top"><div class="stack-marks">{marks}</div><span class="stack-price">{esc(stack['price'])}</span></div>
  <h3>{esc(stack['name'])}</h3>
  <p>{esc(stack['tagline'])}</p>
  <span class="stack-note">{esc(stack['note'])}</span>
  <span class="link-arrow">Разобрать стек {icon('arrow-right', 'icon icon-xs')}</span>
</a>"""
        )

    ticker_items = []
    for cat in ctx.categories:
        ticker_items.append(f"<span>{esc(cat['name'])}</span><span class=\"tick-star\">✳</span>")
    ticker = "".join(ticker_items * 3)

    guide_side = ""
    for g in side_guides:
        guide_side += f"""
<a class="guide-side-card" href="{ctx.u('guides/' + g['slug'] + '.html')}">
  <span class="guide-tag">{esc(g.get('tag', 'Гайд'))}</span>
  <h3>{esc(g['title'])}</h3>
  <span class="guide-meta">{date_ru(g['date'])} · {reading_label(g['reading'])}</span>
</a>"""

    hero_schema = [
        website_schema(ctx),
        organization_schema(ctx),
        {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": "Редакционный выбор Stacklight",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i,
                    "url": f"{str(site['url']).rstrip('/')}/tools/{t['slug']}.html",
                    "name": t["name"],
                }
                for i, t in enumerate(featured, start=1)
            ],
        },
    ]

    content = f"""
<section class="hero">
  <div class="container hero-grid">
    <div class="hero-copy reveal">
      <div class="eyebrow"><span class="eyebrow-dot"></span>{esc(hero['eyebrow'])} <span class="eyebrow-sep">/</span> {esc(site['issue'])}</div>
      <h1 class="hero-title"><span>AI-стек,</span><span>в котором</span><span class="hero-title-em">видно смысл.</span></h1>
      <p class="hero-lead">{esc(hero['lead'])}</p>
      <div class="hero-actions">
        <a class="btn btn-accent" href="{ctx.u('tools/index.html')}">{esc(hero['primary_cta'])} {icon('arrow-right', 'icon icon-sm')}</a>
        <a class="btn btn-outline" href="{ctx.u('methodology.html')}">{esc(hero['secondary_cta'])}</a>
      </div>
      <p class="hero-note">{icon('check-circle', 'icon icon-xs')} {esc(hero['note'])}</p>
    </div>
    <div class="hero-visual reveal">
      <div class="stack-board">
        <div class="stack-board-head">
          <span class="eyebrow">{esc(weekly['label'])}</span>
          <span class="stack-board-score">{esc(weekly['score'])}<small>/10</small></span>
        </div>
        <h2>{esc(weekly['title'])}</h2>
        <p>{esc(weekly['subtitle'])}</p>
        <div class="stack-list">{''.join(weekly_items)}</div>
        <div class="stack-board-foot">
          <span>Итого</span>
          <strong>{esc(weekly['price'])}</strong>
        </div>
      </div>
    </div>
  </div>
</section>

<div class="ticker" aria-hidden="true"><div class="ticker-track">{ticker}</div></div>

<section class="stats-strip">
  <div class="container stats-grid">
    {''.join(f'<div class="stat"><strong>{esc(s["value"])}</strong><span>{esc(s["label"])}</span></div>' for s in site['stats'])}
  </div>
</section>

<section class="section section-shortlist">
  <div class="container">
    <div class="section-head reveal">
      <div><span class="eyebrow">01 / Короткий список</span><h2>С чего начать</h2></div>
      <p class="section-lead">Шесть инструментов, которые мы бы взяли в первый рабочий стек. Без «революций» и обещаний заменить всю команду.</p>
      <a class="link-arrow" href="{ctx.u('tools/index.html')}">Все {total} инструментов {icon('arrow-right', 'icon icon-xs')}</a>
    </div>
    <div class="tools-grid">{featured_cards}</div>
  </div>
</section>

<section class="section section-categories">
  <div class="container">
    <div class="section-head reveal">
      <div><span class="eyebrow">02 / По задачам</span><h2>Не по брендам,<br>а по работе</h2></div>
      <p class="section-lead">Категории собраны вокруг того, что нужно сделать: написать, показать, автоматизировать, не потерять клиента.</p>
    </div>
    <div class="category-grid">{category_cards}</div>
  </div>
</section>

<section class="section section-stacks">
  <div class="container">
    <div class="section-head reveal">
      <div><span class="eyebrow">03 / Стеки</span><h2>Стеки, а не списки</h2></div>
      <p class="section-lead">Мы собираем инструменты в рабочие контуры и считаем стоимость. Не «лучшие сервисы», а совместимые между собой.</p>
    </div>
    <div class="stacks-grid">{''.join(stack_cards)}</div>
  </div>
</section>

<section class="manifesto">
  <div class="container manifesto-inner">
    <span class="eyebrow">Наша позиция</span>
    <p class="manifesto-quote">«AI должен возвращать вам вечер, а не добавлять ещё одну вкладку.»</p>
    <div class="manifesto-foot"><span>Мы оцениваем инструменты по времени, деньгам и нервам. Всё остальное — маркетинг.</span><a class="link-arrow" href="{ctx.u('methodology.html')}">Как мы считаем {icon('arrow-right', 'icon icon-xs')}</a></div>
  </div>
</section>

<section class="section section-guides">
  <div class="container">
    <div class="section-head reveal">
      <div><span class="eyebrow">04 / Полевые заметки</span><h2>Читать перед<br>покупкой</h2></div>
      <p class="section-lead">Практические разборы: сколько стоит, что реально работает и где заканчивается маркетинг.</p>
      <a class="link-arrow" href="{ctx.u('guides/index.html')}">Все гайды {icon('arrow-right', 'icon icon-xs')}</a>
    </div>
    <div class="guides-home-grid">
      <a class="guide-feature" href="{ctx.u('guides/' + featured_guide['slug'] + '.html')}">
        <span class="guide-tag">{esc(featured_guide.get('tag', 'Гайд'))}</span>
        <h3>{esc(featured_guide['title'])}</h3>
        <p>{esc(featured_guide['description'])}</p>
        <span class="guide-meta">{date_ru(featured_guide['date'])} · {reading_label(featured_guide['reading'])}</span>
        <span class="guide-feature-arrow">{icon('arrow-up-right', 'icon')}</span>
      </a>
      <div class="guide-side-list">{guide_side}</div>
    </div>
  </div>
</section>

<section class="section">
  <div class="container">{ad_slot(ctx)}</div>
</section>

<section class="newsletter-band">
  <div class="container newsletter-grid">
    <div>
      <span class="eyebrow">Письмо по понедельникам</span>
      <h2>Один стек.<br>Один разбор.<br><em>Ноль шума.</em></h2>
      <p>Короткий дайджест для тех, кто внедряет AI, а не коллекционирует подписки. Без «10x за неделю» и affiliate-воды.</p>
    </div>
    <div class="newsletter-box">
      {newsletter_form(ctx)}
      <p class="newsletter-fine">Первый выпуск — после запуска рассылки. Пока можно читать <a href="{ctx.u('rss.xml')}">RSS</a>.</p>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        "Stacklight — AI-инструменты, которые окупаются",
        site["description"],
        content,
        body_class="home",
        schemas=hero_schema,
        append_brand=False,
    )


def tools_index(ctx: Ctx) -> str:
    ranked = ctx.featured_tools()
    cards = "".join(tool_card(ctx, t) for t in ranked)
    chips = '<button class="chip is-active" type="button" data-category-filter="all">Все</button>'
    for cat in ctx.categories:
        chips += f'<button class="chip" type="button" data-category-filter="{esc(cat["slug"])}">{esc(cat["name"])}</button>'
    total = len(ctx.tools)
    content = f"""
<div class="page-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Инструменты</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Каталог · {total} {plural(total, ('инструмент', 'инструмента', 'инструментов'))}</span>
        <h1>Инструменты,<br><em>у которых есть работа.</em></h1>
        <p class="page-deck">Отбираем сервисы по времени до пользы, прозрачности цены и реальной применимости в малом бизнесе. Партнёрские ссылки не меняют оценку.</p>
      </div>
      <div class="page-head-note">
        <span class="note-number">{total}</span>
        <p>инструментов в {len(ctx.categories)} категориях. Обновляем каталог и перепроверяем цены по мере изменений.</p>
      </div>
    </div>
  </div>
</div>

<section class="section section-tools-catalog">
  <div class="container">
    <div class="catalog-toolbar" data-directory>
      <div class="catalog-search">
        {icon('search', 'icon')}
        <input type="search" placeholder="Поиск: ChatGPT, рассылки, встречи…" data-directory-search aria-label="Поиск по каталогу">
      </div>
      <div class="catalog-controls">
        <label class="select-wrap"><span class="sr-only">Тип тарифа</span><select data-price-filter><option value="all">Любая цена</option><option value="free">Есть free-тариф</option><option value="paid">Без free-тарифа</option><option value="under2000">До 2 000 ₽/мес</option><option value="under5000">До 5 000 ₽/мес</option></select>{icon('chevron-down', 'icon icon-xs')}</label>
        <label class="switch-wrap"><input type="checkbox" data-free-filter><span class="switch"></span><span>Только free</span></label>
        <label class="select-wrap"><span class="sr-only">Сортировка</span><select data-sort-filter><option value="recommended">По рекомендации</option><option value="rating">По оценке</option><option value="price">Сначала дешевле</option><option value="name">По названию</option></select>{icon('chevron-down', 'icon icon-xs')}</label>
      </div>
    </div>
    <div class="access-filters" data-access-filters>
      <span class="access-filters-label">Доступ из РФ:</span>
      <label class="check-chip"><input type="checkbox" data-access-filter="without_vpn"><span>Без VPN</span></label>
      <label class="check-chip"><input type="checkbox" data-ru-ui-filter><span>Русский интерфейс</span></label>
      <label class="check-chip"><input type="checkbox" data-ru-card-filter><span>Оплата картой РФ</span></label>
    </div>
    <div class="catalog-chips" data-category-chips>{chips}</div>
    <div class="catalog-meta"><span data-filter-count aria-live="polite">{total} {plural(total, ('инструмент', 'инструмента', 'инструментов'))}</span><button class="text-link" type="button" data-share-filters>Скопировать ссылку на подборку {icon('link', 'icon icon-xs')}</button></div>
    <div class="tools-grid catalog-grid" data-tools-grid>{cards}</div>
    <div class="catalog-empty" data-empty-state hidden>
      <span class="catalog-empty-mark">{icon('search', 'icon')}</span>
      <h3>Ничего не нашлось</h3>
      <p>Попробуйте другой запрос или сбросьте фильтры.</p>
      <button class="btn btn-outline" type="button" data-reset-filters>Сбросить фильтры</button>
    </div>
    <div class="catalog-suggest">
      <div><span class="eyebrow">Не нашли свой инструмент?</span><h3>Предложите его в каталог.</h3><p>Мы смотрим на пользу, цену и прозрачность. Плата за попадание в рейтинг не работает.</p></div>
      <a class="btn btn-dark" href="mailto:{esc(ctx.site['contactEmail'])}?subject={quote('Предложить инструмент для Stacklight')}">Предложить {icon('arrow-up-right', 'icon icon-xs')}</a>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        "Каталог AI-инструментов",
        f"Независимый каталог AI-инструментов для малого бизнеса: {total} сервисов, честные оценки, цены и альтернативы.",
        content,
        body_class="page-tools",
        schemas=[
            breadcrumb_schema(ctx, [("Главная", "index.html"), ("Инструменты", "tools/index.html")]),
            {
                "@context": "https://schema.org",
                "@type": "ItemList",
                "name": "Каталог AI-инструментов Stacklight",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": i,
                        "url": f"{str(ctx.site['url']).rstrip('/')}/tools/{t['slug']}.html",
                        "name": t["name"],
                    }
                    for i, t in enumerate(ranked, start=1)
                ],
            },
        ],
    )


def tool_detail(ctx: Ctx, tool: dict) -> str:
    cat = ctx.category(tool["category"])
    alt_cards = "".join(tool_card(ctx, ctx.tool(s), show_compare=False) for s in tool["alternatives"] if s in ctx.tool_map)
    related_guides = [g for g in ctx.latest_guides() if tool["slug"] in g.get("tools", [])][:2]
    guides_html = ""
    for g in related_guides:
        guides_html += f"""
<a class="related-guide" href="{ctx.u('guides/' + g['slug'] + '.html')}">
  <span class="guide-tag">{esc(g.get('tag', 'Гайд'))}</span>
  <h3>{esc(g['title'])}</h3>
  <span class="guide-meta">{reading_label(g['reading'])}</span>
</a>"""
    out_url = tool.get("affiliateUrl") or tool["website"]
    affiliate = bool(tool.get("affiliateUrl") or tool.get("affiliate"))
    rel = "sponsored nofollow noopener" if affiliate else "noopener"
    disclosure = (
        "Это партнёрская ссылка. Мы можем получить комиссию, если вы оформите подписку. На оценку это не влияет."
        if affiliate
        else "Ссылка ведёт на официальный сайт. Партнёрских отношений с сервисом нет."
    )
    badges = []
    if tool.get("sponsored"):
        badges.append('<span class="badge badge-partner">Партнёр</span>')
    for b in tool.get("badges", []):
        badges.append(f'<span class="badge">{esc(b)}</span>')
    review_paragraphs = "".join(f"<p>{inline_md(p)}</p>" for p in tool.get("review", []))
    pros = "".join(f"<li>{inline_md(p)}</li>" for p in tool.get("pros", []))
    cons = "".join(f"<li>{inline_md(c)}</li>" for c in tool.get("cons", []))
    content = f"""
<div class="container">
  <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><a href="{ctx.u('tools/index.html')}">Инструменты</a><span>/</span><span>{esc(tool['name'])}</span></nav>
  <header class="tool-detail-head">
    <div class="tool-detail-title">
      {tool_mark(tool, "lg")}
      <div>
        <div class="tool-kicker"><a href="{ctx.u('categories/' + cat['slug'] + '.html')}">{esc(cat['name'])}</a></div>
        <h1>{esc(tool['name'])}</h1>
        <p>{esc(tool['tagline'])}</p>
        <div class="tool-badges">{"".join(badges)}<span class="badge badge-ghost">Обновлено {date_ru(tool['updated'])}</span></div>
        {access_pills(tool)}
      </div>
    </div>
    <div class="tool-detail-score">
      <span class="score-big">{tool['rating']}</span>
      <span class="score-caption">Stacklight score<br>из 5</span>
    </div>
  </header>

  <div class="tool-detail-layout">
    <article class="prose tool-prose">
      <p class="tool-summary">{esc(tool['summary'])}</p>
      {review_paragraphs}
      <div class="pros-cons">
        <div class="pros-cons-col pros-col"><h2>Что хорошо</h2><ul>{pros}</ul></div>
        <div class="pros-cons-col cons-col"><h2>Где осторожно</h2><ul>{cons}</ul></div>
      </div>
      <h2>Оценка по критериям</h2>
      {score_bars(tool)}
      <div class="verdict-box"><span class="eyebrow">Вердикт</span><p>{esc(tool['verdict'])}</p></div>
      <div class="use-case-row">
        <span class="eyebrow">Лучше всего для</span>
        <div class="use-tags">{''.join(f'<span class="tag">{esc(u)}</span>' for u in tool.get('useCases', []))}</div>
      </div>
      <div class="tool-disclosure">{icon('alert', 'icon icon-xs')} <span>{esc(disclosure)} <a href="{ctx.u('disclosure.html')}">Как это работает</a>.</span></div>
    </article>

    <aside class="tool-sidebar">
      <div class="sidebar-card">
        <span class="eyebrow">Стоимость</span>
        <p class="sidebar-price">{esc(tool['pricing'])}</p>
        <p class="sidebar-rub">{rub_price(ctx, tool)} <span>ориентир</span></p>
        <a class="btn btn-accent btn-block" href="{esc(out_url)}" target="_blank" rel="{rel}" data-tool="{esc(tool['slug'])}">{('Перейти на сайт' if tool.get('freePlan') else 'Посмотреть тарифы')} {icon('arrow-up-right', 'icon icon-xs')}</a>
        <p class="sidebar-fine">{esc(disclosure)}</p>
        <p class="access-note">{icon('alert', 'icon icon-xs')} {esc(tool.get('accessNote', ''))}</p>
        <dl class="fact-list">
          <div><dt>Бесплатный тариф</dt><dd>{'Да' if tool.get('freePlan') else 'Нет'}</dd></div>
          {access_fact_rows(ctx, tool)}
          <div><dt>Лучше всего</dt><dd>{esc(tool['bestFor'])}</dd></div>
          <div><dt>Категория</dt><dd><a href="{ctx.u('categories/' + cat['slug'] + '.html')}">{esc(cat['name'])}</a></dd></div>
        </dl>
        <p class="price-note">{esc(ctx.site.get('pricing', {}).get('note', ''))}</p>
        <div class="sidebar-actions">
          <button class="btn btn-outline btn-block" type="button" data-save="{esc(tool['slug'])}" aria-pressed="false">{icon('bookmark', 'icon icon-xs')} Сохранить</button>
          <button class="btn btn-ghost btn-block" type="button" data-compare="{esc(tool['slug'])}">{icon('plus', 'icon icon-xs')} К сравнению</button>
        </div>
      </div>
      <div class="sidebar-note">
        <span class="eyebrow">Нашли неточность?</span>
        <p>Цены и функции меняются. Если что-то устарело, напишите — проверим.</p>
        <a class="text-link" href="mailto:{esc(ctx.site['contactEmail'])}?subject={quote('Неточность в обзоре ' + tool['name'])}">Сообщить об ошибке {icon('arrow-right', 'icon icon-xs')}</a>
      </div>
    </aside>
  </div>

  <section class="section related-section">
    <div class="section-head compact"><div><span class="eyebrow">Альтернативы</span><h2>Что ещё посмотреть</h2></div><a class="link-arrow" href="{ctx.u('compare.html?tools=' + tool['slug'])}">Сравнить {icon('arrow-right', 'icon icon-xs')}</a></div>
    <div class="tools-grid">{alt_cards}</div>
  </section>

  {f'<section class="section related-section"><div class="section-head compact"><div><span class="eyebrow">Читать дальше</span><h2>По теме</h2></div></div><div class="related-guides">{guides_html}</div></section>' if guides_html else ''}

  <div class="mobile-buybar">
    <div class="mobile-buybar-copy"><strong>{rub_price(ctx, tool)}</strong><span>{esc(tool['pricing'])}</span></div>
    <a class="btn btn-accent" href="{esc(out_url)}" target="_blank" rel="{rel}" data-tool="{esc(tool['slug'])}">{('Попробовать' if tool.get('freePlan') else 'К тарифам')} {icon('arrow-up-right', 'icon icon-xs')}</a>
  </div>
</div>
"""
    return layout(
        ctx,
        f"{tool['name']}: обзор, цена и альтернативы",
        tool["summary"],
        content,
        body_class="page-tool",
        og_image_path=f"assets/og/tools/{tool['slug']}.png",
        schemas=[
            breadcrumb_schema(
                ctx,
                [
                    ("Главная", "index.html"),
                    ("Инструменты", "tools/index.html"),
                    (cat["name"], f"categories/{cat['slug']}.html"),
                    (tool["name"], f"tools/{tool['slug']}.html"),
                ],
            ),
            tool_review_schema(ctx, tool),
        ],
    )


def categories_index(ctx: Ctx) -> str:
    cards = "".join(category_card(ctx, c) for c in ctx.categories)
    content = f"""
<div class="page-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Категории</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Категории</span>
        <h1>Начните<br><em>с задачи.</em></h1>
        <p class="page-deck">Инструменты быстро устаревают, задачи — нет. Мы сгруппировали каталог по работе, которую нужно сделать, а не по громкости запуска.</p>
      </div>
      <div class="page-head-note"><span class="note-number">8</span><p>категорий. В каждой — только сервисы, которые проходят наш минимальный порог по цене и применимости.</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="category-grid category-grid-page">{cards}</div>
    <div class="category-explain">
      <div><span class="eyebrow">Как мы делим</span><h2>Один инструмент — одна основная задача.</h2></div>
      <p>Если сервис умеет всё, мы относим его туда, где он сильнее всего. Поэтому в категории «AI-ассистенты» нет планировщиков, а в «Автоматизации» — генераторов картинок. Так проще сравнивать.</p>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        "Категории AI-инструментов",
        "AI-инструменты по задачам: ассистенты, текст, дизайн, видео, автоматизация, маркетинг, поддержка и продуктивность.",
        content,
        body_class="page-categories",
        schemas=[breadcrumb_schema(ctx, [("Главная", "index.html"), ("Категории", "categories/index.html")])],
    )


def category_detail(ctx: Ctx, cat: dict) -> str:
    tools = sorted(ctx.tools_in_category(cat["slug"]), key=lambda t: (-float(t["rating"]), t["name"].lower()))
    cards = "".join(tool_card(ctx, t) for t in tools)
    guides = [g for g in ctx.latest_guides() if any(ctx.tool(s)["category"] == cat["slug"] for s in g.get("tools", []) if s in ctx.tool_map)][:2]
    guides_html = "".join(
        f'<a class="related-guide" href="{ctx.u("guides/" + g["slug"] + ".html")}"><span class="guide-tag">{esc(g.get("tag", "Гайд"))}</span><h3>{esc(g["title"])}</h3><span class="guide-meta">{reading_label(g["reading"])}</span></a>'
        for g in guides
    )
    content = f"""
<div class="category-hero" style="--accent:{esc(cat.get('accent', '#f0522b'))}">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><a href="{ctx.u('categories/index.html')}">Категории</a><span>/</span><span>{esc(cat['name'])}</span></nav>
    <div class="category-hero-grid">
      <div>
        <span class="category-hero-icon">{icon(cat.get('icon', 'sparkles'))}</span>
        <span class="eyebrow">{len(tools)} {plural(len(tools), ('инструмент', 'инструмента', 'инструментов'))} · {esc(cat['job'])}</span>
        <h1>{esc(cat['name'])}</h1>
        <p class="page-deck">{esc(cat['description'])}</p>
      </div>
      <div class="category-hero-note"><span>{esc(cat['short'])}</span><a class="link-arrow" href="{ctx.u('methodology.html')}">Как мы оцениваем {icon('arrow-right', 'icon icon-xs')}</a></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="tools-grid">{cards}</div>
    {f'<div class="related-section"><div class="section-head compact"><div><span class="eyebrow">По теме</span><h2>Гайды</h2></div></div><div class="related-guides">{guides_html}</div></div>' if guides_html else ''}
    <div class="category-back"><a class="text-link" href="{ctx.u('categories/index.html')}">{icon('arrow-left', 'icon icon-xs')} Все категории</a><a class="text-link" href="{ctx.u('tools/index.html')}">Смотреть весь каталог {icon('arrow-right', 'icon icon-xs')}</a></div>
  </div>
</section>
"""
    return layout(
        ctx,
        f"{cat['name']}: обзоры AI-инструментов",
        cat["description"],
        content,
        body_class="page-category",
        og_image_path=f"assets/og/categories/{cat['slug']}.png",
        schemas=[
            breadcrumb_schema(
                ctx,
                [("Главная", "index.html"), ("Категории", "categories/index.html"), (cat["name"], f"categories/{cat['slug']}.html")],
            )
        ],
    )


def guides_index(ctx: Ctx) -> str:
    guides = ctx.latest_guides()
    featured = guides[0]
    rest = guides[1:]
    cards = "".join(
        f"""
<a class="guide-card" href="{ctx.u('guides/' + g['slug'] + '.html')}">
  <div class="guide-card-top"><span class="guide-tag">{esc(g.get('tag', 'Гайд'))}</span><span class="guide-meta">{reading_label(g['reading'])}</span></div>
  <h2>{esc(g['title'])}</h2>
  <p>{esc(g['description'])}</p>
  <span class="guide-card-foot">{date_ru(g['date'])} {icon('arrow-up-right', 'icon icon-xs')}</span>
</a>"""
        for g in rest
    )
    content = f"""
<div class="page-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Гайды</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Полевые заметки · {len(guides)} материалов</span>
        <h1>Гайды<br><em>без воды.</em></h1>
        <p class="page-deck">Сколько стоит, что реально экономит время и где заканчивается маркетинг. Пишем для малого бизнеса, а не для конференций.</p>
      </div>
      <div class="page-head-note"><span class="note-number">16.11</span><p>последнее обновление каталога и гайдов. Проверяем цены и ссылки перед публикацией.</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container">
    <a class="guide-hero-card" href="{ctx.u('guides/' + featured['slug'] + '.html')}">
      <div class="guide-hero-copy">
        <span class="guide-tag">{esc(featured.get('tag', 'Гайд'))}</span>
        <h2>{esc(featured['title'])}</h2>
        <p>{esc(featured['description'])}</p>
        <span class="guide-meta">{date_ru(featured['date'])} · {reading_label(featured['reading'])}</span>
      </div>
      <div class="guide-hero-aside"><span>Главный материал</span>{icon('arrow-up-right', 'icon')}</div>
    </a>
    <div class="guides-grid">{cards}</div>
    {newsletter_inline(ctx)}
  </div>
</section>
"""
    return layout(
        ctx,
        "Гайды по AI для малого бизнеса",
        "Практические гайды по AI-инструментам: бюджеты, сравнения, автоматизация, безопасность и внедрение в малом бизнесе.",
        content,
        body_class="page-guides",
        schemas=[breadcrumb_schema(ctx, [("Главная", "index.html"), ("Гайды", "guides/index.html")])],
    )


def guide_detail(ctx: Ctx, guide: dict) -> str:
    toc: list[tuple[str, str]] = []
    body = md_to_html(guide["content"], ctx, toc)
    toc_html = "".join(f'<a href="#{esc(hid)}">{esc(label)}</a>' for hid, label in toc)
    related = [ctx.tool(s) for s in guide.get("tools", []) if s in ctx.tool_map]
    related_cards = "".join(tool_card(ctx, t, show_compare=False) for t in related[:3])
    other_guides = [g for g in ctx.latest_guides() if g["slug"] != guide["slug"]][:2]
    other_html = "".join(
        f'<a class="related-guide" href="{ctx.u("guides/" + g["slug"] + ".html")}"><span class="guide-tag">{esc(g.get("tag", "Гайд"))}</span><h3>{esc(g["title"])}</h3><span class="guide-meta">{reading_label(g["reading"])}</span></a>'
        for g in other_guides
    )
    content = f"""
<div class="container">
  <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><a href="{ctx.u('guides/index.html')}">Гайды</a><span>/</span><span>{esc(guide.get('tag', 'Гайд'))}</span></nav>
  <header class="article-header">
    <div class="article-meta-top"><span class="guide-tag">{esc(guide.get('tag', 'Гайд'))}</span><span>{reading_label(guide['reading'])}</span></div>
    <h1>{esc(guide['title'])}</h1>
    <p class="article-deck">{esc(guide['description'])}</p>
    <div class="article-byline">
      <span class="byline-mark">{logo_mark('brand-mark')}</span>
      <span>Редакция Stacklight</span><span class="byline-dot">·</span><span>{date_ru(guide['date'])}</span>
      {f'<span class="byline-dot">·</span><span>Обновлено {date_ru(guide["updated"])}</span>' if guide.get('updated') else ''}
    </div>
  </header>

  <div class="article-layout">
    <aside class="article-toc" aria-label="Содержание">
      <span class="eyebrow">Содержание</span>
      {toc_html}
      <div class="toc-actions"><button class="text-link" type="button" data-copy-link>Скопировать ссылку</button></div>
    </aside>
    <article class="prose article-body">
      {body}
      <div class="article-end">
        <div class="article-end-cta">
          <span class="eyebrow">Продолжить</span>
          <h2>Соберите свой стек</h2>
          <p>Сравните инструменты из материала по цене, free-тарифу и оценке. Без регистрации.</p>
          <a class="btn btn-accent" href="{ctx.u('compare.html')}">Открыть сравнение {icon('arrow-right', 'icon icon-xs')}</a>
        </div>
        {newsletter_inline(ctx)}
      </div>
    </article>
  </div>

  {f'<section class="section related-section"><div class="section-head compact"><div><span class="eyebrow">Из материала</span><h2>Инструменты</h2></div><a class="link-arrow" href="{ctx.u('tools/index.html')}">Весь каталог {icon('arrow-right', 'icon icon-xs')}</a></div><div class="tools-grid">{related_cards}</div></section>' if related_cards else ''}
  <section class="section related-section"><div class="section-head compact"><div><span class="eyebrow">Читать дальше</span><h2>Ещё гайды</h2></div></div><div class="related-guides">{other_html}</div></section>
</div>
"""
    return layout(
        ctx,
        guide["title"],
        guide["description"],
        content,
        body_class="page-article",
        og_type="article",
        og_image_path=f"assets/og/guides/{guide['slug']}.png",
        schemas=[
            breadcrumb_schema(
                ctx,
                [("Главная", "index.html"), ("Гайды", "guides/index.html"), (guide["title"], f"guides/{guide['slug']}.html")],
            ),
            article_schema(ctx, guide),
        ],
    )


def compare_page(ctx: Ctx) -> str:
    content = f"""
<div class="page-head compact-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Сравнение</span></nav>
    <span class="eyebrow">Собрать стек</span>
    <h1>Сравните<br><em>без таблиц в Notion.</em></h1>
    <p class="page-deck">Выберите до трёх инструментов. Сравним цену, free-тариф, оценки и ограничения. Ссылку можно сохранить и отправить команде.</p>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="compare-app" data-compare-app>
      <div class="compare-picker">
        <div class="compare-picker-head"><span class="eyebrow">Добавить инструмент</span><span class="compare-limit">до 3</span></div>
        <div class="compare-search">{icon('search', 'icon')}<input type="search" placeholder="Найти инструмент…" data-compare-search aria-label="Найти инструмент для сравнения"></div>
        <div class="compare-options" data-compare-options></div>
      </div>
      <div class="compare-stage" data-compare-stage>
        <div class="compare-empty" data-compare-empty>
          <span class="compare-empty-icon">{icon('layers', 'icon')}</span>
          <h2>Пока пусто</h2>
          <p>Добавьте два или три инструмента из списка слева — или начните с готовой пары.</p>
          <div class="compare-suggestions">
            <button class="btn btn-outline btn-sm" type="button" data-compare-preset="chatgpt,claude">ChatGPT vs Claude</button>
            <button class="btn btn-outline btn-sm" type="button" data-compare-preset="zapier,make">Zapier vs Make</button>
            <button class="btn btn-outline btn-sm" type="button" data-compare-preset="canva,midjourney">Canva vs Midjourney</button>
          </div>
        </div>
        <div class="compare-table-wrap" data-compare-table-wrap hidden></div>
      </div>
    </div>
    <noscript><p class="noscript-note">Для сравнения нужен JavaScript. Все инструменты доступны в <a href="{ctx.u('tools/index.html')}">каталоге</a>.</p></noscript>
    <div class="compare-help">
      <div><span class="eyebrow">Как читать сравнение</span><h2>Цена — не единственная строка.</h2></div>
      <p>Смотрите на стоимость в пересчёте на задачу, а не на месяц. Инструмент за $20, который экономит 4 часа, часто выгоднее бесплатного, который требует двух часов настройки. И проверяйте лимиты: «free» не всегда значит «достаточно».</p>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        "Сравнение AI-инструментов",
        "Сравните AI-инструменты по цене, бесплатному тарифу, оценке и ограничениям. До трёх сервисов в одной таблице.",
        content,
        body_class="page-compare",
        schemas=[breadcrumb_schema(ctx, [("Главная", "index.html"), ("Сравнение", "compare.html")])],
    )


def saved_page(ctx: Ctx) -> str:
    content = f"""
<div class="page-head compact-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Сохранённое</span></nav>
    <span class="eyebrow">Ваш список</span>
    <h1>Сохранённые<br><em>инструменты.</em></h1>
    <p class="page-deck">Список хранится в вашем браузере. Без регистрации, без профиля и без «мы отправим вам 12 писем».</p>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="saved-app" data-saved-app>
      <div class="saved-empty" data-saved-empty>
        <span class="compare-empty-icon">{icon('bookmark', 'icon')}</span>
        <h2>Здесь пока пусто</h2>
        <p>Нажимайте на закладку в карточках инструментов — и они появятся здесь.</p>
        <a class="btn btn-dark" href="{ctx.u('tools/index.html')}">Открыть каталог {icon('arrow-right', 'icon icon-xs')}</a>
      </div>
      <div class="tools-grid" data-saved-grid></div>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        "Сохранённые инструменты",
        "Ваш список AI-инструментов, сохранённый локально в браузере.",
        content,
        body_class="page-saved",
    )


def simple_page(ctx: Ctx, page: dict) -> str:
    body = md_to_html(page["content"], ctx)
    eyebrow = page.get("eyebrow", "Stacklight")
    updated = page.get("updated")
    content = f"""
<div class="container page-static">
  <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>{esc(page['title'])}</span></nav>
  <header class="page-static-head">
    <span class="eyebrow">{esc(eyebrow)}</span>
    <h1>{esc(page['title'])}</h1>
    <p class="page-deck">{esc(page['description'])}</p>
    {f'<span class="page-updated">Обновлено {date_ru(updated)}</span>' if updated else ''}
  </header>
  <div class="page-static-layout">
    <article class="prose page-prose">{body}</article>
    <aside class="page-aside">
      <div class="aside-card">
        <span class="eyebrow">Stacklight</span>
        <p>Независимый каталог AI-инструментов для малого бизнеса и фрилансеров.</p>
        <a class="text-link" href="{ctx.u('methodology.html')}">Методика {icon('arrow-right', 'icon icon-xs')}</a>
        <a class="text-link" href="{ctx.u('partners.html')}">Партнёрам {icon('arrow-right', 'icon icon-xs')}</a>
        <a class="text-link" href="{ctx.u('contact.html')}">Написать {icon('arrow-right', 'icon icon-xs')}</a>
      </div>
    </aside>
  </div>
</div>
"""
    return layout(
        ctx,
        page["title"],
        page["description"],
        content,
        body_class="page-static",
        schemas=[
            breadcrumb_schema(ctx, [("Главная", "index.html"), (page["title"], f"{page['slug']}.html")]),
        ],
    )


def partners_page(ctx: Ctx) -> str:
    formats = ""
    for fmt in ctx.site.get("partnerFormats", []):
        details = "".join(f"<li>{icon('check', 'icon icon-xs')} {esc(d)}</li>" for d in fmt.get("details", []))
        formats += f"""
<div class="partner-card">
  <div class="partner-card-top"><span class="eyebrow">Формат</span><span class="partner-price">{esc(fmt['price'])}</span></div>
  <h2>{esc(fmt['name'])}</h2>
  <p>{esc(fmt['description'])}</p>
  <ul class="partner-details">{details}</ul>
  <a class="btn btn-outline btn-block" href="mailto:{esc(ctx.site['contactEmail'])}?subject={quote('Партнёрство: ' + fmt['name'])}">Запросить условия {icon('arrow-up-right', 'icon icon-xs')}</a>
</div>"""
    content = f"""
<div class="page-head partners-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Партнёрам</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Реклама и партнёрство</span>
        <h1>Реклама, которая<br><em>не притворяется редакцией.</em></h1>
        <p class="page-deck">Мы берём мало партнёров и всегда помечаем платные размещения. Читатели должны понимать, где редакционный выбор, а где — коммерческий блок.</p>
      </div>
      <div class="page-head-note"><span class="note-number">3</span><p>формата: featured placement, category takeover и спонсор письма. Без нативных «обзоров» за деньги.</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="partner-principles">
      <div><span class="eyebrow">Принцип 01</span><h3>Пометка обязательна</h3><p>Партнёрский блок всегда подписан «Партнёр» или «Спонсор». Мы не маскируем рекламу под редакционный текст.</p></div>
      <div><span class="eyebrow">Принцип 02</span><h3>Оценка не продаётся</h3><p>Оплата не меняет Stacklight score. Если продукт слабый, мы скажем об этом даже в партнёрском блоке.</p></div>
      <div><span class="eyebrow">Принцип 03</span><h3>Только релевантное</h3><p>Не берём crypto-казино, «инвестиции без риска» и продукты, которые обещают заменить все процессы одной кнопкой.</p></div>
    </div>
    <div class="partner-formats">{formats}</div>
    <div class="partner-audience">
      <div><span class="eyebrow">Кому мы полезны</span><h2>Не «миллионная аудитория».<br>Маленькая, но по делу.</h2></div>
      <div class="partner-audience-copy">
        <p>Stacklight читают фрилансеры, небольшие студии и основатели, которые выбирают инструменты для работы — а не коллекционируют AI-новинки. Мы не публикуем выдуманные цифры трафика: актуальная статистика и медиакит — по запросу.</p>
        <ul><li>{icon('check', 'icon icon-xs')} Прямая ссылка на ваш продукт с UTM-метками.</li><li>{icon('check', 'icon icon-xs')} Отчёт по переходам после размещения.</li><li>{icon('check', 'icon icon-xs')} Возможность согласовать формулировки, но не оценку.</li></ul>
      </div>
    </div>
    <div class="partner-cta">
      <div><span class="eyebrow">Начать</span><h2>Расскажите о продукте.</h2><p>Ответим в течение двух рабочих дней и скажем честно, подходите ли вы аудитории.</p></div>
      <div class="partner-cta-actions">
        <a class="btn btn-accent" href="mailto:{esc(ctx.site['contactEmail'])}?subject={quote('Партнёрство со Stacklight')}">Написать нам {icon('mail', 'icon icon-xs')}</a>
        <a class="btn btn-ghost" href="{ctx.u('contact.html')}">Все контакты</a>
      </div>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        "Реклама и партнёрство",
        "Реклама в Stacklight: честные партнёрские форматы для AI-продуктов, которые подходят аудитории малого бизнеса.",
        content,
        body_class="page-partners",
        schemas=[breadcrumb_schema(ctx, [("Главная", "index.html"), ("Партнёрам", "partners.html")])],
    )


def contact_page(ctx: Ctx) -> str:
    email = ctx.site["contactEmail"]
    content = f"""
<div class="container page-static">
  <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Контакты</span></nav>
  <header class="page-static-head">
    <span class="eyebrow">Контакты</span>
    <h1>Напишите<br><em>по делу.</em></h1>
    <p class="page-deck">Предложить инструмент, сообщить об ошибке, обсудить партнёрство или просто сказать, что сработало в вашем стеке. Отвечаем в течение двух рабочих дней.</p>
  </header>
  <div class="contact-grid">
    <a class="contact-card" href="mailto:{esc(email)}"><span class="eyebrow">Почта</span><h2>{esc(email)}</h2><p>Общие вопросы, предложения и партнёрство.</p><span class="text-link">Открыть письмо {icon('arrow-up-right', 'icon icon-xs')}</span></a>
    <a class="contact-card" href="{esc(ctx.site.get('github', '#'))}/issues/new" target="_blank" rel="noopener"><span class="eyebrow">GitHub</span><h2>Открыть issue</h2><p>Быстрый способ сообщить об ошибке или предложить правку.</p><span class="text-link">Перейти {icon('arrow-up-right', 'icon icon-xs')}</span></a>
    <div class="contact-card"><span class="eyebrow">Ответ</span><h2>1–2 дня</h2><p>Обычно быстрее. Без чат-бота, который делает вид, что понял.</p></div>
  </div>
  <div class="contact-form-wrap">
    <div><span class="eyebrow">Форма</span><h2>Или напишите здесь.</h2><p>Форма откроет ваш почтовый клиент с готовым письмом. Если он не настроен, используйте адрес выше.</p></div>
    <form class="contact-form" data-contact-form data-email="{esc(email)}">
      <label>Ваше имя<input type="text" name="name" placeholder="Как к вам обращаться" required></label>
      <label>Email<input type="email" name="email" placeholder="you@company.com" required></label>
      <label>Тема<select name="topic"><option>Предложить инструмент</option><option>Сообщить об ошибке</option><option>Партнёрство</option><option>Другое</option></select></label>
      <label>Сообщение<textarea name="message" rows="4" placeholder="Коротко о деле" required></textarea></label>
      <button class="btn btn-accent" type="submit">Составить письмо {icon('arrow-right', 'icon icon-xs')}</button>
    </form>
  </div>
</div>
"""
    return layout(
        ctx,
        "Контакты",
        "Связаться с редакцией Stacklight: предложить инструмент, сообщить об ошибке или обсудить партнёрство.",
        content,
        body_class="page-contact",
        schemas=[breadcrumb_schema(ctx, [("Главная", "index.html"), ("Контакты", "contact.html")])],
    )


def not_found(ctx: Ctx) -> str:
    content = f"""
<div class="container not-found">
  <span class="eyebrow">Ошибка 404</span>
  <h1>404</h1>
  <h2>Эта страница ушла<br><em>в архив.</em></h2>
  <p>Ссылка устарела, или мы что-то переименовали. Начните с каталога — там всё на месте.</p>
  <div class="not-found-actions">
    <a class="btn btn-accent" href="{ctx.u('index.html')}">На главную {icon('arrow-right', 'icon icon-xs')}</a>
    <a class="btn btn-outline" href="{ctx.u('tools/index.html')}">В каталог</a>
    <button class="btn btn-ghost" type="button" data-search-open">Поиск</button>
  </div>
</div>
"""
    return layout(
        ctx,
        "Страница не найдена",
        "Страница не найдена. Вернитесь в каталог AI-инструментов Stacklight.",
        content,
        body_class="page-404",
        schemas=[],
    )
