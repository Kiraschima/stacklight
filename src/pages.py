from __future__ import annotations

import json
from urllib.parse import quote

from site_lib import (
    ACCESS_LABELS,
    Ctx,
    PLAN_LABELS,
    access_fact_rows,
    access_pills,
    ad_slot,
    application_schema,
    article_schema,
    breadcrumb_schema,
    byn_amount,
    category_card,
    date_ru,
    esc,
    icon,
    inline_md,
    item_list_schema,
    layout,
    logo_mark,
    md_to_html,
    newsletter_form,
    newsletter_inline,
    organization_schema,
    plan_kind,
    plural,
    price_line,
    reading_label,
    rub_price,
    safe_url,
    score_bars,
    tool_card,
    tool_mark,
    tool_review_schema,
    trust_panel,
    webpage_schema,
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
  <div class="stack-item-left">{tool_mark(ctx, tool, "sm")}<div><a href="{ctx.u('tools/' + tool['slug'] + '.html')}">{esc(tool['name'])}</a><span>{esc(item['role'])}</span></div></div>
  <span class="stack-item-price">{esc(tool['pricing'].split('·')[0].strip())}</span>
</div>"""
        )
    featured = ctx.featured_tools()[:6]
    total = len(ctx.tools)
    featured_cards = "".join(tool_card(ctx, t) for t in featured)
    new_total = sum(1 for t in ctx.tools if t.get("added"))
    new_cards = "".join(tool_card(ctx, t) for t in ctx.new_tools(6))
    category_cards = "".join(category_card(ctx, c) for c in ctx.categories)
    latest = ctx.latest_guides()
    featured_guide = next((g for g in latest if g.get("featured")), latest[0] if latest else None)
    side_guides = [g for g in latest if g is not featured_guide][:2]

    stack_cards = []
    for stack in site["stacks"]:
        marks = "".join(tool_mark(ctx, ctx.tool(s), "xs") for s in stack["tools"])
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

<section class="section section-new">
  <div class="container">
    <div class="section-head reveal">
      <div><span class="eyebrow">02 / Новое в каталоге</span><h2>Свежие<br>инструменты</h2></div>
      <p class="section-lead">{new_total} новых сервисов — от Copilot и Mistral до Synthesia и VEED. Шесть, с которых стоит начать: без длинных триалов и подписок «на всякий случай».</p>
      <a class="link-arrow" href="{ctx.u('changelog.html')}">Что нового {icon('arrow-right', 'icon icon-xs')}</a>
    </div>
    <div class="tools-grid">{new_cards}</div>
  </div>
</section>

<section class="section section-categories">
  <div class="container">
    <div class="section-head reveal">
      <div><span class="eyebrow">03 / По задачам</span><h2>Не по брендам,<br>а по работе</h2></div>
      <p class="section-lead">Категории собраны вокруг того, что нужно сделать: написать, показать, автоматизировать, не потерять клиента.</p>
    </div>
    <div class="category-grid">{category_cards}</div>
  </div>
</section>

<section class="section section-stacks">
  <div class="container">
    <div class="section-head reveal">
      <div><span class="eyebrow">04 / Стеки</span><h2>Стеки, а не списки</h2></div>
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
      <div><span class="eyebrow">05 / Полевые заметки</span><h2>Читать перед<br>покупкой</h2></div>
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
        <label class="select-wrap"><span class="sr-only">Страна</span><select data-country-filter><option value="RU">Россия</option><option value="BY">Беларусь</option><option value="OTHER">Другая страна</option></select>{icon('chevron-down', 'icon icon-xs')}</label>
        <label class="select-wrap"><span class="sr-only">Тип тарифа</span><select data-price-filter><option value="all">Любая цена</option><option value="free">Бесплатный тариф</option><option value="trial">Пробный период</option><option value="paid">Без бесплатного тарифа</option><option value="under2000">До 2 000 ₽/мес</option><option value="under5000">До 5 000 ₽/мес</option></select>{icon('chevron-down', 'icon icon-xs')}</label>
        <label class="switch-wrap"><input type="checkbox" data-free-filter><span class="switch"></span><span>Только бесплатные</span></label>
        <label class="select-wrap"><span class="sr-only">Сортировка</span><select data-sort-filter><option value="recommended">По рекомендации</option><option value="rating">По оценке</option><option value="price">Сначала дешевле</option><option value="name">По названию</option></select>{icon('chevron-down', 'icon icon-xs')}</label>
      </div>
    </div>
    <div class="access-filters" data-access-filters>
      <span class="access-filters-label" data-access-label>Доступ из России</span>
      <label class="check-chip"><input type="checkbox" data-access-filter="without_vpn"><span>Без VPN</span></label>
      <label class="check-chip"><input type="checkbox" data-ru-ui-filter><span>Русский интерфейс</span></label>
      <label class="check-chip"><input type="checkbox" data-ru-card-filter><span>Оплата местной картой</span></label>
    </div>
    <p class="catalog-hint" data-country-note hidden>Для Беларуси фильтры доступа и оплаты показывают только подтверждённые варианты. Отсутствие сведений отмечается в обзорах.</p>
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
            webpage_schema(
                ctx,
                "Каталог AI-инструментов",
                f"Независимый каталог AI-инструментов для малого бизнеса: {total} сервисов, честные оценки, цены и альтернативы.",
                "CollectionPage",
            ),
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
    plan = plan_kind(tool)
    evidence = tool.get("pricingEvidence") or {}
    example = evidence.get("useExample", "")
    example_html = f'\n      <h2>Пример задачи</h2><p>{esc(example)}</p>' if example else ""
    price_source = safe_url(evidence.get("url", ""), external_only=True)
    evidence_html = ""
    if price_source != "#":
        checked = date_ru(evidence.get("checked", ""))
        free_limit = evidence.get("freeLimit", "")
        evidence_html = (
            f'\n        <p class="sidebar-fine">Тариф проверен {esc(checked)}. '
            f'<a class="text-link" href="{esc(price_source)}" target="_blank" rel="noopener">Официальные тарифы</a></p>'
        )
        if free_limit:
            evidence_html += f'<p class="sidebar-fine">{esc(free_limit)}</p>'

    belarus = (tool.get("regions") or {}).get("BY", {})
    belarus_html = ""
    if evidence or belarus:
        access = {"without_vpn": "Без VPN", "vpn": "Нужен VPN", "blocked": "Нет официального доступа"}.get(
            belarus.get("access"), "Не проверено"
        )
        payment = {"yes": "Подтверждена", "no": "Недоступна"}.get(belarus.get("card"), "Не проверена")
        belarus_html = (
            f'<div><dt>Доступ из Беларуси</dt><dd>{access}</dd></div>'
            f'<div><dt>Оплата картой Беларуси</dt><dd>{payment}</dd></div>'
        )
        regional_source = safe_url(belarus.get("source", ""), external_only=True)
        if regional_source != "#":
            belarus_html += (
                f'<div><dt>Проверка условий для Беларуси</dt><dd><a href="{esc(regional_source)}" '
                f'target="_blank" rel="noopener">{esc(date_ru(belarus.get("checked", "")))}</a></dd></div>'
            )
        payment_source = safe_url(belarus.get("paymentSource", ""), external_only=True)
        if payment_source != "#":
            belarus_html += (
                f'<div><dt>Условия оплаты</dt><dd><a href="{esc(payment_source)}" target="_blank" '
                f'rel="noopener">{esc(belarus.get("paymentNote", "Справка поставщика"))}</a></dd></div>'
            )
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
    out_url = safe_url(tool.get("affiliateUrl") or tool["website"], external_only=True)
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
      {tool_mark(ctx, tool, "lg")}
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
      {review_paragraphs}{example_html}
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
      {trust_panel(ctx, 'tool', tool.get('checked') or tool.get('updated') or '2026-11-16')}
    </article>

    <aside class="tool-sidebar">
      <div class="sidebar-card">
        <span class="eyebrow">Стоимость</span>
        <p class="sidebar-price">{esc(tool['pricing'])}</p>
        <p class="sidebar-rub">{price_line(ctx, tool)} <span>ориентир</span></p>
        <a class="btn btn-accent btn-block" href="{esc(out_url)}" target="_blank" rel="{rel}" data-tool="{esc(tool['slug'])}">{('Перейти на сайт' if tool.get('freePlan') else 'Посмотреть тарифы')} {icon('arrow-up-right', 'icon icon-xs')}</a>
        <p class="sidebar-fine">{esc(disclosure)}</p>
        <p class="access-note">{icon('alert', 'icon icon-xs')} {esc(tool.get('accessNote', ''))}</p>
        <dl class="fact-list">
          <div><dt>Условия тарифа</dt><dd>{PLAN_LABELS[plan]}</dd></div>
          {access_fact_rows(ctx, tool)}{belarus_html}
          <div><dt>Лучше всего</dt><dd>{esc(tool['bestFor'])}</dd></div>
          <div><dt>Категория</dt><dd><a href="{ctx.u('categories/' + cat['slug'] + '.html')}">{esc(cat['name'])}</a></dd></div>
        </dl>{evidence_html}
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
    <div class="section-head compact"><div><span class="eyebrow">Альтернативы</span><h2>Что ещё посмотреть</h2></div><div class="section-links"><a class="link-arrow" href="{ctx.u('alternatives/' + tool['slug'] + '.html')}">Все альтернативы {icon('arrow-right', 'icon icon-xs')}</a><a class="link-arrow" href="{ctx.u('compare.html?tools=' + tool['slug'])}">Сравнить {icon('arrow-right', 'icon icon-xs')}</a></div></div>
    <div class="tools-grid">{alt_cards}</div>
  </section>

  {f'<section class="section related-section"><div class="section-head compact"><div><span class="eyebrow">Читать дальше</span><h2>По теме</h2></div></div><div class="related-guides">{guides_html}</div></section>' if guides_html else ''}

  <div class="mobile-buybar">
    <div class="mobile-buybar-copy"><strong>{price_line(ctx, tool)}</strong><span>{esc(tool['pricing'])}</span></div>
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
            application_schema(ctx, tool),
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
        schemas=[
            breadcrumb_schema(ctx, [("Главная", "index.html"), ("Категории", "categories/index.html")]),
            webpage_schema(
                ctx,
                "Категории AI-инструментов",
                "AI-инструменты по задачам: ассистенты, текст, дизайн, видео, автоматизация, маркетинг, поддержка и продуктивность.",
                "CollectionPage",
            ),
            item_list_schema(
                ctx,
                "Категории AI-инструментов",
                [(c["name"], f"categories/{c['slug']}.html") for c in ctx.categories],
            ),
        ],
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
            ),
            webpage_schema(ctx, f"{cat['name']}: обзоры AI-инструментов", cat["description"], "CollectionPage"),
            item_list_schema(
                ctx,
                cat["name"],
                [(t["name"], f"tools/{t['slug']}.html") for t in tools],
                cat["short"],
            ),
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
        schemas=[
            breadcrumb_schema(ctx, [("Главная", "index.html"), ("Гайды", "guides/index.html")]),
            webpage_schema(
                ctx,
                "Гайды по AI для малого бизнеса",
                "Практические гайды по AI-инструментам: бюджеты, сравнения, автоматизация, безопасность и внедрение в малом бизнесе.",
                "CollectionPage",
            ),
            item_list_schema(
                ctx,
                "Гайды Stacklight",
                [(g["title"], f"guides/{g['slug']}.html") for g in guides],
            ),
        ],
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
      {trust_panel(ctx, 'guide', guide.get('updated') or guide['date'])}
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
    <div class="utility-cta">
      <div><span class="eyebrow">Готовые разборы</span><h2>Не хотите собирать таблицу вручную?</h2><p>24 готовых сравнения: ChatGPT или Claude, Zapier или Make, Canva или Midjourney — с ценой, доступом из РФ и коротким выводом.</p></div>
      <a class="btn btn-accent" href="{ctx.u('comparisons/index.html')}">Открыть сравнения {icon('arrow-right', 'icon icon-xs')}</a>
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
        schemas=[
            breadcrumb_schema(ctx, [("Главная", "index.html"), ("Сравнение", "compare.html")]),
            webpage_schema(
                ctx,
                "Сравнение AI-инструментов",
                "Сравните AI-инструменты по цене, бесплатному тарифу, оценке и ограничениям. До трёх сервисов в одной таблице.",
                "WebApplication",
            ),
        ],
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
        robots="noindex, follow",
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
            webpage_schema(ctx, page["title"], page["description"]),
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
    endpoint = ctx.site.get("monetization", {}).get("contactEndpoint", "")
    telegram = str((ctx.site.get("social") or {}).get("telegram") or ctx.site.get("telegram") or "").strip()
    telegram_card = ""
    if telegram.startswith("https://"):
        telegram_card = (
            f'<a class="contact-card" href="{esc(telegram)}" target="_blank" rel="noopener">'
            f'<span class="eyebrow">Telegram</span><h2>Написать в Telegram</h2>'
            f'<p>Быстрый вопрос, ссылка на ошибку или предложение по каталогу.</p>'
            f'<span class="text-link">Открыть чат {icon("arrow-up-right", "icon icon-xs")}</span></a>'
        )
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
    {telegram_card}
    <div class="contact-card"><span class="eyebrow">Ответ</span><h2>1–2 дня</h2><p>Обычно быстрее. Без чат-бота, который делает вид, что понял.</p></div>
  </div>
  <div class="contact-form-wrap">
    <div><span class="eyebrow">Форма</span><h2>Или напишите здесь.</h2><p>Сообщение придёт в редакцию. Если сервис недоступен, откроется почтовый клиент с готовым письмом.</p></div>
    <form class="contact-form" method="post" data-contact-form data-endpoint="{esc(endpoint)}" data-email="{esc(email)}" novalidate>
      <label>Ваше имя<input type="text" name="name" placeholder="Как к вам обращаться" autocomplete="name" required></label>
      <label>Email<input type="email" name="email" placeholder="you@company.com" autocomplete="email" required></label>
      <label>Тема<select name="topic"><option>Предложить инструмент</option><option>Сообщить об ошибке</option><option>Партнёрство</option><option>Другое</option></select></label>
      <label>Сообщение<textarea name="message" rows="4" placeholder="Коротко о деле" required></textarea></label>
      <div class="hp-field" aria-hidden="true"><label for="contact-site">Сайт</label><input id="contact-site" type="text" name="website" tabindex="-1" autocomplete="off"></div>
      <button class="btn btn-accent" type="submit">Отправить сообщение {icon('arrow-right', 'icon icon-xs')}</button>
      <p class="form-note">Нажимая кнопку, вы соглашаетесь с <a href="{ctx.u('privacy.html')}">политикой обработки данных</a>.</p>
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


def quiz_page(ctx: Ctx) -> str:
    steps = [
        {
            "id": "task",
            "title": "Что нужно сделать в первую очередь?",
            "hint": "Выберите одну задачу — она задаст направление подбора.",
            "options": [
                {"title": "Тексты и контент", "desc": "Посты, рассылки, сценарии, переводы", "cats": {"writing": 3, "marketing-seo": 2, "assistants": 1}},
                {"title": "Визуал и видео", "desc": "Дизайн, обложки, монтаж, озвучка", "cats": {"design": 3, "video-audio": 3}},
                {"title": "Клиенты и продажи", "desc": "Поддержка, заявки, CRM, встречи", "cats": {"sales-support": 3, "productivity": 2}},
                {"title": "Рутина и процессы", "desc": "Автоматизация, таблицы, документы", "cats": {"automation": 3, "productivity": 2}},
                {"title": "Исследования и анализ", "desc": "Поиск, разбор данных, ассистенты", "cats": {"assistants": 3, "writing": 1}},
            ],
        },
        {
            "id": "ease",
            "title": "Сколько времени готовы потратить на освоение?",
            "hint": "Честный ответ помогает не советовать инструмент, который вы бросите.",
            "options": [
                {"title": "Результат сегодня", "desc": "Готовые шаблоны и минимум настройки", "ease": "high"},
                {"title": "Несколько вечеров", "desc": "Готов разобраться в интерфейсе", "ease": "mid"},
                {"title": "Глубокое освоение", "desc": "Важны контроль, гибкость и интеграции", "ease": "low"},
            ],
        },
        {
            "id": "access",
            "title": "Откуда будете пользоваться инструментами?",
            "hint": "Страна определяет валюту бюджета и условия доступа.",
            "options": [
                {"title": "Желательно без VPN", "desc": "Покажите подходящие варианты с условиями доступа", "access": "prefer"},
                {"title": "Только без VPN и с местной картой", "desc": "Нужны подтверждения доступа и оплаты картой выбранной страны", "access": "strict"},
                {"title": "Доступ и оплату проверю сам", "desc": "Готов рассмотреть сервисы с VPN или зарубежной картой", "access": "any"},
            ],
        },
        {
            "id": "budget",
            "title": "Какой бюджет на весь стек в месяц?",
            "hint": "Сложим ориентировочную стоимость выбранных тарифов.",
            "options": [
                {"title": "Только бесплатно", "desc": "Бесплатные тарифы без ограничения срока", "budget": "free"},
                {"title": "До 2 000 ₽ в месяц", "desc": "Общий лимит на все сервисы", "budget": "low"},
                {"title": "До 5 000 ₽ в месяц", "desc": "Общий лимит на все сервисы", "budget": "mid"},
                {"title": "Без лимита", "desc": "Можно предложить инструменты с ценой по запросу", "budget": "any"},
            ],
        },
        {
            "id": "team",
            "title": "Кто будет пользоваться инструментами?",
            "hint": "Для команды важны места, роли и общие данные.",
            "options": [
                {"title": "Один", "desc": "Фрилансер или соло-предприниматель", "team": "solo"},
                {"title": "Команда 2–5", "desc": "Небольшая студия или отдел", "team": "team"},
                {"title": "6 и больше", "desc": "Нужны роли и администрирование", "team": "company"},
                {"title": "Работаю с клиентами", "desc": "Важны доступы и совместные проекты", "team": "clients"},
            ],
        },
    ]

    total = len(steps)
    steps_html = []
    for index, step in enumerate(steps):
        country_input = ""
        if step["id"] == "access":
            country_input = f"""
        <label class="select-wrap">
          <span class="sr-only">Страна использования</span>
          <select data-quiz-country>
            <option value="RU">Россия</option>
            <option value="BY">Беларусь</option>
            <option value="OTHER">Другая страна</option>
          </select>
          {icon('chevron-down', 'icon icon-xs')}
        </label>"""
        seats_input = ""
        if step["id"] == "team":
            seats_input = """
        <label class="calc-field" data-quiz-seats-field hidden>
          <span class="calc-label">Сколько человек будут пользоваться инструментами?</span>
          <span class="calc-input-wrap"><input type="number" min="2" step="1" inputmode="numeric" data-quiz-seats disabled></span>
        </label>"""
        options_html = []
        for opt in step["options"]:
            attrs = [f'data-label="{esc(opt["title"])}"']
            if opt.get("cats"):
                attrs.append(f'data-cats="{esc(json.dumps(opt["cats"], ensure_ascii=False))}"')
            for key in ("ease", "budget", "access", "team"):
                if opt.get(key):
                    attrs.append(f'data-{key}="{esc(opt[key])}"')
            local_access = ' data-quiz-local-access' if opt.get("access") in ("strict", "prefer") else ""
            budget_label = f' data-quiz-budget-label="{opt["budget"]}"' if opt.get("budget") in ("low", "mid") else ""
            options_html.append(
                f"""
        <label class="quiz-option"{local_access}>
          <input type="radio" name="{esc(step['id'])}" value="{esc(opt['title'])}" {' '.join(attrs)}>
          <span class="quiz-option-body"><strong{budget_label}>{esc(opt['title'])}</strong><span>{esc(opt['desc'])}</span></span>
          <span class="quiz-option-check">{icon('check', 'icon icon-xs')}</span>
        </label>"""
            )
        steps_html.append(
            f"""
      <fieldset class="quiz-step{' is-active' if index == 0 else ''}" data-quiz-step="{index}">
        <legend class="sr-only">{esc(step['title'])}</legend>
        <div class="quiz-step-top"><span class="quiz-step-index">{index + 1:02d} / {total:02d}</span><span class="quiz-step-hint">{esc(step['hint'])}</span></div>
        <h2>{esc(step['title'])}</h2>
        <div class="quiz-options">{country_input}{''.join(options_html)}{seats_input}</div>
      </fieldset>"""
        )

    content = f"""
<div class="page-head quiz-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Подбор стека</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Подбор · 5 вопросов</span>
        <h1>Соберите стек<br><em>под свою работу.</em></h1>
        <p class="page-deck">Подберите до трёх инструментов под задачу, страну и общий бюджет на месяц. Без регистрации.</p>
      </div>
      <div class="page-head-note"><span class="note-number">2</span><p>минуты на прохождение. В конце — ссылки на обзоры, цены и сравнение.</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="quiz-layout">
      <div class="quiz-card" data-quiz>
        <div class="quiz-progress"><span data-quiz-progress style="width:20%"></span></div>
        <form data-quiz-form>
          {''.join(steps_html)}
          <div class="quiz-nav">
            <button class="btn btn-ghost" type="button" data-quiz-back disabled>{icon('arrow-left', 'icon icon-xs')} Назад</button>
            <span class="quiz-nav-note" data-quiz-note>Выберите вариант, чтобы продолжить</span>
            <button class="btn btn-accent" type="button" data-quiz-next disabled>Далее {icon('arrow-right', 'icon icon-xs')}</button>
          </div>
        </form>
        <div class="quiz-result" data-quiz-result tabindex="-1" hidden></div>
      </div>
      <aside class="quiz-aside">
        <div class="quiz-aside-card">
          <span class="eyebrow">Что вы получите</span>
          <ul class="check-list">
            <li>{icon('check-circle', 'icon icon-xs')} До трёх инструментов с объяснением выбора.</li>
            <li>{icon('check-circle', 'icon icon-xs')} Стоимость всего стека и условия доступа.</li>
            <li>{icon('check-circle', 'icon icon-xs')} Ссылки на обзоры и калькулятор окупаемости.</li>
          </ul>
        </div>
        <div class="quiz-aside-note">
          <p>Бесплатные тарифы могут ограничивать число запросов, функции и совместную работу. Оценку бюджета можно уточнить на странице тарифа.</p>
          <a class="text-link" href="{ctx.u('methodology.html')}">Как мы оцениваем {icon('arrow-right', 'icon icon-xs')}</a>
        </div>
        <div class="quiz-aside-card quiz-aside-links">
          <span class="eyebrow">Не хочется отвечать?</span>
          <a href="{ctx.u('tools/index.html')}">Открыть весь каталог {icon('arrow-right', 'icon icon-xs')}</a>
          <a href="{ctx.u('free.html')}">Только бесплатные {icon('arrow-right', 'icon icon-xs')}</a>
          <a href="{ctx.u('compare.html')}">Сравнить вручную {icon('arrow-right', 'icon icon-xs')}</a>
        </div>
      </aside>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        "Подобрать AI-стек под задачу",
        "Подберите до трёх AI-инструментов под свою задачу, страну и общий месячный бюджет. Без регистрации.",
        content,
        body_class="page-quiz",
        schemas=[
            breadcrumb_schema(ctx, [("Главная", "index.html"), ("Подбор стека", "quiz.html")]),
            {
                "@context": "https://schema.org",
                "@type": "WebApplication",
                "name": "Подбор AI-стека Stacklight",
                "applicationCategory": "BusinessApplication",
                "operatingSystem": "Web",
                "url": f"{str(ctx.site['url']).rstrip('/')}/quiz.html",
                "description": "Квиз, который подбирает AI-инструменты под задачу, страну и общий месячный бюджет.",
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "RUB"},
            },
        ],
    )


def calculator_page(ctx: Ctx) -> str:
    content = f"""
<div class="page-head calc-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Калькулятор экономии</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Калькулятор</span>
        <h1>Сколько стоит<br><em>ваша рутина?</em></h1>
        <p class="page-deck">Посчитайте, сколько часов и денег может освободить AI, если передать ему часть повторяющихся задач. Без обещаний «x10 к прибыли».</p>
      </div>
      <div class="page-head-note"><span class="note-number">3</span><p>минуты, чтобы получить ориентир. Все расчёты выполняются в браузере и никуда не отправляются.</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="calc-layout" data-calculator data-usd-rub="{ctx.site.get('pricing', {}).get('usdRub', 100)}" data-usd-byn="{ctx.site.get('pricing', {}).get('usdByn', 2.995)}">
      <div class="calc-card">
        <div class="calc-card-head"><span class="eyebrow">Ваши вводные</span><button class="btn btn-sm btn-ghost" type="button" data-calc-reset>{icon('reset', 'icon icon-xs')} Сбросить</button></div>
        <div class="calc-presets">
          <span>Сценарий:</span>
          <button type="button" data-calc-preset="15">Осторожный</button>
          <button type="button" data-calc-preset="30" class="is-active">Реалистичный</button>
          <button type="button" data-calc-preset="50">Агрессивный</button>
        </div>
        <label class="calc-field">
          <span class="calc-label">Часов рутины в неделю <span>на одного человека</span></span>
          <div class="calc-control">
            <input type="range" min="1" max="40" step="1" value="8" data-calc="hours">
            <output data-calc-out="hours">8 ч</output>
          </div>
        </label>
        <label class="calc-field">
          <span class="calc-label">Сколько человек в процессе <span>команда или вы один</span></span>
          <div class="calc-control">
            <input type="range" min="1" max="20" step="1" value="2" data-calc="people">
            <output data-calc-out="people">2</output>
          </div>
        </label>
        <label class="calc-field">
          <span class="calc-label">Доля рутины, которую можно автоматизировать <span>реалистично — 20–40%</span></span>
          <div class="calc-control">
            <input type="range" min="5" max="80" step="5" value="30" data-calc="share">
            <output data-calc-out="share">30%</output>
          </div>
        </label>
        <div class="calc-row">
          <label class="calc-field">
            <span class="calc-label">Стоимость часа <span>сколько стоит час работы</span></span>
            <div class="calc-input-wrap"><input type="number" min="0" max="20000" step="100" value="1500" data-calc="rate" inputmode="numeric"><span>₽</span></div>
          </label>
          <label class="calc-field">
            <span class="calc-label">Бюджет на инструменты <span>в месяц</span></span>
            <div class="calc-input-wrap"><input type="number" min="0" max="100000" step="1" value="3000" data-calc="budget" inputmode="numeric"><span>₽</span></div>
          </label>
        </div>
        <p class="calc-disclaimer">{icon('alert', 'icon icon-xs')} Это оценка стоимости освобождённого времени, а не гарантированная прибыль. Реальный эффект зависит от процесса.</p>
      </div>
      <aside class="calc-result">
        <span class="eyebrow">Ориентир</span>
        <div class="calc-main"><strong data-calc-output="saved">36 300 ₽</strong><span>стоимость сэкономленного времени в месяц</span></div>
        <dl class="calc-facts">
          <div><dt>Сэкономленные часы</dt><dd data-calc-output="hours-saved">36,3 ч</dd></div>
          <div><dt>Затраты на инструменты</dt><dd data-calc-output="cost">3 000 ₽</dd></div>
          <div><dt>Чистый эффект</dt><dd data-calc-output="net">33 300 ₽</dd></div>
          <div><dt>Чистый эффект в BYN</dt><dd data-calc-output="byn-net">≈ 998 BYN</dd></div>
          <div><dt>За год</dt><dd data-calc-output="year">399 600 ₽</dd></div>
        </dl>
        <p class="calc-verdict" data-calc-output="verdict">Инструменты окупаются с запасом.</p>
        <div class="calc-actions">
          <button class="btn btn-dark btn-block" type="button" data-print>{icon('external', 'icon icon-xs')} Распечатать расчёт</button>
          <a class="btn btn-outline btn-block" href="{ctx.u('quiz.html')}">Подобрать инструменты {icon('arrow-right', 'icon icon-xs')}</a>
        </div>
        <details class="calc-details">
          <summary>Как считается</summary>
          <p>Часы = часы в неделю × число людей × 4,33 недели × доля автоматизации. Деньги = часы × стоимость часа. Чистый эффект = деньги − бюджет на инструменты. Пересчёт в BYN — по ориентиру 100 ₽ и 2,995 BYN за $1; курс меняется.</p>
        </details>
      </aside>
    </div>
    <div class="calc-note-row">
      <div><span class="eyebrow">Что дальше</span><h2>Посчитали — проверьте на практике.</h2><p>Начните с одного процесса и одного бесплатного тарифа. Если эффект есть, масштабируйте; если нет — не покупайте подписку «на всякий случай».</p></div>
      <div class="calc-note-links"><a class="text-link" href="{ctx.u('free.html')}">Бесплатные инструменты {icon('arrow-right', 'icon icon-xs')}</a><a class="text-link" href="{ctx.u('guides/index.html')}">Гайды по внедрению {icon('arrow-right', 'icon icon-xs')}</a></div>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        "Калькулятор экономии от AI",
        "Посчитайте, сколько часов и денег может освободить AI в вашем процессе. Прозрачная формула, без обещаний волшебного роста.",
        content,
        body_class="page-calculator",
        schemas=[breadcrumb_schema(ctx, [("Главная", "index.html"), ("Калькулятор экономии", "calculator.html")])],
    )


def glossary_page(ctx: Ctx) -> str:
    terms = sorted(ctx.glossary, key=lambda item: item["term"].lower())
    groups: dict[str, list[dict]] = {}
    for term in terms:
        letter = term["term"][:1].upper()
        groups.setdefault(letter, []).append(term)
    letters = "".join(f'<a class="glossary-letter" href="#glossary-{esc(letter)}">{esc(letter)}</a>' for letter in sorted(groups))
    groups_html = []
    for letter in sorted(groups):
        cards = []
        for term in groups[letter]:
            tool_links = " ".join(
                f'<a href="{ctx.u("tools/" + slug + ".html")}">{esc(ctx.tool(slug)["name"])}</a>'
                for slug in term.get("tools", [])
                if slug in ctx.tool_map
            )
            search_text = term["term"] + " " + term["definition"] + " " + " ".join(
                ctx.tool(slug)["name"] for slug in term.get("tools", []) if slug in ctx.tool_map
            )
            cards.append(
                f"""
        <article class="glossary-term" id="{esc(term['slug'])}" data-glossary-term data-search="{esc(search_text.lower())}">
          <div class="glossary-term-head"><h3>{esc(term['term'])}</h3><a class="glossary-anchor" href="#{esc(term['slug'])}" aria-label="Ссылка на термин «{esc(term['term'])}»">#</a></div>
          <p>{esc(term['definition'])}</p>
          {f'<div class="glossary-tools"><span>Инструменты:</span> {tool_links}</div>' if tool_links else ''}
        </article>"""
            )
        groups_html.append(
            f"""
      <section class="glossary-group" id="glossary-{esc(letter)}" data-glossary-group>
        <div class="glossary-letter-head"><span>{esc(letter)}</span></div>
        <div class="glossary-grid">{''.join(cards)}</div>
      </section>"""
        )
    terms_count = len(terms)
    content = f"""
<div class="page-head glossary-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Словарь</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Словарь · {terms_count} терминов</span>
        <h1>AI без<br><em>туманных слов.</em></h1>
        <p class="page-deck">Промпт, токен, RAG, галлюцинация — объясняем понятия, которые встречаются в обзорах и вакансиях, простым языком.</p>
      </div>
      <div class="page-head-note"><span class="note-number">{terms_count}</span><p>терминов с определениями и ссылками на инструменты, где это понятие встречается на практике.</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="glossary-toolbar">
      <div class="glossary-search">{icon('search', 'icon')}<input type="search" placeholder="Найти термин: RAG, токен, агент…" data-glossary-search aria-label="Поиск по словарю"></div>
      <div class="glossary-letters" aria-label="Быстрый переход по буквам">{letters}</div>
    </div>
    <div class="glossary-meta"><span data-glossary-count>{terms_count} {plural(terms_count, ('термин', 'термина', 'терминов'))}</span><span class="catalog-hint">Определения — редакционные. Если термин используется по-разному, мы указываем самый частый смысл.</span></div>
    <div data-glossary-list>{''.join(groups_html)}</div>
    <div class="glossary-empty" data-glossary-empty hidden>
      {icon('search', 'icon')}
      <h3>Термин не нашёлся</h3>
      <p>Попробуйте другое слово или <a href="mailto:{esc(ctx.site['contactEmail'])}?subject={quote('Предложить термин для словаря Stacklight')}">предложите термин</a> — мы добавим.</p>
    </div>
    <div class="glossary-cta">
      <div><span class="eyebrow">Дальше</span><h2>Понятия понятны — выбирайте инструменты.</h2><p>В каталоге те же термины встречаются в обзорах, но уже с ценой, доступом из РФ и альтернативами.</p></div>
      <div class="glossary-cta-actions"><a class="btn btn-accent" href="{ctx.u('tools/index.html')}">Открыть каталог {icon('arrow-right', 'icon icon-xs')}</a><a class="btn btn-ghost" href="{ctx.u('quiz.html')}">Подобрать стек</a></div>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        "Словарь AI-терминов",
        f"Понятный словарь AI-терминов: {terms_count} понятий — от промпта и токена до RAG и AI-агентов. Без жаргона, с примерами инструментов.",
        content,
        body_class="page-glossary",
        schemas=[
            breadcrumb_schema(ctx, [("Главная", "index.html"), ("Словарь", "glossary.html")]),
            {
                "@context": "https://schema.org",
                "@type": "DefinedTermSet",
                "name": "Словарь AI-терминов Stacklight",
                "url": f"{str(ctx.site['url']).rstrip('/')}/glossary.html",
                "inLanguage": "ru-RU",
                "hasDefinedTerm": [
                    {
                        "@type": "DefinedTerm",
                        "name": term["term"],
                        "description": term["definition"],
                        "url": f"{str(ctx.site['url']).rstrip('/')}/glossary.html#{term['slug']}",
                    }
                    for term in terms
                ],
            },
        ],
    )


def free_tools_page(ctx: Ctx) -> str:
    free = sorted([t for t in ctx.tools if t.get("freePlan")], key=lambda t: (-float(t["rating"]), t["name"].lower()))
    top = free[:6]
    top_cards = "".join(tool_card(ctx, tool) for tool in top)
    rows = []
    for tool in free:
        access = tool.get("russiaAccess", "")
        access_label = {"without_vpn": "Без VPN", "vpn": "Нужен VPN", "blocked": "Недоступен"}.get(access, "Уточняйте")
        access_class = {"without_vpn": "is-ok", "vpn": "is-warn", "blocked": "is-bad"}.get(access, "")
        rows.append(
            f"""
        <tr>
          <td><a class="free-table-name" href="{ctx.u('tools/' + tool['slug'] + '.html')}">{tool_mark(ctx, tool, 'xs')}<span><strong>{esc(tool['name'])}</strong><small>{esc(ctx.category_name(tool['category']))}</small></span></a></td>
          <td>{esc(tool['pricing'])}</td>
          <td><span class="access-pill {access_class}">{esc(access_label)}</span></td>
          <td>{'Да' if tool.get('russianUI') else '—'}</td>
          <td><a class="text-link" href="{ctx.u('tools/' + tool['slug'] + '.html')}">Обзор {icon('arrow-right', 'icon icon-xs')}</a></td>
        </tr>"""
        )
    content = f"""
<div class="page-head free-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Бесплатные инструменты</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Подборка · {len(free)} инструментов</span>
        <h1>Начать можно<br><em>с нуля.</em></h1>
        <p class="page-deck">Сервисы, у которых есть рабочий бесплатный тариф: без «звонка менеджеру» и обязательной карты. С честными оговорками о лимитах.</p>
      </div>
      <div class="page-head-note"><span class="note-number">{len(free)}</span><p>из {len(ctx.tools)} инструментов каталога дают free-тариф. Это не значит, что его хватит на всё — читайте ограничения.</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="section-head compact"><div><span class="eyebrow">С чего начать</span><h2>Шесть бесплатных, которые не жалко попробовать</h2></div><a class="link-arrow" href="{ctx.u('tools/index.html?free=1')}">Все free-тарифы в каталоге {icon('arrow-right', 'icon icon-xs')}</a></div>
    <div class="tools-grid">{top_cards}</div>
    <div class="free-table-wrap">
      <div class="section-head compact"><div><span class="eyebrow">Полный список</span><h2>Все free-тарифы каталога</h2></div></div>
      <div class="free-table-scroll">
        <table class="free-table">
          <caption class="sr-only">Бесплатные AI-инструменты: тарифы, доступ из России и русский интерфейс</caption>
          <thead><tr><th scope="col">Инструмент</th><th scope="col">Тарифы</th><th scope="col">Доступ из РФ</th><th scope="col">RU</th><th scope="col"><span class="sr-only">Обзор</span></th></tr></thead>
          <tbody>{''.join(rows)}</tbody>
        </table>
      </div>
      <p class="scroll-hint">Таблица прокручивается вбок {icon('arrow-right', 'icon icon-xs')}</p>
    </div>
    <div class="free-caveats">
      <div><span class="eyebrow">01</span><h3>Free — не «навсегда»</h3><p>Бесплатный тариф может ограничивать функции, скорость, экспорт или коммерческое использование. Проверьте условия перед работой с клиентом.</p></div>
      <div><span class="eyebrow">02</span><h3>Данные — это цена</h3><p>Некоторые бесплатные тарифы используют переписку для улучшения моделей. Не отправляйте туда персональные данные и коммерческие тайны.</p></div>
      <div><span class="eyebrow">03</span><h3>Считайте не подписку, а часы</h3><p>Инструмент полезен, если экономит больше времени, чем стоит. Для этого у нас есть <a href="{ctx.u('calculator.html')}">калькулятор экономии</a>.</p></div>
    </div>
    <div class="free-cta">
      <div><span class="eyebrow">Не знаете, что выбрать?</span><h2>Пять вопросов — три инструмента.</h2><p>Квиз учитывает задачу, бюджет и доступ из России. Без регистрации.</p></div>
      <a class="btn btn-accent" href="{ctx.u('quiz.html')}">Подобрать стек {icon('arrow-right', 'icon icon-xs')}</a>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        "Бесплатные AI-инструменты",
        f"{len(free)} AI-инструментов с бесплатным тарифом: ассистенты, дизайн, видео, автоматизация и поддержка. С ограничениями и доступом из РФ.",
        content,
        body_class="page-free",
        schemas=[
            breadcrumb_schema(ctx, [("Главная", "index.html"), ("Бесплатные инструменты", "free.html")]),
            webpage_schema(
                ctx,
                "Бесплатные AI-инструменты",
                f"{len(free)} AI-инструментов с бесплатным тарифом: ассистенты, дизайн, видео, автоматизация и поддержка. С ограничениями и доступом из РФ.",
                "CollectionPage",
            ),
            item_list_schema(
                ctx,
                "AI-инструменты с бесплатным тарифом",
                [(t["name"], f"tools/{t['slug']}.html") for t in free],
            ),
        ],
    )


def implementation_page(ctx: Ctx) -> str:
    endpoint = ctx.site.get("monetization", {}).get("leadEndpoint", "")
    email = ctx.site["contactEmail"]
    packages = [
        {"name": "Аудит и стек", "price": "от 15 000 ₽", "term": "2–3 дня", "desc": "Разбираем процессы, выбираем инструменты и считаем экономику.", "items": ["Интервью на 60 минут", "Карта процессов и узких мест", "Стек из 3–5 инструментов", "Смета и план запуска"]},
        {"name": "Запуск процесса", "price": "от 45 000 ₽", "term": "2–4 недели", "desc": "Настраиваем один процесс целиком: от данных до регламента.", "items": ["Настройка инструментов", "Интеграции и доступы", "Промпты и шаблоны", "Обучение команды", "Регламент и поддержка 2 недели"], "featured": True},
        {"name": "Сопровождение", "price": "от 20 000 ₽/мес", "term": "от 1 месяца", "desc": "Дорабатываем сценарии и следим, чтобы процесс не развалился.", "items": ["Ежемесячный разбор метрик", "Обновление промптов", "Новые сценарии", "Ответы на вопросы команды"]},
    ]
    packages_html = []
    for package in packages:
        items = "".join(f"<li>{icon('check', 'icon icon-xs')} {esc(item)}</li>" for item in package["items"])
        packages_html.append(
            f"""
      <article class="impl-package{' is-featured' if package.get('featured') else ''}">
        {f'<span class="impl-package-badge">Чаще всего</span>' if package.get('featured') else ''}
        <span class="eyebrow">{esc(package['term'])}</span>
        <h3>{esc(package['name'])}</h3>
        <p class="impl-price">{esc(package['price'])}</p>
        <p>{esc(package['desc'])}</p>
        <ul>{items}</ul>
        <a class="btn btn-outline btn-block" href="#lead">Обсудить {icon('arrow-right', 'icon icon-xs')}</a>
      </article>"""
        )
    faq = [
        ("Вы делаете внедрение сами или через подрядчиков?", "Простые сценарии — сами: выбор инструментов, промпты, настройка и обучение. Сложные интеграции с CRM и внутренними системами делаем с проверенными подрядчиками. Границы работ и смету согласуем до старта."),
        ("Можно ли начать без бюджета на инструменты?", "Да. Первый шаг — бесплатный тариф и один процесс. Если эффекта нет, мы скажем об этом, а не будем продавать подписку."),
        ("Сколько времени занимает запуск?", "Аудит — 2–3 дня. Запуск одного процесса — обычно 2–4 недели, если нет сложных интеграций и согласований."),
        ("Работаете только с российскими компаниями?", "Нет. Но доступ из РФ и оплата влияют на выбор инструментов: для российских команд мы по умолчанию рассматриваем сервисы без VPN и с картой РФ."),
    ]
    faq_html = "".join(
        f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in faq
    )
    content = f"""
<div class="page-head impl-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Внедрение AI</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Внедрение · заявка</span>
        <h1>AI в процессе,<br><em>а не в презентации.</em></h1>
        <p class="page-deck">Поможем выбрать инструменты, собрать один рабочий сценарий и обучить команду. Без «цифровой трансформации» на год и счетов за воздух.</p>
        <div class="hero-actions"><a class="btn btn-accent" href="#lead">Оставить заявку {icon('arrow-right', 'icon icon-xs')}</a><a class="btn btn-ghost" href="{ctx.u('calculator.html')}">Сначала посчитать эффект</a></div>
      </div>
      <div class="page-head-note"><span class="note-number">1</span><p>процесс на старте. Лучше один работающий сценарий, чем пять заброшенных подписок.</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="impl-grid">
      <div><span class="eyebrow">Что можно передать</span><h2 class="impl-h2">Рутину, которая съедает вечера.</h2></div>
      <div class="impl-tasks">
        <div>{icon('pen', 'icon')}<h3>Контент</h3><p>Черновики, посты, рассылки, переводы и адаптация под площадки.</p></div>
        <div>{icon('headset', 'icon')}<h3>Поддержка</h3><p>Первый ответ, квалификация заявок, база знаний и передача человеку.</p></div>
        <div>{icon('megaphone', 'icon')}<h3>Продажи</h3><p>Письма, follow-up, подготовка к встречам и заметки по клиентам.</p></div>
        <div>{icon('workflow', 'icon')}<h3>Процессы</h3><p>Сбор данных, отчёты, согласования и повторяющиеся действия в CRM.</p></div>
      </div>
    </div>
    <div class="impl-process">
      <div class="section-head compact"><div><span class="eyebrow">Как проходит</span><h2>Четыре шага без сюрпризов</h2></div></div>
      <div class="impl-steps">
        <div><span>01</span><h3>Бриф</h3><p>30–60 минут: что происходит сейчас, где теряется время и сколько это стоит.</p></div>
        <div><span>02</span><h3>Стек и смета</h3><p>Показываем 2–3 варианта, честно сравниваем цену и сложность. Вы выбираете.</p></div>
        <div><span>03</span><h3>Запуск</h3><p>Настраиваем инструменты, пишем промпты, проверяем на реальных задачах.</p></div>
        <div><span>04</span><h3>Передача</h3><p>Обучаем команду, оставляем регламент и остаёмся на связи на время обкатки.</p></div>
      </div>
    </div>
    <div class="impl-packages">{''.join(packages_html)}</div>
    <div class="impl-lead" id="lead">
      <div class="impl-lead-copy">
        <span class="eyebrow">Заявка</span>
        <h2>Расскажите, что хотите упростить.</h2>
        <p>Ответим в течение двух рабочих дней. Если задача не наша, скажем прямо и подскажем, куда смотреть.</p>
        <ul class="check-list">
          <li>{icon('check-circle', 'icon icon-xs')} Без обязательного созвона и «воронки продаж».</li>
          <li>{icon('check-circle', 'icon icon-xs')} Сначала — оценка задачи, потом смета.</li>
          <li>{icon('check-circle', 'icon icon-xs')} Данные заявки используем только для ответа.</li>
        </ul>
        <p class="impl-contact">Или напишите на <a href="mailto:{esc(email)}?subject={quote('Внедрение AI')}">{esc(email)}</a>.</p>
      </div>
      <form class="lead-form" method="post" data-lead-form data-endpoint="{esc(endpoint)}" data-email="{esc(email)}" novalidate>
        <div class="lead-form-grid">
          <label>Имя<input type="text" name="name" placeholder="Как к вам обращаться" required></label>
          <label>Email или Telegram<input type="text" name="contact" placeholder="you@company.com" required></label>
          <label class="span-2">Задача<select name="task"><option>Контент и редактура</option><option>Поддержка клиентов</option><option>Продажи и переписка</option><option>Автоматизация процессов</option><option>Пока не понимаю — нужен аудит</option></select></label>
          <label>Бюджет<select name="budget"><option>До 15 000 ₽</option><option>15 000–45 000 ₽</option><option>45 000–100 000 ₽</option><option>Больше 100 000 ₽</option><option>Пока не определён</option></select></label>
          <label>Срок<select name="timeline"><option>В течение месяца</option><option>1–3 месяца</option><option>Просто изучаю</option></select></label>
          <label class="span-2">Контекст<textarea name="message" rows="4" placeholder="Что происходит сейчас и что хотелось бы изменить"></textarea></label>
        </div>
        <label class="consent"><input type="checkbox" name="consent" required><span>Согласен на обработку данных для ответа на заявку. <a href="{ctx.u('privacy.html')}">Политика</a>.</span></label>
        <div class="hp-field" aria-hidden="true"><label for="lead-site">Сайт</label><input id="lead-site" type="text" name="website" tabindex="-1" autocomplete="off"></div>
        <button class="btn btn-accent btn-block" type="submit">Отправить заявку {icon('send', 'icon icon-xs')}</button>
        <p class="form-note">Если сервис недоступен, откроется почтовый клиент с готовым письмом.</p>
      </form>
    </div>
    <div class="impl-faq">
      <div class="section-head compact"><div><span class="eyebrow">Вопросы</span><h2>Коротко о главном</h2></div></div>
      {faq_html}
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        "Внедрение AI для малого бизнеса",
        "Внедрение AI без магии: аудит процессов, подбор инструментов, запуск одного сценария и обучение команды. Оставьте заявку.",
        content,
        body_class="page-implementation",
        schemas=[
            breadcrumb_schema(ctx, [("Главная", "index.html"), ("Внедрение AI", "implementation.html")]),
            {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq
                ],
            },
        ],
    )


def mediakit_page(ctx: Ctx) -> str:
    formats = ctx.site.get("partnerFormats", [])
    formats_html = []
    for index, item in enumerate(formats, start=1):
        details = "".join(f"<li>{esc(detail)}</li>" for detail in item.get("details", []))
        formats_html.append(
            f"""
      <article class="mediakit-format">
        <div class="mediakit-format-top"><span class="eyebrow">Формат {index:02d}</span><span class="mediakit-price">{esc(item['price'])}</span></div>
        <h3>{esc(item['name'])}</h3>
        <p>{esc(item['description'])}</p>
        <ul>{details}</ul>
      </article>"""
        )
    email = ctx.site["contactEmail"]
    content = f"""
<div class="page-head mediakit-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><a href="{ctx.u('partners.html')}">Партнёрам</a><span>/</span><span>Медиакит</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Медиакит · 2026</span>
        <h1>Маленькая аудитория.<br><em>По делу.</em></h1>
        <p class="page-deck">Stacklight читают фрилансеры, небольшие студии и основатели, которые выбирают рабочие инструменты, а не коллекционируют AI-новинки.</p>
        <div class="hero-actions"><a class="btn btn-accent" href="mailto:{esc(email)}?subject={quote('Запрос медиакита Stacklight')}">Запросить медиакит {icon('mail', 'icon icon-xs')}</a><button class="btn btn-ghost" type="button" data-print>Сохранить в PDF</button></div>
      </div>
      <div class="page-head-note"><span class="note-number">3</span><p>рабочих формата без поп-апов, обмана и «нативных обзоров» за деньги.</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="mediakit-stats">
      <div><strong>{len(ctx.tools)}</strong><span>инструментов в каталоге</span></div>
      <div><strong>{len(ctx.categories)}</strong><span>категорий по задачам</span></div>
      <div><strong>{len(ctx.guides)}</strong><span>практических гайдов</span></div>
      <div><strong>0</strong><span>мест в рейтинге за деньги</span></div>
    </div>
    <div class="mediakit-audience">
      <div><span class="eyebrow">Кого мы собираем</span><h2>Тех, кто внедряет, а не читает новости.</h2></div>
      <div class="mediakit-audience-grid">
        <div><h3>Фрилансеры и эксперты</h3><p>Сами ведут контент, продажи и клиентские проекты. Ищут инструмент, который окупится, а не ещё одну подписку.</p></div>
        <div><h3>Небольшие студии</h3><p>Команды 2–10 человек, которым нужны понятные процессы, доступы и цены без корпоративных согласований.</p></div>
        <div><h3>Основатели малого бизнеса</h3><p>Считают деньги и время. Хотят увидеть сценарий, цену и ограничения до покупки.</p></div>
      </div>
      <p class="mediakit-honesty">{icon('alert', 'icon icon-xs')} Мы не публикуем выдуманные охваты и не обещаем «миллионную аудиторию». Актуальную статистику, примеры размещений и отчёт по прошлым кампаниям пришлём по запросу.</p>
    </div>
    <div class="mediakit-formats">{''.join(formats_html)}</div>
    <div class="mediakit-rules">
      <div><span class="eyebrow">Правила</span><h2>Что можно и что нельзя.</h2></div>
      <div class="mediakit-rules-grid">
        <div class="is-ok"><h3>{icon('check', 'icon icon-xs')} Можно</h3><ul><li>Партнёрский блок с пометкой «Партнёр».</li><li>Спонсорский блок в письме с пометкой «Спонсор».</li><li>Промокод и UTM-метки для отслеживания.</li><li>Согласование формулировок до публикации.</li></ul></div>
        <div class="is-bad"><h3>{icon('x', 'icon icon-xs')} Нельзя</h3><ul><li>Менять оценку или место в рейтинге за деньги.</li><li>Маскировать рекламу под редакционный обзор.</li><li>Обещания «гарантированного результата».</li><li>Продукты с сомнительными финансовыми схемами.</li></ul></div>
      </div>
    </div>
    <div class="mediakit-process">
      <div class="section-head compact"><div><span class="eyebrow">Процесс</span><h2>От письма до отчёта</h2></div></div>
      <div class="impl-steps">
        <div><span>01</span><h3>Заявка</h3><p>Расскажите о продукте, задаче и сроках. Ответим в течение двух рабочих дней.</p></div>
        <div><span>02</span><h3>Согласование</h3><p>Выбираем формат, фиксируем текст, ссылку и дату. Подписываем простой договор.</p></div>
        <div><span>03</span><h3>Публикация</h3><p>Размещаем блок с обязательной пометкой и UTM-метками. Присылаем скриншот.</p></div>
        <div><span>04</span><h3>Отчёт</h3><p>Через 7 и 30 дней присылаем переходы и клики. Без «оценки охвата на глаз».</p></div>
      </div>
    </div>
    <div class="mediakit-cta">
      <div><span class="eyebrow">Контакт</span><h2>Обсудим размещение?</h2><p>Напишите на {esc(email)} — пришлём актуальный медиакит и свободные даты.</p></div>
      <div class="mediakit-cta-actions"><a class="btn btn-accent" href="mailto:{esc(email)}?subject={quote('Размещение в Stacklight')}">Написать нам {icon('mail', 'icon icon-xs')}</a><a class="btn btn-ghost" href="{ctx.u('partners.html')}">Все форматы</a></div>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        "Медиакит Stacklight",
        "Медиакит Stacklight: аудитория малого бизнеса, партнёрские форматы, цены и правила размещения. Без выдуманных охватов.",
        content,
        body_class="page-mediakit",
        schemas=[
            breadcrumb_schema(ctx, [("Главная", "index.html"), ("Партнёрам", "partners.html"), ("Медиакит", "mediakit.html")]),
            {
                "@context": "https://schema.org",
                "@type": "MediaGallery",
                "name": "Медиакит Stacklight",
                "about": "Партнёрские форматы и аудитория Stacklight",
            },
        ],
    )


def changelog_page(ctx: Ctx) -> str:
    entries = []
    for release in ctx.changelog:
        items = "".join(f"<li>{esc(item)}</li>" for item in release.get("items", []))
        entries.append(
            f"""
      <article class="changelog-entry">
        <div class="changelog-meta">
          <span class="changelog-version">v{esc(release['version'])}</span>
          <time datetime="{esc(release['date'])}">{date_ru(release['date'])}</time>
        </div>
        <div class="changelog-body">
          <h2>{esc(release['title'])}</h2>
          <p>{esc(release['summary'])}</p>
          <ul>{items}</ul>
        </div>
      </article>"""
        )
    latest = ctx.changelog[0]["version"] if ctx.changelog else "1.0.0"
    content = f"""
<div class="page-head changelog-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Что нового</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">История изменений</span>
        <h1>Что нового<br><em>в Stacklight.</em></h1>
        <p class="page-deck">Публикуем, что изменили и зачем. Без «мы стали лучше» — с конкретными страницами, инструментами и исправлениями.</p>
      </div>
      <div class="page-head-note"><span class="note-number">{len(ctx.changelog)}</span><p>релизов. Текущая версия — {esc(latest)}. Все изменения — на этой странице.</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container changelog-layout">
    <div class="changelog-list">{''.join(entries)}</div>
    <aside class="changelog-aside">
      <div class="changelog-card"><span class="eyebrow">Принцип</span><h3>Мелкие шаги, публичный список</h3><p>Каждое заметное изменение попадает сюда. Если что-то сломалось — исправляем и пишем об этом.</p></div>
      <div class="changelog-card"><span class="eyebrow">Версии</span><h3>Семантическое версионирование</h3><p>1.0 — первый публичный релиз. 1.1 и выше — новые возможности и расширение каталога.</p></div>
      <div class="changelog-card"><span class="eyebrow">RSS</span><h3>Следить за обновлениями</h3><p>Новые релизы и гайды выходят в RSS и Telegram. Подписка не требует регистрации.</p><a class="text-link" href="{ctx.u('rss.xml')}">Подписаться на RSS {icon('arrow-up-right', 'icon icon-xs')}</a></div>
    </aside>
  </div>
</section>
"""
    return layout(
        ctx,
        "Что нового в Stacklight",
        "История изменений Stacklight: новые инструменты, функции каталога, сервисы и исправления. Прозрачный changelog проекта.",
        content,
        body_class="page-changelog",
        schemas=[breadcrumb_schema(ctx, [("Главная", "index.html"), ("Что нового", "changelog.html")])],
    )


def _access_class(tool: dict) -> str:
    return {"without_vpn": "is-ok", "vpn": "is-warn", "blocked": "is-bad"}.get(tool.get("russiaAccess", ""), "")


def _access_label(tool: dict) -> str:
    return ACCESS_LABELS.get(tool.get("russiaAccess", ""), "Уточняйте")


def _alt_tools(ctx: Ctx, tool: dict) -> list[dict]:
    return [ctx.tool(slug) for slug in tool.get("alternatives", []) if slug in ctx.tool_map][:3]


def _faq_schema(items: list[tuple[str, str]]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items
        ],
    }


def alternatives_index(ctx: Ctx) -> str:
    groups = []
    for cat in ctx.categories:
        tools = sorted([t for t in ctx.tools if t["category"] == cat["slug"]], key=lambda t: t["name"].lower())
        links = "".join(
            f'<a class="alt-index-link" href="{ctx.u("alternatives/" + t["slug"] + ".html")}"><span>{esc(t["name"])}</span><span class="alt-index-arrow">{icon("arrow-right", "icon icon-xs")}</span></a>'
            for t in tools
        )
        groups.append(
            f"""
      <section class="alt-index-group">
        <div class="alt-index-head"><span class="eyebrow">{esc(cat["name"])}</span><span>{len(tools)} {plural(len(tools), ("инструмент", "инструмента", "инструментов"))}</span></div>
        <div class="alt-index-links">{links}</div>
      </section>"""
        )
    total = len(ctx.tools)
    content = f"""
<div class="page-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Альтернативы</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Альтернативы · {total} инструментов</span>
        <h1>Есть замена.<br><em>Не хуже.</em></h1>
        <p class="page-deck">Если сервис не подходит по цене, доступу или задаче — не нужно терпеть. Для каждого инструмента каталога мы собрали три альтернативы с честным сравнением.</p>
      </div>
      <div class="page-head-note"><span class="note-number">{total}</span><p>страниц с альтернативами. В каждой — цена, доступ из РФ, free-тариф и объяснение, кому подойдёт замена.</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="alt-index-grid">{''.join(groups)}</div>
    <div class="utility-cta">
      <div><span class="eyebrow">Не знаете, что искать</span><h2>Пять вопросов — три инструмента.</h2><p>Квиз подберёт стек под задачу, бюджет и доступ из России. Без регистрации.</p></div>
      <a class="btn btn-accent" href="{ctx.u('quiz.html')}">Подобрать стек {icon('arrow-right', 'icon icon-xs')}</a>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        "Альтернативы AI-инструментов",
        f"Альтернативы {total} AI-инструментов: чем заменить сервис по цене, доступу из России или задаче. Сравнение тарифов и ограничений.",
        content,
        body_class="page-alternatives",
        schemas=[
            breadcrumb_schema(ctx, [("Главная", "index.html"), ("Альтернативы", "alternatives/index.html")]),
            webpage_schema(
                ctx,
                "Альтернативы AI-инструментов",
                f"Альтернативы {total} AI-инструментов: чем заменить сервис по цене, доступу из России или задаче. Сравнение тарифов и ограничений.",
                "CollectionPage",
            ),
            item_list_schema(
                ctx,
                "Альтернативы AI-инструментов",
                [(t["name"], f"alternatives/{t['slug']}.html") for t in ctx.tools],
            ),
        ],
    )


def alternative_detail(ctx: Ctx, tool: dict) -> str:
    cat = ctx.category(tool["category"])
    alts = _alt_tools(ctx, tool)
    if not alts:
        return not_found(ctx)
    alt_cards = []
    for index, alt in enumerate(alts, start=1):
        alt_cards.append(
            f"""
      <article class="alt-card">
        <div class="alt-card-head">{tool_mark(ctx, alt)}<span class="alt-card-rank">0{index}</span></div>
        <span class="eyebrow">{esc(ctx.category_name(alt['category']))}</span>
        <h3><a href="{ctx.u('tools/' + alt['slug'] + '.html')}">{esc(alt['name'])}</a></h3>
        <p>{esc(alt['tagline'])}</p>
        <dl class="alt-card-facts">
          <div><dt>Цена</dt><dd>{esc(alt['pricing'])}</dd></div>
          <div><dt>Доступ</dt><dd><span class="access-pill {_access_class(alt)}">{esc(_access_label(alt))}</span></dd></div>
          <div><dt>Лучше всего</dt><dd>{esc(alt['bestFor'])}</dd></div>
        </dl>
        <div class="alt-card-actions">
          <a class="btn btn-outline btn-sm" href="{ctx.u('tools/' + alt['slug'] + '.html')}">Обзор {icon('arrow-right', 'icon icon-xs')}</a>
          <a class="text-link" href="{ctx.u('compare.html?tools=' + tool['slug'] + ',' + alt['slug'])}">Сравнить с {esc(tool['name'])}</a>
        </div>
      </article>"""
        )
    header_cells = "".join(
        f'<th scope="col"><a href="{ctx.u("tools/" + t["slug"] + ".html")}">{esc(t["name"])}</a></th>' for t in [tool] + alts
    )
    rows = []
    rows.append(("Оценка Stacklight", [f"<strong>{t['rating']}</strong> / 5" for t in [tool] + alts]))
    rows.append(("Цена", [esc(t["pricing"]) for t in [tool] + alts]))
    rows.append(("Бесплатный тариф", ["Да" if t.get("freePlan") else "Нет" for t in [tool] + alts]))
    rows.append(
        (
            "Доступ из РФ",
            [f'<span class="access-pill {_access_class(t)}">{esc(_access_label(t))}</span>' for t in [tool] + alts],
        )
    )
    rows.append(("Русский интерфейс", ["Да" if t.get("russianUI") else "—" for t in [tool] + alts]))
    rows.append(("Оплата картой РФ", ["Да" if t.get("ruCard") else "—" for t in [tool] + alts]))
    rows.append(("Лучше всего", [esc(t["bestFor"]) for t in [tool] + alts]))
    table_rows = "".join(
        f'<tr><th scope="row">{label}</th>' + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>"
        for label, cells in rows
    )
    cons = "".join(f"<li>{inline_md(c)}</li>" for c in tool.get("cons", [])[:3])
    free_alts = [a["name"] for a in alts if a.get("freePlan")]
    ru_alts = [a["name"] for a in alts if a.get("russiaAccess") == "without_vpn"]
    faq = [
        (
            f"Чем заменить {tool['name']} бесплатно?",
            (
                f"Начать можно с {', '.join(free_alts)}: у этих сервисов есть бесплатный тариф. "
                if free_alts
                else f"Среди альтернатив нет полностью бесплатных, но у {tool['name']} "
                + ("есть free-тариф — его стоит проверить перед покупкой." if tool.get("freePlan") else "тоже нет бесплатного тарифа.")
            )
            + " Бесплатный тариф обычно ограничивает лимиты, экспорт или коммерческое использование.",
        ),
        (
            f"Какая альтернатива {tool['name']} работает в России без VPN?",
            (
                f"Без VPN работают: {', '.join(ru_alts)}. Перед оплатой проверьте условия и доступность на официальном сайте."
                if ru_alts
                else f"Среди трёх альтернатив нет сервисов с подтверждённым доступом без VPN. Посмотрите российские GigaChat и YandexGPT или используйте VPN осознанно."
            ),
        ),
        (
            f"Что лучше: {tool['name']} или {alts[0]['name']}?",
            f"Если коротко: {tool['name']} сильнее там, где {tool['bestFor'].lower()}. "
            f"{alts[0]['name']} стоит выбрать, если важно: {alts[0]['bestFor'].lower()}. "
            f"Сравните цену и доступ из РФ в таблице выше, а полное сравнение откройте на отдельной странице.",
        ),
    ]
    faq_html = "".join(
        f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in faq
    )
    content = f"""
<div class="page-head alt-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><a href="{ctx.u('tools/index.html')}">Инструменты</a><span>/</span><a href="{ctx.u('tools/' + tool['slug'] + '.html')}">{esc(tool['name'])}</a><span>/</span><span>Альтернативы</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Альтернативы · {esc(cat['name'])}</span>
        <h1>{esc(tool['name'])}:<br><em>чем заменить.</em></h1>
        <p class="page-deck">Три инструмента для похожих задач — с ценой, доступом из РФ и объяснением, когда замена действительно лучше. Без рейтинга «просто потому что».</p>
      </div>
      <div class="page-head-note"><span class="note-number">{len(alts)}</span><p>альтернативы. Если ни одна не подходит, вернитесь в каталог или пройдите подбор по задаче.</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="alt-summary">
      <div class="alt-original">
        <div class="alt-original-head">{tool_mark(ctx, tool)}<div><span class="eyebrow">Оригинал</span><h2>{esc(tool['name'])}</h2></div><span class="alt-original-score">{tool['rating']}</span></div>
        <p>{esc(tool['tagline'])}</p>
        <div class="alt-original-meta"><span>{esc(tool['pricing'])}</span><span class="access-pill {_access_class(tool)}">{esc(_access_label(tool))}</span></div>
        <a class="text-link" href="{ctx.u('tools/' + tool['slug'] + '.html')}">Полный обзор {icon('arrow-right', 'icon icon-xs')}</a>
      </div>
      <div class="alt-reasons">
        <span class="eyebrow">Почему ищут замену</span>
        <ul class="alt-reasons-list">{cons}</ul>
        <p class="alt-reasons-note">{icon('alert', 'icon icon-xs')} Это не приговор инструменту. Иногда замена нужна из-за цены или доступа, а не из-за качества.</p>
      </div>
    </div>
    <div class="section-head compact"><div><span class="eyebrow">Замены</span><h2>Три альтернативы {esc(tool['name'])}</h2></div><a class="link-arrow" href="{ctx.u('tools/index.html')}">Весь каталог {icon('arrow-right', 'icon icon-xs')}</a></div>
    <div class="alt-cards">{''.join(alt_cards)}</div>
    <div class="alt-table-wrap">
      <div class="section-head compact"><div><span class="eyebrow">Сравнение</span><h2>Цена и доступ в одной таблице</h2></div></div>
      <div class="alt-table-scroll">
        <table class="alt-table">
          <caption class="sr-only">Сравнение {esc(tool['name'])} с альтернативами по цене и доступу</caption>
          <thead><tr><th scope="col">Критерий</th>{header_cells}</tr></thead>
          <tbody>{table_rows}</tbody>
        </table>
      </div>
      <p class="scroll-hint">Таблица прокручивается вбок {icon('arrow-right', 'icon icon-xs')}</p>
      <p class="table-note">{esc(ctx.site.get('pricing', {}).get('note', ''))}</p>
    </div>
    <div class="alt-choose">
      <div class="alt-choose-col">
        <span class="eyebrow">Остаться</span>
        <h2>Когда {esc(tool['name'])} всё ещё лучший выбор</h2>
        <p>Если вы уже платите и процесс работает, замена ради замены съест больше времени, чем сэкономит. Оставайтесь, если цена не критична, доступ есть, а команда привыкла к интерфейсу.</p>
      </div>
      <div class="alt-choose-col is-accent">
        <span class="eyebrow">Перейти</span>
        <h2>Когда альтернатива объективно лучше</h2>
        <p>Если нужен доступ без VPN, русский интерфейс, бесплатный тариф или более узкая задача — начните с одной замены. Не переносите весь рабочий процесс в новый сервис в первый же день.</p>
      </div>
    </div>
    <div class="alt-faq">
      <div class="section-head compact"><div><span class="eyebrow">Вопросы</span><h2>Коротко о замене</h2></div></div>
      {faq_html}
    </div>
    <div class="utility-cta">
      <div><span class="eyebrow">Не нашли подходящую</span><h2>Подберём по вашей задаче.</h2><p>Пять вопросов о задаче, бюджете и доступе — три инструмента на выходе.</p></div>
      <a class="btn btn-accent" href="{ctx.u('quiz.html')}">Подобрать стек {icon('arrow-right', 'icon icon-xs')}</a>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        f"Альтернативы {tool['name']}: чем заменить сервис",
        f"Чем заменить {tool['name']}: три альтернативы с ценой, доступом из России и бесплатным тарифом. Сравнение и объяснение, кому подойдёт замена.",
        content,
        body_class="page-alternative",
        schemas=[
            breadcrumb_schema(
                ctx,
                [
                    ("Главная", "index.html"),
                    ("Инструменты", "tools/index.html"),
                    (tool["name"], f"tools/{tool['slug']}.html"),
                    ("Альтернативы", f"alternatives/{tool['slug']}.html"),
                ],
            ),
            webpage_schema(
                ctx,
                f"Альтернативы {tool['name']}: чем заменить сервис",
                f"Чем заменить {tool['name']}: три альтернативы с ценой, доступом из России и бесплатным тарифом.",
                "CollectionPage",
            ),
            _faq_schema(faq),
            item_list_schema(
                ctx,
                f"Альтернативы {tool['name']}",
                [(a["name"], f"tools/{a['slug']}.html") for a in alts],
            ),
        ],
    )


def comparisons_index(ctx: Ctx) -> str:
    groups = {}
    for pair in ctx.comparisons:
        left = ctx.tool(pair["left"])
        groups.setdefault(left["category"], []).append(pair)
    group_html = []
    for cat in ctx.categories:
        pairs = groups.get(cat["slug"], [])
        if not pairs:
            continue
        cards = []
        for pair in pairs:
            left, right = ctx.tool(pair["left"]), ctx.tool(pair["right"])
            cards.append(
                f"""
        <a class="vs-index-card" href="{ctx.u('comparisons/' + pair['left'] + '-vs-' + pair['right'] + '.html')}">
          <div class="vs-index-marks">{tool_mark(ctx, left, 'xs')}<span>vs</span>{tool_mark(ctx, right, 'xs')}</div>
          <h3>{esc(left['name'])} <em>или</em> {esc(right['name'])}</h3>
          <p>{esc(pair['angle'])}</p>
          <span class="vs-index-more">Сравнить {icon('arrow-right', 'icon icon-xs')}</span>
        </a>"""
            )
        group_html.append(
            f"""
      <section class="vs-index-group">
        <div class="section-head compact"><div><span class="eyebrow">{esc(cat['name'])}</span><h2>{esc(cat['job'])}</h2></div></div>
        <div class="vs-index-grid">{''.join(cards)}</div>
      </section>"""
        )
    content = f"""
<div class="page-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Сравнения</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Сравнения · {len(ctx.comparisons)} пар</span>
        <h1>Выбрать одного.<br><em>Без таблицы в Notion.</em></h1>
        <p class="page-deck">Готовые сравнения инструментов из одной категории: цена, доступ из РФ, ограничения и короткий ответ, кому какой подойдёт.</p>
      </div>
      <div class="page-head-note"><span class="note-number">{len(ctx.comparisons)}</span><p>пар с редакционным выводом. Можно открыть интерактивное сравнение и добавить третий инструмент.</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="vs-index-list">{''.join(group_html)}</div>
    <div class="utility-cta">
      <div><span class="eyebrow">Нужно больше двух</span><h2>Сравните до трёх инструментов.</h2><p>Интерактивная таблица: цена, free-тариф, оценки и доступ из России. Ссылку можно сохранить.</p></div>
      <a class="btn btn-accent" href="{ctx.u('compare.html')}">Открыть сравнение {icon('arrow-right', 'icon icon-xs')}</a>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        "Сравнения AI-инструментов",
        "Готовые сравнения AI-инструментов: ChatGPT или Claude, Zapier или Make, Canva или Midjourney. Цена, доступ из России и короткий вывод.",
        content,
        body_class="page-comparisons",
        schemas=[
            breadcrumb_schema(ctx, [("Главная", "index.html"), ("Сравнения", "comparisons/index.html")]),
            webpage_schema(
                ctx,
                "Сравнения AI-инструментов",
                "Готовые сравнения AI-инструментов: ChatGPT или Claude, Zapier или Make, Canva или Midjourney. Цена, доступ из России и короткий вывод.",
                "CollectionPage",
            ),
            item_list_schema(
                ctx,
                "Сравнения AI-инструментов",
                [
                    (
                        f"{ctx.tool(p['left'])['name']} или {ctx.tool(p['right'])['name']}",
                        f"comparisons/{p['left']}-vs-{p['right']}.html",
                    )
                    for p in ctx.comparisons
                ],
            ),
        ],
    )


def comparison_detail(ctx: Ctx, pair: dict) -> str:
    left, right = ctx.tool(pair["left"]), ctx.tool(pair["right"])
    slug = f"{pair['left']}-vs-{pair['right']}"
    rows = []
    rows.append(("Оценка Stacklight", f"<strong>{left['rating']}</strong> / 5", f"<strong>{right['rating']}</strong> / 5"))
    rows.append(("Цена", esc(left["pricing"]), esc(right["pricing"])))
    rows.append(("Ориентир", esc(price_line(ctx, left) or "—"), esc(price_line(ctx, right) or "—")))
    rows.append(("Бесплатный тариф", "Да" if left.get("freePlan") else "Нет", "Да" if right.get("freePlan") else "Нет"))
    rows.append(
        (
            "Доступ из РФ",
            f'<span class="access-pill {_access_class(left)}">{esc(_access_label(left))}</span>',
            f'<span class="access-pill {_access_class(right)}">{esc(_access_label(right))}</span>',
        )
    )
    rows.append(("Русский интерфейс", "Да" if left.get("russianUI") else "—", "Да" if right.get("russianUI") else "—"))
    rows.append(("Оплата картой РФ", "Да" if left.get("ruCard") else "—", "Да" if right.get("ruCard") else "—"))
    rows.append(("Категория", esc(ctx.category_name(left["category"])), esc(ctx.category_name(right["category"]))))
    rows.append(("Лучше всего", esc(left["bestFor"]), esc(right["bestFor"])))
    table_rows = "".join(
        f'<tr><th scope="row">{label}</th><td>{a}</td><td>{b}</td></tr>' for label, a, b in rows
    )
    pros_cons = ""
    for tool, side in ((left, "left"), (right, "right")):
        pros = "".join(f"<li>{inline_md(p)}</li>" for p in tool.get("pros", [])[:3])
        cons = "".join(f"<li>{inline_md(c)}</li>" for c in tool.get("cons", [])[:2])
        pros_cons += f"""
      <div class="vs-deep-col">
        <div class="vs-deep-head">{tool_mark(ctx, tool, 'xs')}<h2>{esc(tool['name'])}</h2><span>{tool['rating']}</span></div>
        <h3>Что хорошо</h3><ul>{pros}</ul>
        <h3>Где осторожно</h3><ul>{cons}</ul>
        <a class="text-link" href="{ctx.u('tools/' + tool['slug'] + '.html')}">Полный обзор {icon('arrow-right', 'icon icon-xs')}</a>
      </div>"""
    free_both = left.get("freePlan") and right.get("freePlan")
    cheaper = left if (float(left.get("priceUsd") or 0) < float(right.get("priceUsd") or 0)) else right
    access_rank = {"without_vpn": 0, "vpn": 1, "blocked": 2}
    better_access = left if access_rank.get(left.get("russiaAccess"), 3) <= access_rank.get(right.get("russiaAccess"), 3) else right
    faq = [
        (
            f"Что лучше — {left['name']} или {right['name']}?",
            f"Зависит от задачи. {left['name']} сильнее, если {left['bestFor'].lower()}. "
            f"{right['name']} стоит выбрать, если {right['bestFor'].lower()}. "
            f"Ниже — цена, доступ из России и ограничения, чтобы решение не было вкусовым.",
        ),
        (
            f"Что дешевле: {left['name']} или {right['name']}?",
            f"По ориентировочной стоимости {cheaper['name']} выглядит дешевле ({cheaper['pricing']}), "
            + ("но у обоих есть бесплатный тариф — начните с него." if free_both else "но сравнивайте не подписку, а стоимость решённой задачи."),
        ),
        (
            f"Есть ли бесплатные тарифы у {left['name']} и {right['name']}?",
            (
                "Да, у обоих есть free-тариф. Проверьте лимиты: бесплатные версии часто ограничивают экспорт, скорость или коммерческое использование."
                if free_both
                else f"Не у обоих: {'у ' + left['name'] + ' есть бесплатный тариф' if left.get('freePlan') else 'у ' + left['name'] + ' нет бесплатного тарифа'}, "
                f"{'у ' + right['name'] + ' есть бесплатный тариф' if right.get('freePlan') else 'у ' + right['name'] + ' нет бесплатного тарифа'}."
            ),
        ),
        (
            f"Что выбрать для работы из России?",
            f"По нашей оценке, удобнее с доступом: {better_access['name']} — {_access_label(better_access)}. "
            f"У {left['name']} — {_access_label(left)}, у {right['name']} — {_access_label(right)}. "
            "Доступ и оплата меняются; проверяйте условия перед покупкой.",
        ),
    ]
    faq_html = "".join(
        f'<details class="faq-item"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in faq
    )
    content = f"""
<div class="page-head vs-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><a href="{ctx.u('comparisons/index.html')}">Сравнения</a><span>/</span><span>{esc(left['name'])} или {esc(right['name'])}</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Сравнение · {esc(ctx.category_name(left['category']))}</span>
        <h1>{esc(left['name'])}<br><em>или {esc(right['name'])}.</em></h1>
        <p class="page-deck">{esc(pair['angle'])}. Сравнили цену, доступ из России, сильные стороны и ограничения — без «оба хороши по-своему».</p>
      </div>
      <div class="page-head-note"><span class="note-number">2</span><p>инструмента, один вывод. Если нужен третий вариант — откройте интерактивное сравнение.</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="vs-answer">
      <div class="vs-answer-side">
        <span class="eyebrow">Выбирайте {esc(left['name'])}</span>
        <h2>{esc(left['bestFor'])}</h2>
        <p>{esc(left['tagline'])}</p>
        <a class="text-link" href="{ctx.u('tools/' + left['slug'] + '.html')}">Обзор {esc(left['name'])} {icon('arrow-right', 'icon icon-xs')}</a>
      </div>
      <div class="vs-answer-mid">vs</div>
      <div class="vs-answer-side">
        <span class="eyebrow">Выбирайте {esc(right['name'])}</span>
        <h2>{esc(right['bestFor'])}</h2>
        <p>{esc(right['tagline'])}</p>
        <a class="text-link" href="{ctx.u('tools/' + right['slug'] + '.html')}">Обзор {esc(right['name'])} {icon('arrow-right', 'icon icon-xs')}</a>
      </div>
    </div>
    <div class="vs-table-scroll">
      <table class="vs-table">
        <caption class="sr-only">Сравнение {esc(left['name'])} и {esc(right['name'])}</caption>
        <thead><tr><th scope="col">Критерий</th><th scope="col">{tool_mark(ctx, left, 'xs')}<span>{esc(left['name'])}</span></th><th scope="col">{tool_mark(ctx, right, 'xs')}<span>{esc(right['name'])}</span></th></tr></thead>
        <tbody>{table_rows}</tbody>
      </table>
    </div>
    <p class="scroll-hint">Таблица прокручивается вбок {icon('arrow-right', 'icon icon-xs')}</p>
    <p class="table-note">{esc(ctx.site.get('pricing', {}).get('note', ''))}</p>
    <div class="vs-deep">{pros_cons}</div>
    <div class="vs-access">
      <div><span class="eyebrow">Доступ из России</span><h2>Что работает без обходных путей</h2><p>{esc(left['accessNote'])}</p><p>{esc(right['accessNote'])}</p></div>
      <div class="vs-access-facts">
        <div><span class="access-pill {_access_class(left)}">{esc(_access_label(left))}</span><strong>{esc(left['name'])}</strong><span>{'Оплата картой РФ' if left.get('ruCard') else 'Карта РФ не заявлена'}</span></div>
        <div><span class="access-pill {_access_class(right)}">{esc(_access_label(right))}</span><strong>{esc(right['name'])}</strong><span>{'Оплата картой РФ' if right.get('ruCard') else 'Карта РФ не заявлена'}</span></div>
      </div>
    </div>
    <div class="vs-faq">
      <div class="section-head compact"><div><span class="eyebrow">Вопросы</span><h2>Коротко о выборе</h2></div></div>
      {faq_html}
    </div>
    {trust_panel(ctx, 'comparison', '2026-11-16')}
    <div class="vs-next">
      <a class="vs-next-card" href="{ctx.u('alternatives/' + left['slug'] + '.html')}"><span class="eyebrow">Альтернативы</span><h3>Чем заменить {esc(left['name'])}</h3><span>Три варианта и таблица {icon('arrow-right', 'icon icon-xs')}</span></a>
      <a class="vs-next-card" href="{ctx.u('alternatives/' + right['slug'] + '.html')}"><span class="eyebrow">Альтернативы</span><h3>Чем заменить {esc(right['name'])}</h3><span>Три варианта и таблица {icon('arrow-right', 'icon icon-xs')}</span></a>
      <a class="vs-next-card is-dark" href="{ctx.u('compare.html?tools=' + left['slug'] + ',' + right['slug'])}"><span class="eyebrow">Интерактив</span><h3>Сравнить в таблице</h3><span>Добавить третий инструмент {icon('arrow-right', 'icon icon-xs')}</span></a>
    </div>
    <div class="utility-cta">
      <div><span class="eyebrow">Сомневаетесь</span><h2>Подбор по задаче, а не по названию.</h2><p>Пять вопросов о задаче, бюджете и доступе из России.</p></div>
      <a class="btn btn-accent" href="{ctx.u('quiz.html')}">Пройти подбор {icon('arrow-right', 'icon icon-xs')}</a>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        f"{left['name']} или {right['name']}: сравнение",
        f"{left['name']} или {right['name']}: цена, бесплатный тариф, доступ из России и ограничения. Короткий вывод, кому какой инструмент подойдёт.",
        content,
        body_class="page-comparison",
        schemas=[
            breadcrumb_schema(
                ctx,
                [
                    ("Главная", "index.html"),
                    ("Сравнения", "comparisons/index.html"),
                    (f"{left['name']} или {right['name']}", f"comparisons/{slug}.html"),
                ],
            ),
            _faq_schema(faq),
            webpage_schema(
                ctx,
                f"{left['name']} или {right['name']}: сравнение",
                f"{left['name']} или {right['name']}: цена, бесплатный тариф, доступ из России и ограничения.",
                "WebPage",
            ),
            item_list_schema(
                ctx,
                f"{left['name']} и {right['name']}",
                [(left["name"], f"tools/{left['slug']}.html"), (right["name"], f"tools/{right['slug']}.html")],
            ),
        ],
    )


def stacks_index(ctx: Ctx) -> str:
    cards = []
    for index, stack in enumerate(ctx.stacks, start=1):
        marks = "".join(
            tool_mark(ctx, ctx.tool(item["slug"]), "xs") for item in stack["tools"][:5] if item["slug"] in ctx.tool_map
        )
        cards.append(
            f"""
      <a class="stack-card" href="{ctx.u('stacks/' + stack['slug'] + '.html')}">
        <div class="stack-card-top"><span class="stack-card-number">{index:02d}</span><span class="eyebrow">{esc(stack['eyebrow'])}</span></div>
        <h2>{esc(stack['title'])}</h2>
        <p>{esc(stack['deck'])}</p>
        <div class="stack-card-marks">{marks}<span class="stack-card-count">{len(stack['tools'])} инструментов</span></div>
        <div class="stack-card-foot"><span>{esc(stack['budget'])}</span><span>Окупаемость: {esc(stack['payback'])}</span></div>
        <span class="stack-card-more">Смотреть стек {icon('arrow-right', 'icon icon-xs')}</span>
      </a>"""
        )
    content = f"""
<div class="page-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Стеки</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Готовые стеки · {len(ctx.stacks)} сценариев</span>
        <h1>Не набор сервисов.<br><em>Рабочий стек.</em></h1>
        <p class="page-deck">Подборки инструментов под роль и задачу: что взять, зачем, сколько стоит и с чего начать. Без «просто попробуйте всё».</p>
      </div>
      <div class="page-head-note"><span class="note-number">{len(ctx.stacks)}</span><p>сценариев для фрилансеров, студий, магазинов, школ и локального бизнеса. Цены — ориентировочные.</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="stack-grid">{''.join(cards)}</div>
    <div class="utility-cta">
      <div><span class="eyebrow">Свой сценарий</span><h2>Соберите стек под свою задачу.</h2><p>Пять вопросов — три инструмента с ценой и доступом из России.</p></div>
      <a class="btn btn-accent" href="{ctx.u('quiz.html')}">Подобрать стек {icon('arrow-right', 'icon icon-xs')}</a>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        "Готовые AI-стеки по задачам",
        "Готовые AI-стеки для фрилансера, контент-студии, интернет-магазина, онлайн-школы, агентства и локального бизнеса. Инструменты, цены и план запуска.",
        content,
        body_class="page-stacks",
        schemas=[
            breadcrumb_schema(ctx, [("Главная", "index.html"), ("Стеки", "stacks/index.html")]),
            webpage_schema(
                ctx,
                "Готовые AI-стеки по задачам",
                "Готовые AI-стеки для фрилансера, контент-студии, интернет-магазина, онлайн-школы, агентства и локального бизнеса. Инструменты, цены и план запуска.",
                "CollectionPage",
            ),
            item_list_schema(
                ctx,
                "Готовые AI-стеки",
                [(s["title"], f"stacks/{s['slug']}.html") for s in ctx.stacks],
            ),
        ],
    )


def stack_detail(ctx: Ctx, stack: dict) -> str:
    tools = [(item, ctx.tool(item["slug"])) for item in stack["tools"] if item["slug"] in ctx.tool_map]
    tool_rows = []
    for item, tool in tools:
        tool_rows.append(
            f"""
      <div class="stack-tool">
        <div class="stack-tool-mark">{tool_mark(ctx, tool)}</div>
        <div class="stack-tool-body"><span class="eyebrow">{esc(item['role'])}</span><h3><a href="{ctx.u('tools/' + tool['slug'] + '.html')}">{esc(tool['name'])}</a></h3><p>{esc(item['why'])}</p></div>
        <div class="stack-tool-side"><strong>{esc(price_line(ctx, tool) or tool['pricing'])}</strong><span class="access-pill {_access_class(tool)}">{esc(_access_label(tool))}</span><a class="text-link" href="{ctx.u('tools/' + tool['slug'] + '.html')}">Обзор {icon('arrow-right', 'icon icon-xs')}</a></div>
      </div>"""
        )
    steps = []
    for index, step in enumerate(stack["steps"], start=1):
        steps.append(
            f"""
      <div class="stack-step"><span>{index:02d}</span><h3>{esc(step['title'])}</h3><p>{esc(step['text'])}</p><small>{esc(step['time'])}</small></div>"""
        )
    metrics = "".join(
        f'<div><strong>{esc(m["value"])}</strong><span>{esc(m["label"])}</span></div>' for m in stack["metrics"]
    )
    pitfalls = "".join(f"<li>{esc(item)}</li>" for item in stack["pitfalls"])
    guide_cards = "".join(
        f'<a class="related-guide" href="{ctx.u("guides/" + slug + ".html")}"><span class="guide-tag">{esc(ctx.guide(slug).get("tag", "Гайд"))}</span><h3>{esc(ctx.guide(slug)["title"])}</h3><span class="guide-meta">{reading_label(ctx.guide(slug)["reading"])}</span></a>'
        for slug in stack.get("guides", [])
        if slug in ctx.guide_map
    )
    marks = "".join(tool_mark(ctx, tool, "xs") for _, tool in tools)
    content = f"""
<div class="page-head stack-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><a href="{ctx.u('stacks/index.html')}">Стеки</a><span>/</span><span>{esc(stack['title'])}</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">{esc(stack['eyebrow'])}</span>
        <h1>{esc(stack['title'])}</h1>
        <p class="page-deck">{esc(stack['deck'])}</p>
        <div class="hero-actions"><a class="btn btn-accent" href="#stack-tools">Смотреть инструменты {icon('arrow-right', 'icon icon-xs')}</a><a class="btn btn-ghost" href="{ctx.u('quiz.html')}">Собрать свой</a></div>
      </div>
      <div class="stack-head-note">
        <div class="stack-head-facts"><div><span>Бюджет</span><strong>{esc(stack['budget'])}</strong></div><div><span>Окупаемость</span><strong>{esc(stack['payback'])}</strong></div></div>
        <div class="stack-head-marks">{marks}</div>
        <p>{esc(stack['audience'])}</p>
      </div>
    </div>
  </div>
</div>
<section class="section" id="stack-tools">
  <div class="container">
    <div class="section-head"><div><span class="eyebrow">Состав стека</span><h2>{len(tools)} инструментов под задачу</h2></div><a class="link-arrow" href="{ctx.u('tools/index.html')}">Весь каталог {icon('arrow-right', 'icon icon-xs')}</a></div>
    <div class="stack-tools">{''.join(tool_rows)}</div>
    <div class="stack-metrics">{metrics}</div>
    <div class="stack-process">
      <div class="section-head compact"><div><span class="eyebrow">План запуска</span><h2>Четыре шага без героизма</h2></div></div>
      <div class="stack-steps">{''.join(steps)}</div>
    </div>
    <div class="stack-pitfalls">
      <div><span class="eyebrow">Грабли</span><h2>Что чаще всего идёт не так</h2><p>Это не теория, а ограничения, которые мы видим в обзорах и гайдах. Проверьте их до покупки подписок.</p></div>
      <ul>{pitfalls}</ul>
    </div>
    {trust_panel(ctx, 'stack', '2026-11-16')}
    {f'<div class="related-section"><div class="section-head compact"><div><span class="eyebrow">Читать дальше</span><h2>Гайды по теме</h2></div></div><div class="related-guides">{guide_cards}</div></div>' if guide_cards else ''}
    <div class="utility-cta">
      <div><span class="eyebrow">Следующий шаг</span><h2>Посчитайте эффект до покупки.</h2><p>Калькулятор покажет, сколько времени и денег может освободить стек при ваших вводных.</p></div>
      <div class="utility-cta-actions"><a class="btn btn-accent" href="{ctx.u('calculator.html')}">Открыть калькулятор {icon('arrow-right', 'icon icon-xs')}</a><a class="btn btn-ghost" href="{ctx.u('stacks/index.html')}">Другие стеки</a></div>
    </div>
  </div>
</section>
"""
    return layout(
        ctx,
        f"{stack['title']}: инструменты и план запуска",
        stack["description"],
        content,
        body_class="page-stack",
        schemas=[
            breadcrumb_schema(
                ctx,
                [("Главная", "index.html"), ("Стеки", "stacks/index.html"), (stack["title"], f"stacks/{stack['slug']}.html")],
            ),
            webpage_schema(ctx, stack["title"], stack["description"]),
            {
                "@context": "https://schema.org",
                "@type": "HowTo",
                "name": stack["title"],
                "description": stack["description"],
                "step": [
                    {"@type": "HowToStep", "position": i, "name": step["title"], "text": step["text"]}
                    for i, step in enumerate(stack["steps"], start=1)
                ],
            },
            {
                "@context": "https://schema.org",
                "@type": "ItemList",
                "name": f"Инструменты: {stack['title']}",
                "itemListElement": [
                    {"@type": "ListItem", "position": i, "url": f"{str(ctx.site['url']).rstrip('/')}/tools/{tool['slug']}.html", "name": tool["name"]}
                    for i, (_, tool) in enumerate(tools, start=1)
                ],
            },
        ],
    )


def newsletter_index(ctx: Ctx) -> str:
    issues = ctx.newsletters
    cards = []
    for issue in issues:
        cards.append(
            f"""
      <a class="issue-card" href="{ctx.u('newsletter/' + issue['slug'] + '.html')}">
        <div class="issue-card-top"><span class="issue-number">№ {esc(issue['number'])}</span><time datetime="{esc(issue['date'])}">{date_ru(issue['date'])}</time></div>
        <h2>{esc(issue['title'])}</h2>
        <p>{esc(issue['deck'])}</p>
        <span class="issue-card-foot">{issue['readTime']} мин чтения {icon('arrow-right', 'icon icon-xs')}</span>
      </a>"""
        )
    latest = issues[0] if issues else None
    content = f"""
<div class="page-head newsletter-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><span>Рассылка</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Письмо по понедельникам</span>
        <h1>Один стек.<br><em>Ноль шума.</em></h1>
        <p class="page-deck">Короткий дайджест для тех, кто внедряет AI, а не коллекционирует подписки. Архив выпусков открыт — можно читать без подписки.</p>
        <div class="newsletter-page-form">{newsletter_form(ctx)}</div>
      </div>
      <div class="page-head-note"><span class="note-number">{len(issues)}</span><p>выпуска в архиве. Один разбор, три инструмента и один совет — без «10 сервисов, которые изменят всё».</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container">
    <div class="newsletter-what">
      <div><span class="eyebrow">Что внутри</span><h2>Письмо, которое можно прочитать за кофе.</h2></div>
      <div class="newsletter-what-grid">
        <div><span>01</span><h3>Один разбор</h3><p>Почему инструмент работает или нет — на конкретном сценарии, а не в вакууме.</p></div>
        <div><span>02</span><h3>Три инструмента</h3><p>С ценой, доступом из РФ и честным ограничением. Без партнёрских вставок без пометки.</p></div>
        <div><span>03</span><h3>Один совет</h3><p>Маленькое действие, которое можно сделать на этой неделе. Или не делать, если не нужно.</p></div>
      </div>
    </div>
    <div class="section-head"><div><span class="eyebrow">Архив</span><h2>Выпуски</h2></div>{f'<a class="link-arrow" href="{ctx.u("newsletter/" + latest["slug"] + ".html")}">Свежий выпуск {icon("arrow-right", "icon icon-xs")}</a>' if latest else ''}</div>
    <div class="issue-grid">{''.join(cards)}</div>
    <div class="newsletter-archive-note">{icon('alert', 'icon icon-xs')} Мы не публикуем выдуманные охваты и не обещаем «тысячи подписчиков». Если рассылка ещё не отправлялась, архив — это её публичная версия на сайте.</div>
  </div>
</section>
"""
    return layout(
        ctx,
        "Рассылка Stacklight: архив выпусков",
        "Архив рассылки Stacklight: один стек, один разбор и три инструмента без шума. Читайте выпуски без подписки.",
        content,
        body_class="page-newsletter",
        schemas=[
            breadcrumb_schema(ctx, [("Главная", "index.html"), ("Рассылка", "newsletter/index.html")]),
            webpage_schema(
                ctx,
                "Рассылка Stacklight: архив выпусков",
                "Архив рассылки Stacklight: один стек, один разбор и три инструмента без шума. Читайте выпуски без подписки.",
                "CollectionPage",
            ),
            item_list_schema(
                ctx,
                "Архив рассылки Stacklight",
                [(f"Выпуск {i['number']}: {i['title']}", f"newsletter/{i['slug']}.html") for i in issues],
            ),
        ],
    )


def newsletter_issue(ctx: Ctx, issue: dict) -> str:
    sections = []
    for index, section in enumerate(issue.get("sections", []), start=1):
        paragraphs = "".join(f"<p>{esc(p)}</p>" for p in section.get("paragraphs", []))
        links = "".join(
            f'<a class="text-link" href="{ctx.u(link["href"])}">{esc(link["label"])} {icon("arrow-right", "icon icon-xs")}</a>'
            for link in section.get("links", [])
        )
        sections.append(
            f"""
      <section class="issue-section">
        <span class="eyebrow">{index:02d}</span>
        <h2>{esc(section['title'])}</h2>
        {paragraphs}
        {f'<div class="issue-links">{links}</div>' if links else ''}
      </section>"""
        )
    picks = []
    for slug in issue.get("picks", []):
        if slug not in ctx.tool_map:
            continue
        tool = ctx.tool(slug)
        picks.append(
            f"""
      <a class="issue-pick" href="{ctx.u('tools/' + tool['slug'] + '.html')}">
        {tool_mark(ctx, tool, 'xs')}
        <span><strong>{esc(tool['name'])}</strong><small>{esc(price_line(ctx, tool) or tool['pricing'])} · {esc(_access_label(tool))}</small></span>
        {icon('arrow-right', 'icon icon-xs')}
      </a>"""
        )
    guide = ctx.guide(issue["guide"]) if issue.get("guide") in ctx.guide_map else None
    guide_html = (
        f'<a class="issue-guide" href="{ctx.u("guides/" + guide["slug"] + ".html")}"><span class="eyebrow">Гайд выпуска</span><h3>{esc(guide["title"])}</h3><span>{reading_label(guide["reading"])} {icon("arrow-right", "icon icon-xs")}</span></a>'
        if guide
        else ""
    )
    tip = issue.get("tip", {})
    content = f"""
<div class="page-head issue-head">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки"><a href="{ctx.u('index.html')}">Главная</a><span>/</span><a href="{ctx.u('newsletter/index.html')}">Рассылка</a><span>/</span><span>Выпуск {esc(issue['number'])}</span></nav>
    <div class="page-head-grid">
      <div>
        <span class="eyebrow">Выпуск {esc(issue['number'])} · {date_ru(issue['date'])} · {issue['readTime']} мин</span>
        <h1>{esc(issue['title'])}</h1>
        <p class="page-deck">{esc(issue['deck'])}</p>
      </div>
      <div class="page-head-note"><span class="note-number">{esc(issue['number'])}</span><p>выпуск рассылки. Один разбор, три инструмента и один совет — в текстовом виде, без вебинара.</p></div>
    </div>
  </div>
</div>
<section class="section">
  <div class="container issue-layout">
    <article class="issue-body prose">
      <p class="issue-lead">{esc(issue['lead'])}</p>
      {''.join(sections)}
      {f'<div class="issue-tip"><span class="eyebrow">Совет</span><h2>{esc(tip.get("title", ""))}</h2><p>{esc(tip.get("text", ""))}</p></div>' if tip else ''}
      <div class="issue-footer-nav"><a class="text-link" href="{ctx.u('newsletter/index.html')}">{icon('arrow-left', 'icon icon-xs')} Все выпуски</a><a class="text-link" href="{ctx.u('quiz.html')}">Подобрать стек {icon('arrow-right', 'icon icon-xs')}</a></div>
    </article>
    <aside class="issue-aside">
      <div class="issue-subscribe"><span class="eyebrow">Подписка</span><h3>Следующий выпуск — в понедельник.</h3><p>Один разбор и три инструмента. Без спама.</p>{newsletter_form(ctx, compact=True)}</div>
      <div class="issue-picks"><span class="eyebrow">Инструменты выпуска</span>{''.join(picks)}</div>
      {guide_html}
      <a class="issue-archive-link" href="{ctx.u('newsletter/index.html')}">{icon('layers', 'icon icon-xs')} Архив рассылки <span>{len(ctx.newsletters)} выпуска</span></a>
    </aside>
  </div>
</section>
"""
    return layout(
        ctx,
        f"Выпуск {issue['number']}: {issue['title']}",
        issue["deck"],
        content,
        body_class="page-issue",
        og_type="article",
        schemas=[
            breadcrumb_schema(
                ctx,
                [
                    ("Главная", "index.html"),
                    ("Рассылка", "newsletter/index.html"),
                    (f"Выпуск {issue['number']}", f"newsletter/{issue['slug']}.html"),
                ],
            ),
            webpage_schema(ctx, f"Выпуск {issue['number']}: {issue['title']}", issue["deck"], "WebPage"),
            {
                "@context": "https://schema.org",
                "@type": "Article",
                "headline": issue["title"],
                "description": issue["deck"],
                "datePublished": issue["date"],
                "dateModified": issue["date"],
                "author": {"@type": "Organization", "name": "Stacklight", "url": str(ctx.site["url"]).rstrip("/") + "/"},
                "publisher": {
                    "@type": "Organization",
                    "name": "Stacklight",
                    "logo": {"@type": "ImageObject", "url": str(ctx.site["url"]).rstrip("/") + "/assets/icon-512.png"},
                },
                "mainEntityOfPage": f"{str(ctx.site['url']).rstrip('/')}/newsletter/{issue['slug']}.html",
                "inLanguage": "ru-RU",
            },
        ],
    )


def not_found(ctx: Ctx) -> str:
    popular = ctx.featured_tools()[:3]
    cards = "".join(tool_card(ctx, tool, show_compare=False) for tool in popular)
    categories = "".join(
        f'<a class="chip" href="{ctx.u("categories/" + cat["slug"] + ".html")}">{esc(cat["name"])}</a>' for cat in ctx.categories[:6]
    )
    content = f"""
<div class="container not-found">
  <span class="eyebrow">Ошибка 404</span>
  <div class="not-found-grid">
    <div class="not-found-main">
      <h1>404</h1>
      <h2>Эта страница ушла<br><em>в архив.</em></h2>
      <p>Ссылка устарела, или мы что-то переименовали. Начните с каталога — там всё на месте. Или попробуйте поиск: он ищет по инструментам, гайдам, категориям и словарю.</p>
      <div class="not-found-actions">
        <button class="btn btn-accent" type="button" data-search-open>{icon('search', 'icon icon-xs')} Найти инструмент</button>
        <a class="btn btn-outline" href="{ctx.u('tools/index.html')}">В каталог</a>
        <a class="btn btn-ghost" href="{ctx.u('index.html')}">На главную</a>
      </div>
    </div>
    <aside class="not-found-panel">
      <span class="eyebrow">Часто ищут</span>
      <div class="not-found-links">
        <a href="{ctx.u('quiz.html')}">Подобрать AI-стек {icon('arrow-right', 'icon icon-xs')}</a>
        <a href="{ctx.u('free.html')}">Бесплатные инструменты {icon('arrow-right', 'icon icon-xs')}</a>
        <a href="{ctx.u('calculator.html')}">Калькулятор экономии {icon('arrow-right', 'icon icon-xs')}</a>
        <a href="{ctx.u('glossary.html')}">Словарь терминов {icon('arrow-right', 'icon icon-xs')}</a>
        <a href="{ctx.u('guides/index.html')}">Все гайды {icon('arrow-right', 'icon icon-xs')}</a>
      </div>
      <div class="not-found-chips">{categories}</div>
    </aside>
  </div>
  <section class="not-found-popular">
    <div class="section-head compact"><div><span class="eyebrow">Выбор редакции</span><h2>Популярное в каталоге</h2></div><a class="link-arrow" href="{ctx.u('tools/index.html')}">Все инструменты {icon('arrow-right', 'icon icon-xs')}</a></div>
    <div class="tools-grid">{cards}</div>
  </section>
</div>
"""
    return layout(
        ctx,
        "Страница не найдена",
        "Страница не найдена. Вернитесь в каталог AI-инструментов Stacklight или воспользуйтесь поиском.",
        content,
        body_class="page-404",
        schemas=[],
        robots="noindex, follow",
    )
