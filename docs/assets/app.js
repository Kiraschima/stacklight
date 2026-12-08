/* Stacklight — lightweight interactions. No dependencies. */
(function () {
  "use strict";

  var BASE = window.STACKLIGHT_BASE || "";
  var DATA = window.STACKLIGHT || { tools: [], categories: [], guides: [], site: {} };
  var TOOLS = window.STACKLIGHT_INTERACTIVE || DATA.tools || [];
  var RUB_RATE = (DATA.site && DATA.site.pricing && DATA.site.pricing.usdRub) || 100;
  var BY_SLUG = {};
  TOOLS.forEach(function (t) {
    BY_SLUG[t.slug] = t;
  });

  var KEYS = {
    theme: "stacklight:theme",
    saved: "stacklight:saved",
    compare: "stacklight:compare",
    cookie: "stacklight:cookie"
  };

  function getConsent() {
    try {
      return localStorage.getItem(KEYS.cookie) || "";
    } catch (e) {
      return "";
    }
  }
  function setConsent(value) {
    try {
      if (value) localStorage.setItem(KEYS.cookie, value);
      else localStorage.removeItem(KEYS.cookie);
    } catch (e) {
      /* storage can be disabled — analytics stays off */
    }
  }
  function analyticsAllowed() {
    var value = getConsent();
    return value === "granted" || value === "1";
  }

  function $(sel, root) {
    return (root || document).querySelector(sel);
  }
  function $$(sel, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(sel));
  }
  function url(path) {
    return BASE + path;
  }
  function esc(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }
  function rub(value) {
    var n = Math.round(Number(value) || 0);
    try {
      return new Intl.NumberFormat("ru-RU").format(n) + " ₽";
    } catch (e) {
      return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, " ") + " ₽";
    }
  }
  function read(key, fallback) {
    try {
      var raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (e) {
      return fallback;
    }
  }
  function save(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch (e) {
      /* storage can be disabled — the site still works */
    }
  }
  function debounce(fn, wait) {
    var timer = null;
    return function () {
      var args = arguments;
      var self = this;
      clearTimeout(timer);
      timer = setTimeout(function () {
        fn.apply(self, args);
      }, wait);
    };
  }

  function loadAnalytics() {
    var config = window.__stacklightAnalytics;
    if (!config || !analyticsAllowed() || window.__stacklightAnalyticsLoaded) return;
    window.__stacklightAnalyticsLoaded = true;
    try {
      if (config.metrika) {
        (function (m, e, t, r, i, k, a) {
          m[i] = m[i] || function () { (m[i].a = m[i].a || []).push(arguments); };
          m[i].l = 1 * new Date();
          for (var j = 0; j < document.scripts.length; j++) {
            if (document.scripts[j].src === r) return;
          }
          k = e.createElement(t);
          a = e.getElementsByTagName(t)[0];
          k.async = 1;
          k.src = r;
          a.parentNode.insertBefore(k, a);
        })(window, document, "script", "https://mc.yandex.ru/metrika/tag.js", "ym");
        window.__stacklightMetrika = config.metrika;
        window.ym(config.metrika, "init", {
          clickmap: true,
          trackLinks: true,
          accurateTrackBounce: true,
          webvisor: true
        });
      }
      if (config.ga4) {
        window.dataLayer = window.dataLayer || [];
        window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
        window.gtag("js", new Date());
        window.gtag("config", config.ga4);
        var ga = document.createElement("script");
        ga.async = true;
        ga.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(config.ga4);
        document.head.appendChild(ga);
      }
      if (config.plausible) {
        var plausible = document.createElement("script");
        plausible.defer = true;
        plausible.dataset.domain = config.plausible;
        plausible.src = "https://plausible.io/js/script.js";
        document.head.appendChild(plausible);
      }
      if (config.adsense) {
        var ads = document.createElement("script");
        ads.async = true;
        ads.crossOrigin = "anonymous";
        ads.src = "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=" + encodeURIComponent(config.adsense);
        document.head.appendChild(ads);
      }
    } catch (e) {
      /* analytics must never break the page */
    }
  }

  function track(event, props) {
    if (!analyticsAllowed()) return;
    var config = window.__stacklightAnalytics || {};
    if (config.metrics && ["quiz_complete", "quiz_tool_click", "search_no_results"].indexOf(event) !== -1) {
      fetch(config.metrics, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ event: event }),
        credentials: "omit",
        referrerPolicy: "no-referrer",
        keepalive: true
      }).catch(function () {});
    }
    if (!window.__stacklightAnalyticsLoaded) return;
    try {
      if (window.plausible) window.plausible(event, { props: props || {} });
      if (window.gtag) window.gtag("event", event, props || {});
      if (window.ym && window.__stacklightMetrika) {
        window.ym(window.__stacklightMetrika, "reachGoal", event, props || {});
      }
      window.dataLayer = window.dataLayer || [];
      window.dataLayer.push(Object.assign({ event: event }, props || {}));
    } catch (e) {
      /* analytics must never break the page */
    }
  }

  var toastEl = $("[data-toast]");
  var toastTimer = null;
  function toast(message) {
    if (!toastEl) return;
    toastEl.textContent = message;
    toastEl.classList.add("is-visible");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      toastEl.classList.remove("is-visible");
    }, 2600);
  }

  /* ------------------------------- Theme ------------------------------- */

  var themeToggle = $("[data-theme-toggle]");
  if (themeToggle) {
    var syncThemeToggle = function () {
      var dark = document.documentElement.dataset.theme === "dark";
      themeToggle.setAttribute("aria-pressed", String(dark));
      themeToggle.setAttribute("aria-label", dark ? "Включить светлую тему" : "Включить тёмную тему");
    };
    syncThemeToggle();
    themeToggle.addEventListener("click", function () {
      var next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      try {
        localStorage.setItem(KEYS.theme, next);
      } catch (e) {
        /* ignore */
      }
      syncThemeToggle();
    });
  }

  /* ---------------------------- Mobile menu ---------------------------- */

  var menuToggle = $("[data-menu-toggle]");
  var mobileMenu = $("[data-mobile-menu]");
  if (menuToggle && mobileMenu) {
    var closeMenu = function (returnFocus) {
      if (mobileMenu.hasAttribute("hidden")) return;
      mobileMenu.setAttribute("hidden", "");
      menuToggle.setAttribute("aria-expanded", "false");
      menuToggle.setAttribute("aria-label", "Открыть меню");
      if (returnFocus) menuToggle.focus();
    };
    menuToggle.addEventListener("click", function () {
      var open = mobileMenu.hasAttribute("hidden");
      mobileMenu.toggleAttribute("hidden", !open);
      menuToggle.setAttribute("aria-expanded", String(open));
      menuToggle.setAttribute("aria-label", open ? "Закрыть меню" : "Открыть меню");
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") closeMenu(true);
    });
  }

  /* ------------------------------- Saved ------------------------------- */

  function getSaved() {
    var list = read(KEYS.saved, []);
    return Array.isArray(list) ? list.filter(function (s) { return !!BY_SLUG[s]; }) : [];
  }
  function setSaved(list) {
    save(KEYS.saved, list);
    document.dispatchEvent(new CustomEvent("stacklight:savedchange"));
  }
  function toggleSaved(slug) {
    var list = getSaved();
    var index = list.indexOf(slug);
    if (index > -1) {
      list.splice(index, 1);
      toast("Убрано из сохранённых");
    } else {
      list.push(slug);
      toast("Сохранено. Список — в закладке сверху.");
    }
    setSaved(list);
    return list.indexOf(slug) > -1;
  }
  function updateSavedUI() {
    var list = getSaved();
    $$("[data-save]").forEach(function (btn) {
      var active = list.indexOf(btn.getAttribute("data-save")) > -1;
      btn.setAttribute("aria-pressed", String(active));
      btn.classList.toggle("is-saved", active);
      if (btn.classList.contains("btn")) {
        if (!btn.dataset.label) btn.dataset.label = btn.textContent.trim() || "Сохранить";
        btn.innerHTML =
          '<svg class="icon icon-xs" viewBox="0 0 24 24" fill="' + (active ? "currentColor" : "none") + '" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h12a1 1 0 0 1 1 1v17l-7-4-7 4V4a1 1 0 0 1 1-1z"/></svg> ' +
          (active ? "Сохранено" : btn.dataset.label);
        btn.setAttribute("aria-label", active ? "Убрать из сохранённых" : "Сохранить инструмент");
      }
    });
    var counter = $("[data-saved-count]");
    if (counter) {
      counter.textContent = String(list.length);
      counter.hidden = list.length === 0;
    }
  }
  document.addEventListener("click", function (event) {
    var btn = event.target.closest("[data-save]");
    if (!btn) return;
    event.preventDefault();
    toggleSaved(btn.getAttribute("data-save"));
  });
  document.addEventListener("stacklight:savedchange", updateSavedUI);

  function renderSavedPage() {
    var grid = $("[data-saved-grid]");
    if (!grid) return;
    var empty = $("[data-saved-empty]");
    var list = getSaved();
    if (!list.length) {
      grid.innerHTML = "";
      if (empty) empty.hidden = false;
      return;
    }
    if (empty) empty.hidden = true;
    grid.innerHTML = list
      .map(function (slug) {
        var t = BY_SLUG[slug];
        return (
          '<article class="saved-card">' +
          '<div class="saved-card-head">' +
          toolMark(t, "sm") +
          "<div><a href=\"" + url("tools/" + t.slug + ".html") + '">' + esc(t.name) + "</a><span>" + esc(categoryName(t.category)) + "</span></div>" +
          "</div>" +
          "<p>" + esc(t.tagline) + "</p>" +
          '<div class="saved-card-foot"><span>' + esc(t.pricing) + "</span>" +
          '<div class="saved-card-actions">' +
          '<button class="card-icon" type="button" data-save="' + esc(t.slug) + '" aria-pressed="true" aria-label="Убрать из сохранённых" title="Убрать"><svg class="icon icon-xs" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h12a1 1 0 0 1 1 1v17l-7-4-7 4V4a1 1 0 0 1 1-1z"/></svg></button>' +
          '<a class="card-icon" href="' + url("tools/" + t.slug + ".html") + '" aria-label="Открыть обзор ' + esc(t.name) + '" title="Открыть обзор"><svg class="icon icon-xs" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14"/><path d="m13 6 6 6-6 6"/></svg></a>' +
          "</div></div></article>"
        );
      })
      .join("");
    updateSavedUI();
  }

  function isLight(hex) {
    var value = String(hex || "").replace("#", "");
    if (value.length === 3) value = value.split("").map(function (c) { return c + c; }).join("");
    var r = parseInt(value.slice(0, 2), 16) || 0;
    var g = parseInt(value.slice(2, 4), 16) || 0;
    var b = parseInt(value.slice(4, 6), 16) || 0;
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255 > 0.68;
  }

  function toolMark(t, size) {
    size = size || "sm";
    var style = ' style="--brand:' + esc(t.color) + ";--brand-ink:" + (isLight(t.color) ? "#11130f" : "#fff") + '"';
    if (t.logo) {
      return '<span class="tool-mark tool-mark-' + size + ' tool-mark-logo"' + style + ' aria-hidden="true"><img src="' + url(t.logo) + '" alt="" loading="lazy" decoding="async"></span>';
    }
    return '<span class="tool-mark tool-mark-' + size + '"' + style + ' aria-hidden="true">' + esc(t.mark || t.name.slice(0, 2)) + "</span>";
  }

  function categoryName(slug) {
    for (var i = 0; i < (DATA.categories || []).length; i++) {
      if (DATA.categories[i].slug === slug) return DATA.categories[i].name;
    }
    return "Инструмент";
  }

  /* ------------------------------ Compare ------------------------------ */

  function getCompare() {
    var list = read(KEYS.compare, []);
    return Array.isArray(list) ? list.filter(function (s) { return !!BY_SLUG[s]; }).slice(0, 3) : [];
  }
  function setCompare(list) {
    save(KEYS.compare, list.slice(0, 3));
    document.dispatchEvent(new CustomEvent("stacklight:comparechange"));
  }
  function addCompare(slug, silent) {
    var list = getCompare();
    if (list.indexOf(slug) > -1) {
      if (!silent) toast("Уже в сравнении");
      return;
    }
    if (list.length >= 3) {
      toast("В сравнении максимум три инструмента");
      return;
    }
    list.push(slug);
    setCompare(list);
    if (!silent) toast("Добавлено к сравнению");
  }
  function removeCompare(slug) {
    setCompare(getCompare().filter(function (s) { return s !== slug; }));
  }

  function trayToolMark(t) {
    return toolMark(t, "xs");
  }

  function renderTray() {
    var tray = $("[data-compare-tray]");
    if (!tray) return;
    var list = getCompare();
    var onComparePage = document.body.classList.contains("page-compare");
    tray.hidden = onComparePage || list.length === 0;
    var count = $("[data-compare-count]", tray);
    if (count) count.textContent = String(list.length);
    var items = $("[data-compare-items]", tray);
    if (items) {
      items.innerHTML = list
        .map(function (slug) {
          var t = BY_SLUG[slug];
          return '<span class="compare-tray-item">' + trayToolMark(t) + esc(t.name) + '<button type="button" data-compare-remove="' + esc(slug) + '" aria-label="Убрать ' + esc(t.name) + '">' + '<svg class="icon icon-xs" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button></span>';
        })
        .join("");
    }
  }

  document.addEventListener("click", function (event) {
    var add = event.target.closest("[data-compare]");
    if (add) {
      event.preventDefault();
      addCompare(add.getAttribute("data-compare"));
      return;
    }
    var remove = event.target.closest("[data-compare-remove]");
    if (remove) {
      event.preventDefault();
      removeCompare(remove.getAttribute("data-compare-remove"));
      return;
    }
    var clear = event.target.closest("[data-compare-clear]");
    if (clear) {
      event.preventDefault();
      setCompare([]);
      toast("Сравнение очищено");
      return;
    }
    var preset = event.target.closest("[data-compare-preset]");
    if (preset) {
      event.preventDefault();
      setCompare(preset.getAttribute("data-compare-preset").split(",").filter(function (s) { return !!BY_SLUG[s]; }));
      return;
    }
  });
  document.addEventListener("stacklight:comparechange", renderTray);

  function renderComparePage() {
    var app = $("[data-compare-app]");
    if (!app) return;
    if (!app.dataset.ready) {
      var raw = "";
      try {
        raw = new URLSearchParams(window.location.search).get("tools") || "";
      } catch (e) {}
      if (raw) {
        var preset = raw.split(",").map(function (s) { return s.trim(); }).filter(function (s) { return !!BY_SLUG[s]; });
        if (preset.length) setCompare(preset);
      }
      app.dataset.ready = "1";
    }
    var options = $("[data-compare-options]", app);
    var search = $("[data-compare-search]", app);
    var stage = $("[data-compare-stage]", app);
    var empty = $("[data-compare-empty]", app);
    var tableWrap = $("[data-compare-table-wrap]", app);

    function drawOptions() {
      if (!options) return;
      var query = (search && search.value ? search.value : "").trim().toLowerCase();
      var chosen = getCompare();
      var matches = TOOLS.filter(function (t) {
        if (!query) return true;
        return matchesQuery(t.name + " " + t.tagline + " " + categoryName(t.category) + " " + t.bestFor + " " + (t.useCases || []).join(" "), query);
      });
      options.innerHTML = matches
        .map(function (t) {
          var added = chosen.indexOf(t.slug) > -1;
          return (
            '<button class="compare-option' + (added ? " is-added" : "") + '" type="button" data-compare-add="' + esc(t.slug) + '"' + (added ? " disabled" : "") + ">" +
            trayToolMark(t) +
            "<span>" + esc(t.name) + "</span></button>"
          );
        })
        .join("") || '<p class="search-empty">Ничего не нашлось</p>';
    }

    function drawStage() {
      var chosen = getCompare();
      var hasItems = chosen.length > 0;
      if (empty) empty.hidden = hasItems;
      if (tableWrap) tableWrap.hidden = !hasItems;
      if (!hasItems || !tableWrap) return;
      var head = chosen
        .map(function (slug) {
          var t = BY_SLUG[slug];
          return (
            "<th scope=\"col\"><div class=\"compare-th-tool\">" +
            toolMark(t, "sm") +
            '<a href="' + url("tools/" + t.slug + ".html") + '">' + esc(t.name) + "</a>" +
            "<span>" + esc(t.pricing) + "</span>" +
            '<button class="compare-remove" type="button" data-compare-remove="' + esc(t.slug) + '">Убрать</button>' +
            "</div></th>"
          );
        })
        .join("");
      var rows = [
        { label: "Оценка", value: function (t) { return '<span class="compare-score">' + esc(t.rating) + "</span> / 5"; } },
        { label: "Для чего", value: function (t) { return esc(t.bestFor); } },
        { label: "Цена", value: function (t) { return esc(t.pricing); } },
        { label: "Free-тариф", value: function (t) { return t.freePlan ? '<span class="compare-yes">Да</span>' : '<span class="compare-no">Нет</span>'; } },
        { label: "Категория", value: function (t) { return esc(categoryName(t.category)); } },
        { label: "Плюсы", value: function (t) { return (t.pros || []).map(function (p) { return "• " + esc(p); }).join("<br>"); } },
        { label: "Минусы", value: function (t) { return (t.cons || []).map(function (p) { return "• " + esc(p); }).join("<br>"); } },
        { label: "Вердикт", value: function (t) { return esc(t.verdict); } },
        {
          label: "Ссылка",
          value: function (t) {
            var href = t.affiliateUrl || t.website;
            return '<a class="text-link" href="' + esc(href) + '" target="_blank" rel="' + (t.affiliateUrl ? "sponsored " : "") + 'noopener">На сайт</a>';
          }
        }
      ];
      var body = rows
        .map(function (row) {
          return "<tr><th scope=\"row\" class=\"row-label\">" + row.label + "</th>" + chosen.map(function (slug) { return "<td>" + row.value(BY_SLUG[slug]) + "</td>"; }).join("") + "</tr>";
        })
        .join("");
      tableWrap.innerHTML = '<table class="compare-table"><caption class="sr-only">Сравнение выбранных AI-инструментов</caption><thead><tr><th scope="col" class="row-label">Критерий</th>' + head + "</tr></thead><tbody>" + body + "</tbody></table>";
    }

    if (search) {
      search.addEventListener("input", debounce(drawOptions, 120));
    }
    app.addEventListener("click", function (event) {
      var add = event.target.closest("[data-compare-add]");
      if (add) {
        addCompare(add.getAttribute("data-compare-add"));
      }
    });
    document.addEventListener("stacklight:comparechange", function () {
      drawOptions();
      drawStage();
    });
    drawOptions();
    drawStage();
  }

  /* ------------------------------- Search ------------------------------ */

  var searchDialog = $("[data-search-dialog]");
  var searchInput = $("[data-search-input]");
  var searchResults = $("[data-search-results]");
  var lastFocus = null;
  var searchIndex = -1;
  var searchItems = [];
  var searchData = null;
  var searchLoading = null;
  var lastSearchMiss = "";

  var STATIC_PAGES = [
    { title: "О Stacklight", desc: "Кто мы и как зарабатываем", href: "about.html", type: "Страница" },
    { title: "Методика оценок", desc: "Как считается Stacklight score", href: "methodology.html", type: "Страница" },
    { title: "Партнёрам", desc: "Реклама и партнёрские форматы", href: "partners.html", type: "Страница" },
    { title: "Контакты", desc: "Написать редакции", href: "contact.html", type: "Страница" },
    { title: "Раскрытие партнёрских ссылок", desc: "Как мы монетизируем сайт", href: "disclosure.html", type: "Страница" },
    { title: "Сравнение инструментов", desc: "Собрать стек из трёх сервисов", href: "compare.html", type: "Сервис" },
    { title: "Готовые сравнения", href: "comparisons/index.html", type: "Сравнения" },
    { title: "Альтернативы AI-инструментов", desc: "Чем заменить сервис по цене, доступу или задаче", href: "alternatives/index.html", type: "Подборка" },
    { title: "Готовые AI-стеки", desc: "Инструменты и план запуска под роль и задачу", href: "stacks/index.html", type: "Стеки" },
    { title: "Рассылка Stacklight", desc: "Архив выпусков: один стек, один разбор", href: "newsletter/index.html", type: "Рассылка" },
    { title: "Сохранённые инструменты", desc: "Ваш локальный список", href: "saved.html", type: "Сервис" },
    { title: "Подобрать AI-стек", desc: "Квиз на пять вопросов", href: "quiz.html", type: "Сервис" },
    { title: "Калькулятор экономии", desc: "Посчитать эффект от внедрения AI", href: "calculator.html", type: "Сервис" },
    { title: "Словарь AI-терминов", desc: "Понятный глоссарий без жаргона", href: "glossary.html", type: "Страница" },
    { title: "Бесплатные AI-инструменты", desc: "Подборка с рабочими free-тарифами", href: "free.html", type: "Подборка" },
    { title: "Внедрение AI", desc: "Подобрать исполнителя под задачу", href: "implementation.html", type: "Сервис" },
    { title: "Медиакит", desc: "Аудитория, форматы и условия", href: "mediakit.html", type: "Партнёрам" },
    { title: "Что нового", desc: "История изменений Stacklight", href: "changelog.html", type: "Страница" }
  ];

  var SEARCH_SYNONYMS = [
    { test: /нейросет|искусственн|(^|\s)ии(\s|$)|(^|\s)ai(\s|$)/, terms: ["ai", "ии", "ассистент", "chatgpt", "claude", "gigachat", "gemini"] },
    { test: /бот|chatbot/, terms: ["бот", "chatbot", "tidio", "intercom", "manychat", "поддержк"] },
    { test: /картин|изображен|визуал/, terms: ["изображен", "дизайн", "midjourney", "canva", "kandinsky", "shedevrum"] },
    { test: /видео|ролик|монтаж/, terms: ["видео", "монтаж", "opusclip", "runway", "heygen", "capcut", "descript"] },
    { test: /текст|копирайт|редактур|перевод/, terms: ["текст", "writing", "grammarly", "jasper", "copy-ai", "deepl"] },
    { test: /встреч|созвон|транскрип/, terms: ["встреч", "транскрип", "fathom", "otter", "fireflies"] },
    { test: /рассылк|email|письм/, terms: ["рассылк", "email", "brevo", "маркетинг"] },
    { test: /презентац|слайд/, terms: ["презентац", "gamma", "tome", "beautiful"] },
    { test: /автоматизац|интеграц/, terms: ["автоматизац", "интеграц", "zapier", "make", "n8n", "lindy"] },
    { test: /поддержк|клиент/, terms: ["поддержк", "клиент", "tidio", "intercom", "manychat", "hubspot"] },
    { test: /бесплат|free/, terms: ["free", "бесплат"] }
  ];

  function expandQuery(query) {
    var q = String(query || "").toLowerCase().trim();
    if (!q) return [];
    var terms = [q];
    SEARCH_SYNONYMS.forEach(function (group) {
      if (group.test.test(q)) {
        group.terms.forEach(function (term) {
          if (terms.indexOf(term) === -1) terms.push(term);
        });
      }
    });
    return terms;
  }

  function matchesQuery(haystack, query) {
    var terms = expandQuery(query);
    if (!terms.length) return true;
    var text = String(haystack || "").toLowerCase();
    return terms.some(function (term) { return text.indexOf(term) > -1; });
  }

  function buildSearchIndex(data) {
    var items = [];
    (data.tools || []).forEach(function (details) {
      var t = BY_SLUG[details.slug];
      if (!t) return;
      items.push({
        title: t.name,
        desc: t.tagline,
        href: "tools/" + t.slug + ".html",
        type: categoryName(t.category),
        mark: t,
        featured: Boolean(details.featured),
        haystack: [t.name, t.tagline, details.summary, details.bestFor, categoryName(t.category), (details.useCases || []).join(" ")].join(" ").toLowerCase()
      });
    });
    (data.guides || []).forEach(function (g) {
      items.push({
        title: g.title,
        desc: g.description,
        href: "guides/" + g.slug + ".html",
        type: g.tag || "Гайд",
        haystack: (g.title + " " + g.description + " " + (g.tag || "")).toLowerCase()
      });
    });
    (data.categories || []).forEach(function (c) {
      items.push({
        title: c.name,
        desc: c.job,
        href: "categories/" + c.slug + ".html",
        type: "Категория",
        haystack: (c.name + " " + c.job + " " + c.description).toLowerCase()
      });
    });
    (data.glossary || []).forEach(function (g) {
      items.push({
        title: g.term,
        desc: g.definition,
        href: "glossary.html#" + g.slug,
        type: "Словарь",
        haystack: (g.term + " " + g.definition).toLowerCase()
      });
    });
    (data.stacks || []).forEach(function (s) {
      items.push({
        title: s.title,
        desc: s.description,
        href: "stacks/" + s.slug + ".html",
        type: "Стек · " + s.budget,
        haystack: (s.title + " " + s.description + " " + (s.audience || "") + " " + (s.budget || "")).toLowerCase()
      });
    });
    STATIC_PAGES.forEach(function (p) {
      var desc = p.href === "comparisons/index.html"
        ? "Готовые разборы цен, доступа и различий (" + data.comparisonCount + ")"
        : p.desc;
      items.push({
        title: p.title,
        desc: desc,
        href: p.href,
        type: p.type,
        haystack: (p.title + " " + desc).toLowerCase()
      });
    });
    return items;
  }

  function loadSearch() {
    if (searchData || searchLoading) return;
    searchResults.textContent = "Загружаем каталог…";
    searchResults.setAttribute("aria-busy", "true");
    var script = document.createElement("script");
    searchLoading = script;
    function finish() {
      searchLoading = null;
      searchResults.removeAttribute("aria-busy");
      script.remove();
      if (window.STACKLIGHT_SEARCH) {
        searchData = buildSearchIndex(window.STACKLIGHT_SEARCH);
        if (!searchDialog.hidden) renderSearch(searchInput.value);
        return;
      }
      searchResults.innerHTML = '<p class="search-empty" role="status">Не удалось загрузить поиск. <a href="' + esc(url("tools/index.html")) + '">Открыть каталог</a></p>';
    }
    script.onload = finish;
    script.onerror = finish;
    script.src = url("assets/search-data.js");
    document.head.appendChild(script);
  }

  var reportSearchMiss = debounce(function (query) {
    if (!searchDialog.hidden && !searchItems.length && searchInput.value.trim().toLowerCase() === query && query !== lastSearchMiss) {
      lastSearchMiss = query;
      track("search_no_results");
    }
  }, 800);

  function resultMark(item) {
    if (item.mark) {
      return toolMark(item.mark, "xs");
    }
    return '<span class="tool-mark tool-mark-xs" style="--brand:var(--olive);--brand-ink:#fff" aria-hidden="true">#</span>';
  }

  function renderSearch(query) {
    if (!searchData) return;
    var q = (query || "").trim().toLowerCase();
    var items = q
      ? searchData.filter(function (item) { return matchesQuery(item.haystack, q); })
      : searchData.filter(function (item) { return item.featured; }).slice(0, 6);
    items = items.slice(0, 12);
    searchItems = items;
    searchIndex = -1;
    if (!items.length) {
      searchResults.innerHTML = '<p class="search-empty" role="status">Ничего не нашлось. Попробуйте «ChatGPT», «рассылки» или «встречи».</p>';
      if (q.length >= 2 && analyticsAllowed()) reportSearchMiss(q);
      return;
    }
    searchResults.innerHTML =
      (q ? "" : '<div class="search-group-label">Выбор редакции</div>') +
      items.map(function (item) {
        return (
          '<a class="search-result" href="' + url(item.href) + '">' +
          resultMark(item) +
          '<span class="search-result-copy"><span class="search-result-name">' + esc(item.title) + '</span><span class="search-result-meta">' + esc(item.type) + " · " + esc(item.desc) + "</span></span>" +
          '<span class="search-result-go">↵</span></a>'
        );
      }).join("");
  }

  function openSearch() {
    if (!searchDialog) return;
    lastFocus = document.activeElement;
    searchDialog.hidden = false;
    document.body.style.overflow = "hidden";
    if (searchInput) {
      searchInput.value = "";
      setTimeout(function () { searchInput.focus(); }, 30);
    }
    if (searchData) renderSearch("");
    else loadSearch();
  }
  function closeSearch() {
    if (!searchDialog) return;
    searchDialog.hidden = true;
    document.body.style.overflow = "";
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }
  function moveSearch(delta) {
    if (!searchItems.length) return;
    searchIndex = (searchIndex + delta + searchItems.length) % searchItems.length;
    $$(".search-result", searchResults).forEach(function (el, i) {
      el.classList.toggle("is-active", i === searchIndex);
      if (i === searchIndex) el.scrollIntoView({ block: "nearest" });
    });
  }

  document.addEventListener("click", function (event) {
    if (event.target.closest("[data-search-open]")) {
      event.preventDefault();
      openSearch();
    }
    if (event.target.closest("[data-search-close]")) {
      event.preventDefault();
      closeSearch();
    }
    var result = event.target.closest(".search-result");
    if (result && searchDialog) {
      closeSearch();
    }
  });
  if (searchInput) {
    searchInput.addEventListener("input", debounce(function () { renderSearch(searchInput.value); }, 80));
    searchInput.addEventListener("keydown", function (event) {
      if (event.key === "ArrowDown") {
        event.preventDefault();
        moveSearch(1);
      } else if (event.key === "ArrowUp") {
        event.preventDefault();
        moveSearch(-1);
      } else if (event.key === "Enter") {
        var target = searchItems[searchIndex] || searchItems[0];
        if (target) window.location.href = url(target.href);
      }
    });
  }
  document.addEventListener("keydown", function (event) {
    var tag = (event.target.tagName || "").toLowerCase();
    var typing = tag === "input" || tag === "textarea" || tag === "select" || event.target.isContentEditable;
    if ((event.key === "/" || ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k")) && !typing) {
      event.preventDefault();
      openSearch();
    }
    if (event.key === "Escape" && searchDialog && !searchDialog.hidden) {
      closeSearch();
    }
  });

  /* ------------------------------ Directory ---------------------------- */

  function initDirectory() {
    var directory = $("[data-directory]");
    var grid = $("[data-tools-grid]");
    if (!directory || !grid) return;
    var cards = $$("[data-tool-card]", grid);
    var search = $("[data-directory-search]", directory);
    var price = $("[data-price-filter]", directory);
    var country = $("[data-country-filter]", directory);
    var free = $("[data-free-filter]", directory);
    var sort = $("[data-sort-filter]", directory);
    var chips = $$("[data-category-filter]", document);
    var withoutVpn = $('[data-access-filter="without_vpn"]', document);
    var ruUi = $("[data-ru-ui-filter]", document);
    var localCard = $("[data-ru-card-filter]", document);
    var accessLabel = $("[data-access-label]");
    var countryNote = $("[data-country-note]");
    var count = $("[data-filter-count]");
    var empty = $("[data-empty-state]");
    var reset = $("[data-reset-filters]");
    var share = $("[data-share-filters]");
    var activeCategory = "all";
    var order = cards.map(function (card) { return card; });
    var markets = {
      RU: { rate: RUB_RATE, low: 2000, high: 5000, label: "Доступ из России", currency: "₽" },
      BY: { rate: Number(DATA.site.pricing.usdByn), low: 60, high: 150, label: "Доступ из Беларуси", currency: "BYN" },
      OTHER: { rate: 1, low: 20, high: 50, label: "Доступ и оплата зависят от страны", currency: "$" }
    };
    var params = null;
    try {
      params = new URLSearchParams(window.location.search);
    } catch (e) {
      params = null;
    }

    function setCategory(category) {
      activeCategory = category || "all";
      chips.forEach(function (chip) {
        var active = chip.getAttribute("data-category-filter") === activeCategory;
        chip.classList.toggle("is-active", active);
        chip.setAttribute("aria-pressed", String(active));
      });
    }

    function updateMarket() {
      var selected = country.value;
      var market = markets[selected];
      grid.dataset.country = selected;
      accessLabel.textContent = market.label;
      countryNote.hidden = selected !== "BY";
      [withoutVpn, localCard].forEach(function (control) {
        control.disabled = selected === "OTHER";
        control.closest("label").hidden = control.disabled;
        if (control.disabled) control.checked = false;
      });
      [["under2000", market.low], ["under5000", market.high]].forEach(function (pair) {
        price.querySelector('option[value="' + pair[0] + '"]').textContent =
          "До " + pair[1].toLocaleString("ru-RU") + " " + market.currency + "/мес";
      });
    }

    function syncUrl() {
      if (!params) return;
      var next = new URLSearchParams();
      var q = (search && search.value ? search.value : "").trim();
      if (q) next.set("q", q);
      if (activeCategory !== "all") next.set("category", activeCategory);
      if (country.value !== "RU") next.set("country", country.value);
      if (price && price.value !== "all") next.set("price", price.value);
      if (free && free.checked) next.set("free", "1");
      if (withoutVpn && withoutVpn.checked) next.set("vpn", "no");
      if (ruUi && ruUi.checked) next.set("ru", "1");
      if (localCard.checked) next.set("card", "1");
      if (sort && sort.value !== "recommended") next.set("sort", sort.value);
      var query = next.toString();
      var target = window.location.pathname + (query ? "?" + query : "") + window.location.hash;
      try {
        window.history.replaceState(null, "", target);
      } catch (e) {
        /* history can be unavailable in embedded views */
      }
    }

    function apply() {
      var q = (search && search.value ? search.value : "").trim().toLowerCase();
      var pricing = price ? price.value : "all";
      var selected = country.value;
      var market = markets[selected];
      var limit = pricing === "under2000" ? market.low : pricing === "under5000" ? market.high : null;
      var onlyFree = free ? free.checked : false;
      var onlyWithoutVpn = withoutVpn ? withoutVpn.checked : false;
      var onlyRuUi = ruUi ? ruUi.checked : false;
      var onlyLocalCard = localCard.checked;
      var visible = 0;

      cards.forEach(function (card) {
        var match = true;
        var usd = parseFloat(card.getAttribute("data-price-usd"));
        var plan = card.getAttribute("data-plan");
        var access = card.getAttribute(selected === "BY" ? "data-by-access" : "data-access");
        var hasLocalCard = selected === "BY" ? card.getAttribute("data-by-card") === "yes" : card.getAttribute("data-ru-card") === "true";
        if (activeCategory !== "all" && card.getAttribute("data-category") !== activeCategory) match = false;
        if (q && !matchesQuery(card.getAttribute("data-name") || "", q)) match = false;
        if ((onlyFree || pricing === "free") && plan !== "free") match = false;
        if (pricing === "paid" && plan !== "none" && plan !== "trial") match = false;
        if (pricing === "trial" && plan !== "trial") match = false;
        if (limit !== null && plan !== "free" && !(usd > 0 && usd * market.rate <= limit)) match = false;
        if (onlyWithoutVpn && access !== "without_vpn") match = false;
        if (onlyRuUi && card.getAttribute("data-ru-ui") !== "true") match = false;
        if (onlyLocalCard && !hasLocalCard) match = false;
        card.classList.toggle("is-filtered", !match);
        card.setAttribute("aria-hidden", String(!match));
        if (match) visible++;
      });

      if (count) {
        var word = visible % 10 === 1 && visible % 100 !== 11
          ? "инструмент"
          : visible % 10 >= 2 && visible % 10 <= 4 && !(visible % 100 >= 12 && visible % 100 <= 14)
            ? "инструмента"
            : "инструментов";
        count.textContent = visible + " " + word;
      }
      if (empty) empty.hidden = visible > 0;
      grid.hidden = visible === 0;
      syncUrl();
    }

    function drawSort() {
      var mode = sort ? sort.value : "recommended";
      var sorted = order.slice();
      if (mode === "rating") {
        sorted.sort(function (a, b) { return parseFloat(b.getAttribute("data-rating")) - parseFloat(a.getAttribute("data-rating")); });
      } else if (mode === "price") {
        sorted.sort(function (a, b) {
          var av = parseFloat(a.getAttribute("data-price-usd"));
          var bv = parseFloat(b.getAttribute("data-price-usd"));
          return (isNaN(av) ? 1e9 : av) - (isNaN(bv) ? 1e9 : bv);
        });
      } else if (mode === "name") {
        sorted.sort(function (a, b) { return a.getAttribute("data-name").localeCompare(b.getAttribute("data-name"), "ru"); });
      }
      sorted.forEach(function (card) { grid.appendChild(card); });
    }

    if (params) {
      if (search && params.get("q")) search.value = params.get("q");
      if (price && params.get("price")) {
        price.value = params.get("price");
        if (!price.value) price.value = "all";
      }
      if (Object.hasOwn(markets, params.get("country"))) country.value = params.get("country");
      if (free) free.checked = params.get("free") === "1";
      if (withoutVpn) withoutVpn.checked = params.get("vpn") === "no";
      if (ruUi) ruUi.checked = params.get("ru") === "1";
      localCard.checked = params.get("card") === "1";
      if (sort && params.get("sort")) sort.value = params.get("sort");
      setCategory(params.get("category") || "all");
    } else {
      setCategory("all");
    }

    if (search) search.addEventListener("input", debounce(apply, 90));
    if (price) price.addEventListener("change", apply);
    if (free) free.addEventListener("change", apply);
    if (withoutVpn) withoutVpn.addEventListener("change", apply);
    if (ruUi) ruUi.addEventListener("change", apply);
    localCard.addEventListener("change", apply);
    country.addEventListener("change", function () { updateMarket(); apply(); });
    if (sort) sort.addEventListener("change", function () { drawSort(); apply(); });
    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        setCategory(chip.getAttribute("data-category-filter"));
        apply();
      });
    });
    if (reset) {
      reset.addEventListener("click", function () {
        if (search) search.value = "";
        if (price) price.value = "all";
        if (free) free.checked = false;
        if (withoutVpn) withoutVpn.checked = false;
        if (ruUi) ruUi.checked = false;
        localCard.checked = false;
        country.value = "RU";
        if (sort) sort.value = "recommended";
        setCategory("all");
        updateMarket();
        drawSort();
        apply();
      });
    }
    if (share) {
      share.addEventListener("click", function () {
        var copy = function () { toast("Ссылка на подборку скопирована"); };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(window.location.href).then(copy).catch(function () { toast("Не удалось скопировать"); });
        } else {
          var input = document.createElement("input");
          input.value = window.location.href;
          document.body.appendChild(input);
          input.select();
          try { document.execCommand("copy"); copy(); } catch (e) { toast("Не удалось скопировать"); }
          input.remove();
        }
      });
    }
    updateMarket();
    drawSort();
    apply();
  }

  /* -------------------------------- Forms ------------------------------ */

  function postJson(endpoint, payload) {
    var controller = typeof AbortController !== "undefined" ? new AbortController() : null;
    var timer = controller ? setTimeout(function () { controller.abort(); }, 15000) : null;
    return fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "same-origin",
      body: JSON.stringify(payload),
      signal: controller ? controller.signal : undefined
    })
      .then(function (response) {
        return response.text().then(function (text) {
          var data = {};
          try {
            data = text ? JSON.parse(text) : {};
          } catch (e) {
            /* keep the HTTP status as the error source */
          }
          if (!response.ok) {
            var error = new Error((data && data.message) || "HTTP " + response.status);
            error.status = response.status;
            error.data = data;
            throw error;
          }
          return data;
        });
      })
      .then(
        function (data) {
          if (timer) clearTimeout(timer);
          return data;
        },
        function (error) {
          if (timer) clearTimeout(timer);
          throw error;
        }
      );
  }

  function formMeta(form) {
    var started = Number(form.getAttribute("data-started") || 0);
    var elapsed = started ? Date.now() - started : 1000;
    var hp = form.querySelector('input[name="website"]');
    var page = window.location.pathname;
    return {
      website: hp ? String(hp.value || "").trim() : "",
      elapsed_ms: elapsed,
      page: page.slice(0, 300)
    };
  }

  function initForms() {
    $$("[data-newsletter]").forEach(function (form) {
      form.setAttribute("data-started", String(Date.now()));
      form.addEventListener("submit", function (event) {
        event.preventDefault();
        var input = form.querySelector('input[type="email"]');
        var email = input ? input.value.trim() : "";
        if (!email || email.indexOf("@") < 1) {
          toast("Укажите корректный email");
          if (input) input.focus();
          return;
        }
        var endpoint = form.getAttribute("data-endpoint") || "";
        if (!endpoint) {
          track("newsletter_signup", { method: "mailto" });
          var mail = form.getAttribute("data-email") || "hello@stacklight.by";
          var subject = encodeURIComponent("Подписка на рассылку Stacklight");
          var body = encodeURIComponent("Добавьте меня в рассылку Stacklight.\n\nEmail: " + email + "\n\nСпасибо.");
          window.location.href = "mailto:" + mail + "?subject=" + subject + "&body=" + body;
          toast("Открываем почтовый клиент — подтвердите подписку письмом.");
          return;
        }
        var btn = form.querySelector('button[type="submit"]');
        if (btn) btn.disabled = true;
        var payload = formMeta(form);
        payload.email = email;
        payload.source = "newsletter";
        postJson(endpoint, payload)
          .then(function (data) {
            form.reset();
            form.setAttribute("data-started", String(Date.now()));
            track("newsletter_signup", {
              method: "api",
              status: (data && data.status) || "subscribed"
            });
            toast((data && data.message) || "Спасибо! Подписка сохранена.");
          })
          .catch(function (error) {
            if (error && error.status) {
              toast(error.message || "Не получилось отправить. Попробуйте ещё раз.");
            } else {
              toast("Сервис недоступен. Попробуйте позже или напишите на почту.");
            }
          })
          .then(function () {
            if (btn) btn.disabled = false;
          });
      });
    });

    $$("[data-contact-form]").forEach(function (form) {
      form.setAttribute("data-started", String(Date.now()));
      form.addEventListener("submit", function (event) {
        event.preventDefault();
        var data = new FormData(form);
        var mail = form.getAttribute("data-email") || "hello@stacklight.by";
        var name = String(data.get("name") || "").trim();
        var email = String(data.get("email") || "").trim();
        var topic = String(data.get("topic") || "Сообщение");
        var message = String(data.get("message") || "").trim();
        if (!name || !email || email.indexOf("@") < 1 || !message) {
          toast("Заполните имя, email и сообщение");
          return;
        }
        var endpoint = form.getAttribute("data-endpoint") || "";
        track("contact_form", { topic: topic, method: endpoint ? "api" : "mailto" });
        var fallback = function () {
          var subject = encodeURIComponent("[" + topic + "] Сообщение со Stacklight");
          var body = encodeURIComponent("Имя: " + name + "\nEmail: " + email + "\nТема: " + topic + "\n\n" + message);
          window.location.href = "mailto:" + mail + "?subject=" + subject + "&body=" + body;
          toast("Открываем почтовый клиент с готовым письмом.");
        };
        if (!endpoint) {
          fallback();
          return;
        }
        var btn = form.querySelector('button[type="submit"]');
        if (btn) btn.disabled = true;
        var payload = formMeta(form);
        payload.name = name;
        payload.email = email;
        payload.topic = topic;
        payload.message = message;
        postJson(endpoint, payload)
          .then(function (result) {
            form.reset();
            form.setAttribute("data-started", String(Date.now()));
            toast((result && result.message) || "Сообщение отправлено. Ответим в течение двух рабочих дней.");
          })
          .catch(function (error) {
            if (error && error.status) {
              toast(error.message || "Не получилось отправить. Попробуйте ещё раз.");
            } else {
              fallback();
            }
          })
          .then(function () {
            if (btn) btn.disabled = false;
          });
      });
    });
  }

  /* ------------------------------- Glossary ---------------------------- */

  function initGlossary() {
    var input = $("[data-glossary-search]");
    var list = $("[data-glossary-list]");
    if (!list) return;
    var terms = $$("[data-glossary-term]", list);
    var groups = $$("[data-glossary-group]", list);
    var count = $("[data-glossary-count]");
    var empty = $("[data-glossary-empty]");

    function apply() {
      var q = (input && input.value ? input.value : "").trim().toLowerCase();
      var visible = 0;
      terms.forEach(function (term) {
        var match = !q || (term.getAttribute("data-search") || "").indexOf(q) > -1;
        term.hidden = !match;
        if (match) visible++;
      });
      groups.forEach(function (group) {
        group.hidden = !group.querySelector("[data-glossary-term]:not([hidden])");
      });
      if (count) {
        var word = visible % 10 === 1 && visible % 100 !== 11
          ? "термин"
          : visible % 10 >= 2 && visible % 10 <= 4 && !(visible % 100 >= 12 && visible % 100 <= 14)
            ? "термина"
            : "терминов";
        count.textContent = visible + " " + word;
      }
      if (empty) empty.hidden = visible > 0;
      list.hidden = visible === 0;
    }

    if (input) input.addEventListener("input", debounce(apply, 80));
    apply();
  }

  /* --------------------------------- Quiz ------------------------------ */

  function initQuiz() {
    var root = $("[data-quiz]");
    if (!root) return;
    var form = $("[data-quiz-form]", root);
    var steps = $$("[data-quiz-step]", root);
    var result = $("[data-quiz-result]", root);
    var back = $("[data-quiz-back]", root);
    var next = $("[data-quiz-next]", root);
    var note = $("[data-quiz-note]", root);
    var progress = $("[data-quiz-progress]", root);
    var country = $("[data-quiz-country]", root);
    var seats = $("[data-quiz-seats]", root);
    var seatsField = $("[data-quiz-seats-field]", root);
    if (!form || !steps.length || !result) return;
    var current = 0;
    var answers = {};
    var pricing = DATA.site && DATA.site.pricing || {};
    var regions = {
      RU: { label: "Россия", currency: "₽", rate: RUB_RATE, low: 2000, mid: 5000 },
      BY: { label: "Беларусь", currency: "BYN", rate: pricing.usdByn || 2.995, low: 60, mid: 150 },
      OTHER: { label: "Другая страна", currency: "USD", rate: 1, low: 20, mid: 50 }
    };
    var amountFormatter = new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 2 });

    function regionCode() {
      return country && regions[country.value] ? country.value : "RU";
    }

    function money(cents, region) {
      return amountFormatter.format(cents / 100) + " " + region.currency;
    }

    function setupRegion() {
      var code = regionCode();
      var region = regions[code];
      $$("[data-quiz-budget-label]", form).forEach(function (label) {
        var amount = region[label.getAttribute("data-quiz-budget-label")];
        label.textContent = "До " + money(amount * 100, region) + " в месяц";
      });
      $$("[data-quiz-local-access]", form).forEach(function (option) {
        option.hidden = code === "OTHER";
        option.querySelector("input").disabled = option.hidden;
      });
      var accessDefault = $("[data-access='any']", form);
      if (code === "OTHER" && accessDefault) {
        accessDefault.checked = true;
        answers.access = readInput(accessDefault);
      }
    }

    function readInput(input) {
      var cats = {};
      try {
        cats = JSON.parse(input.getAttribute("data-cats") || "{}");
      } catch (e) {
        cats = {};
      }
      return {
        label: input.getAttribute("data-label") || input.value,
        cats: cats,
        ease: input.getAttribute("data-ease") || "",
        budget: input.getAttribute("data-budget") || "",
        access: input.getAttribute("data-access") || "",
        team: input.getAttribute("data-team") || ""
      };
    }

    function currentInput() {
      return form.querySelector("[data-quiz-step='" + current + "'] input:checked");
    }

    function setupSeats() {
      if (!seats) return;
      var team = answers.team && answers.team.team;
      var enabled = team === "team" || team === "company";
      if (seatsField) seatsField.hidden = !enabled;
      seats.disabled = !enabled;
      if (!enabled) return;
      var minimum = team === "team" ? 2 : 6;
      seats.min = String(minimum);
      if (team === "team") seats.max = "5";
      else seats.removeAttribute("max");
      if (!seats.value || !seats.validity.valid) seats.value = String(minimum);
    }

    function validInput(input) {
      if (!input) return false;
      if (input.name !== "team" || !seats || seats.disabled) return true;
      return Number.isSafeInteger(Number(seats.value)) && Number(seats.value) >= 2 && seats.validity.valid;
    }

    function drawStep() {
      steps.forEach(function (step, index) {
        step.classList.toggle("is-active", index === current);
      });
      var input = currentInput();
      var ready = validInput(input);
      if (back) back.disabled = current === 0;
      if (next) {
        next.disabled = !ready;
        next.innerHTML = (current === steps.length - 1 ? "Показать стек" : "Далее") +
          ' <svg class="icon icon-xs" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14"/><path d="m13 6 6 6-6 6"/></svg>';
      }
      if (note) note.textContent = input && !ready ? "Укажите число участников" : ready ? "" : "Выберите вариант, чтобы продолжить";
      if (progress) progress.style.width = Math.round(((current + 1) / steps.length) * 100) + "%";
    }

    function regionalAccess(tool, code) {
      if (code === "RU") {
        return { access: tool.russiaAccess, card: tool.ruCard === true ? "yes" : tool.ruCard === false ? "no" : "unknown" };
      }
      return code === "BY" && tool.regions && tool.regions.BY || {};
    }

    function accessLabel(status, code) {
      if (code === "OTHER") return "Уточните доступ и оплату в своей стране";
      var access = { without_vpn: "Без VPN", vpn: "Нужен VPN" }[status.access] || "Доступ не подтверждён";
      var card = { yes: "принимает местную карту", no: "местная карта не принимается" }[status.card] || "оплата местной картой не подтверждена";
      return access + " · " + card;
    }

    function monthlyPrice(tool, region, people) {
      var evidence = tool.pricingEvidence || {};
      var kind = evidence.freeKind;
      if (!kind) {
        kind = tool.pricingType === "trial" ? "trial" : tool.freePlan === true ? "free" : "unknown";
      }
      if (kind === "free") return { cost: 0, label: "Бесплатный тариф", note: evidence.freeLimit };

      var unit = tool.priceUnit || "мес";
      var usd = Number(tool.priceUsd);
      var count = unit === "место/мес" ? people : 1;
      var cost = Number.isFinite(usd) && usd > 0 && ["мес", "место/мес", "канал/мес"].indexOf(unit) !== -1
        ? Math.max(1, Math.round(usd * region.rate * count * 100))
        : null;
      if (!Number.isSafeInteger(cost)) cost = null;
      var label = cost === null ? "Месячную цену нужно уточнить" : "≈ " + money(cost, region) + "/мес";
      if (cost !== null && unit === "место/мес") label += people === 1 ? " за одно место" : " · число мест — " + people;
      if (cost !== null && unit === "канал/мес") label += " за один канал";
      if (kind === "trial") label += " · есть пробный период";
      var annual = /при оплате за год|при годовой оплате|при оплате на год|billed annually/i.test(tool.pricing || "");
      return { cost: cost, label: label, note: annual ? "Эта цена действует при оплате за год." : "" };
    }

    function card(item, code) {
      var tool = item.tool;
      var color = tool.color || "#191811";
      var ink = isLight(color) ? "#11130f" : "#ffffff";
      return (
        '<a class="quiz-result-card" href="' + url("tools/" + tool.slug + ".html") + '" data-quiz-tool="' + esc(tool.slug) + '">' +
        '<span class="quiz-result-mark' + (tool.logo ? " tool-mark-logo" : "") + '" style="--brand:' + esc(color) + ";--brand-ink:" + ink + '">' + (tool.logo ? '<img src="' + url(tool.logo) + '" alt="" loading="lazy" decoding="async">' : esc(tool.mark || tool.name.slice(0, 2))) + "</span>" +
        '<span class="quiz-result-copy"><span class="quiz-result-cat">' + esc(categoryName(tool.category)) + "</span>" +
        "<strong>" + esc(tool.name) + "</strong>" +
        '<span class="quiz-result-meta">' + esc(tool.bestFor || tool.tagline) + "</span>" +
        '<span class="quiz-result-meta">' + esc(item.price.label) + " · " + esc(accessLabel(item.status, code)) + "</span>" +
        (item.price.note ? '<span class="quiz-result-meta">' + esc(item.price.note) + "</span>" : "") +
        '</span><span class="quiz-result-rating">' + esc(tool.rating) + "</span></a>"
      );
    }

    function chooseStack(candidates, limit) {
      var best = { items: [], total: 0, score: 0 };
      candidates.sort(function (a, b) { return b.score - a.score; });

      function search(start, items, total, score) {
        var betterScore = score > best.score || (score === best.score && total < best.total);
        if (items.length > best.items.length || (items.length === best.items.length && betterScore)) {
          best = { items: items, total: total, score: score };
        }
        if (items.length === 3) return;
        // Check combinations so a high-scoring tool cannot crowd out a larger affordable stack.
        for (var index = start; index < candidates.length; index++) {
          var item = candidates[index];
          var nextTotal = total + (item.price.cost || 0);
          if (nextTotal > limit || !Number.isSafeInteger(nextTotal)) continue;
          var newCategory = !items.some(function (pick) { return pick.tool.category === item.tool.category; });
          search(index + 1, items.concat(item), nextTotal, score + item.score + (newCategory ? 12 : 0));
        }
      }

      search(0, [], 0, 0);
      return best;
    }

    function recommend() {
      var task = answers.task || { cats: {}, label: "" };
      var ease = answers.ease && answers.ease.ease;
      var budget = answers.budget && answers.budget.budget || "any";
      var access = answers.access && answers.access.access || "any";
      var team = answers.team && answers.team.team;
      var people = seats && !seats.disabled ? Number(seats.value) : 1;
      var code = regionCode();
      var region = regions[code];
      var limit = budget === "free" ? 0 : region[budget] ? region[budget] * 100 : Infinity;
      var accessExcluded = false;
      var priceExcluded = false;
      var candidates = [];

      TOOLS.forEach(function (tool) {
        var relevance = task.cats[tool.category];
        if (!relevance) return;
        var status = regionalAccess(tool, code);
        if (status.access === "blocked" || (access === "strict" && (status.access !== "without_vpn" || status.card !== "yes"))) {
          accessExcluded = true;
          return;
        }
        var price = monthlyPrice(tool, region, people);
        if (limit !== Infinity && (price.cost === null || price.cost > limit)) {
          priceExcluded = true;
          return;
        }

        var scores = tool.scores || {};
        var score = relevance * 10 + ((Number(tool.rating) || 4) - 4) * 6 + (tool.featured ? 1 : 0);
        if (ease === "high") score += (Number(scores.ease) || 0) * 1.3;
        if (ease === "low") score += (Number(scores.depth) || 0) * 1.3;
        if (access === "prefer") {
          if (status.access === "without_vpn") score += 7;
          if (tool.russianUI) score += 3;
          if (status.card === "yes") score += 3;
        }
        if ((team === "team" || team === "company") && ["sales-support", "automation", "productivity"].indexOf(tool.category) !== -1) score += 4;
        if (team === "clients" && tool.category === "sales-support") score += 5;
        if (team === "solo" && Number(scores.ease) >= 9) score += 3;
        if (price.cost === null) score -= 3;
        candidates.push({ tool: tool, score: score, price: price, status: status });
      });

      var stack = chooseStack(candidates, limit);
      return {
        items: stack.items,
        total: stack.total,
        totalKnown: stack.items.every(function (item) { return item.price.cost !== null; }),
        priceExcluded: priceExcluded || candidates.length > stack.items.length,
        accessExcluded: accessExcluded,
        region: region,
        code: code,
        budget: budget,
        limit: limit,
        access: access,
        people: people,
        task: task.label
      };
    }

    function showResult() {
      var data = recommend();
      var count = data.items.length;
      var title = ["Подходящих инструментов нет", "Найден 1 инструмент", "Найдены 2 инструмента", "Ваш стек из трёх инструментов"][count];
      var details = [data.task, data.region.label];
      if (data.limit !== Infinity) details.push("лимит " + money(data.limit, data.region) + "/мес");
      var notes = [];
      if (count < 3) {
        if (data.access === "strict" && data.accessExcluded) notes.push("У некоторых сервисов нет подтверждения доступа без VPN и оплаты местной картой.");
        if (data.budget === "free" && data.priceExcluded) notes.push("Для подбора нужны бесплатные тарифы без ограничения срока.");
        if (data.budget !== "free" && data.limit !== Infinity && data.priceExcluded) notes.push("Часть сервисов не укладывается в общий бюджет или требует уточнения цены.");
        notes.push("Измените ответы, чтобы пересчитать подбор.");
      }
      if (data.people > 1 && data.items.some(function (item) { return item.price.cost === 0; })) {
        notes.push("Проверьте, доступны ли всей команде нужные функции на бесплатных тарифах.");
      }
      var summary = (data.total > 0 ? "≈ " : "") + money(data.total, data.region) + " в месяц за весь стек.";
      if (!data.totalKnown) {
        summary = data.total > 0 ? "Известная часть — ≈ " + money(data.total, data.region) + "/мес. " : "";
        summary += "Итоговую стоимость нужно уточнить по тарифам.";
      }
      var calcBudget = Math.round(data.total * RUB_RATE / data.region.rate / 100);
      var calcQuery = data.totalKnown && Number.isSafeInteger(calcBudget) && Number.isSafeInteger(data.people)
        ? "?budget=" + calcBudget + "&people=" + data.people : "";
      var calculator = url("calculator.html" + calcQuery);
      form.hidden = true;
      result.hidden = false;
      if (progress) progress.style.width = "100%";
      result.innerHTML =
        "<h2>" + esc(title) + "</h2>" +
        '<p class="quiz-result-lead">' + esc(details.filter(Boolean).join(" · ")) +
        (count ? "<br><strong>" + esc(summary) + "</strong>" : "") + "</p>" +
        (count ? '<div class="quiz-result-list">' + data.items.map(function (item) { return card(item, data.code); }).join("") + "</div>" : "") +
        (notes.length ? '<div class="quiz-result-note">' + esc(notes.join(" ")) + "</div>" : "") +
        '<div class="quiz-result-actions">' +
        (count ? '<a class="btn btn-accent" href="' + esc(calculator) + '">Рассчитать окупаемость</a>' : "") +
        '<button class="btn btn-outline" type="button" data-quiz-edit>Изменить ответы</button>' +
        '<a class="btn btn-ghost" href="' + url("tools/index.html") + '">Открыть каталог</a>' +
        '<button class="btn btn-ghost" type="button" data-quiz-restart>Пройти заново</button></div>';
      result.focus();
      track("quiz_complete", {
        tools: data.items.map(function (item) { return item.tool.slug; }).join(","),
        budget: data.limit > 0 && data.limit !== Infinity ? String(data.limit / 100) : data.budget,
        access: data.access,
        country: data.code
      });
    }

    function edit(restart) {
      if (restart) {
        form.reset();
        answers = {};
        setupRegion();
        setupSeats();
      }
      current = 0;
      form.hidden = false;
      result.hidden = true;
      result.innerHTML = "";
      drawStep();
      var first = currentInput() || $("input", steps[0]);
      if (first) first.focus();
    }

    form.addEventListener("change", function (event) {
      if (event.target === country) {
        var priorBudget = $("input[name='budget']:checked", form);
        if (priorBudget) priorBudget.checked = false;
        delete answers.budget;
        setupRegion();
        drawStep();
        return;
      }
      var input = event.target.closest("input[type='radio']");
      if (!input) return;
      answers[input.name] = readInput(input);
      if (input.name === "team") setupSeats();
      drawStep();
    });
    if (seats) seats.addEventListener("input", drawStep);
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      if (next && !next.disabled) next.click();
    });
    if (next) {
      next.addEventListener("click", function () {
        var input = currentInput();
        if (!validInput(input)) return;
        answers[input.name] = readInput(input);
        if (current === steps.length - 1) {
          showResult();
          return;
        }
        current++;
        drawStep();
      });
    }
    if (back) {
      back.addEventListener("click", function () {
        if (current > 0) {
          current--;
          drawStep();
        }
      });
    }
    result.addEventListener("click", function (event) {
      if (event.target.closest("[data-quiz-restart]")) edit(true);
      if (event.target.closest("[data-quiz-edit]")) edit(false);
      var link = event.target.closest("[data-quiz-tool]");
      if (link) track("quiz_tool_click", { slug: link.dataset.quizTool, country: regionCode() });
    });

    setupRegion();
    setupSeats();
    drawStep();
  }

  /* ------------------------------ Calculator --------------------------- */

  function initCalculator() {
    var root = $("[data-calculator]");
    if (!root) return;
    var inputs = {};
    var outputs = {};
    var results = {};
    $$("[data-calc]", root).forEach(function (el) { inputs[el.getAttribute("data-calc")] = el; });
    $$("[data-calc-out]", root).forEach(function (el) { outputs[el.getAttribute("data-calc-out")] = el; });
    $$("[data-calc-output]", root).forEach(function (el) { results[el.getAttribute("data-calc-output")] = el; });
    var defaults = { hours: 8, people: 2, share: 30, rate: 1500, budget: 3000 };
    var usdRub = parseFloat(root.getAttribute("data-usd-rub")) || 100;
    var usdByn = parseFloat(root.getAttribute("data-usd-byn")) || 2.995;
    var stackParams = new URLSearchParams(window.location.search);
    ["budget", "people"].forEach(function (name) {
      var value = stackParams.get(name);
      var input = inputs[name];
      if (!input || value === null || !/^\d+$/.test(value)) return;
      var amount = Number(value);
      if (!Number.isSafeInteger(amount) || amount < Number(input.min)) return;
      input.max = Math.max(Number(input.max), amount);
      input.value = amount;
    });

    function byn(value) {
      var amount = value * usdByn / usdRub;
      return "≈ " + Math.round(amount).toLocaleString("ru-RU") + " BYN";
    }

    function numeric(name, fallback) {
      var el = inputs[name];
      var value = el ? parseFloat(el.value) : NaN;
      return isNaN(value) ? fallback : value;
    }

    function compute() {
      var hours = Math.max(1, numeric("hours", defaults.hours));
      var people = Math.max(1, numeric("people", defaults.people));
      var share = Math.min(100, Math.max(0, numeric("share", defaults.share)));
      var rate = Math.max(0, numeric("rate", defaults.rate));
      var budget = Math.max(0, numeric("budget", defaults.budget));
      var savedHours = hours * people * 4.33 * (share / 100);
      var savedMoney = savedHours * rate;
      var net = savedMoney - budget;
      var year = net * 12;

      if (outputs.hours) outputs.hours.textContent = hours + " ч";
      if (outputs.people) outputs.people.textContent = people;
      if (outputs.share) outputs.share.textContent = share + "%";
      if (results.saved) results.saved.textContent = rub(savedMoney);
      if (results["hours-saved"]) {
        results["hours-saved"].textContent = (Math.round(savedHours * 10) / 10).toLocaleString("ru-RU") + " ч";
      }
      if (results.cost) results.cost.textContent = rub(budget);
      if (results.net) {
        results.net.textContent = rub(net);
        results.net.classList.toggle("is-negative", net < 0);
      }
      if (results["byn-net"]) {
        results["byn-net"].textContent = byn(net);
        results["byn-net"].classList.toggle("is-negative", net < 0);
      }
      if (results.year) {
        results.year.textContent = rub(year);
        results.year.classList.toggle("is-negative", year < 0);
      }
      if (results.verdict) {
        results.verdict.classList.toggle("is-negative", net < 0);
        if (savedMoney <= 0) {
          results.verdict.textContent = "Заполните вводные, чтобы увидеть эффект.";
        } else if (net <= 0) {
          results.verdict.textContent = "При таких вводных инструменты не окупаются. Уменьшите бюджет или увеличьте долю автоматизации.";
        } else if (savedMoney < budget * 1.5) {
          results.verdict.textContent = "Эффект небольшой. Начните с одного инструмента и проверьте на практике.";
        } else {
          results.verdict.textContent = "Инструменты окупаются с запасом.";
        }
      }
    }

    Object.keys(inputs).forEach(function (name) {
      inputs[name].addEventListener("input", compute);
      inputs[name].addEventListener("change", compute);
    });
    $$("[data-calc-preset]", root).forEach(function (button) {
      button.addEventListener("click", function () {
        $$("[data-calc-preset]", root).forEach(function (el) { el.classList.remove("is-active"); });
        button.classList.add("is-active");
        if (inputs.share) inputs.share.value = button.getAttribute("data-calc-preset");
        compute();
      });
    });
    var reset = $("[data-calc-reset]", root);
    if (reset) {
      reset.addEventListener("click", function () {
        Object.keys(defaults).forEach(function (name) {
          if (inputs[name]) inputs[name].value = defaults[name];
        });
        $$("[data-calc-preset]", root).forEach(function (el) {
          el.classList.toggle("is-active", el.getAttribute("data-calc-preset") === String(defaults.share));
        });
        compute();
      });
    }
    compute();
  }

  /* ------------------------------ Lead form ---------------------------- */

  function initLeadForms() {
    $$("[data-lead-form]").forEach(function (form) {
      form.setAttribute("data-started", String(Date.now()));
      form.addEventListener("submit", function (event) {
        event.preventDefault();
        var data = new FormData(form);
        var name = String(data.get("name") || "").trim();
        var contact = String(data.get("contact") || "").trim();
        var consent = form.querySelector("input[name='consent']");
        if (!name || !contact) {
          toast("Укажите имя и контакт для ответа");
          return;
        }
        if (consent && !consent.checked) {
          toast("Нужно согласие на обработку данных");
          return;
        }
        var payload = formMeta(form);
        payload.name = name;
        payload.contact = contact;
        payload.consent = true;
        payload.task = String(data.get("task") || "");
        payload.budget = String(data.get("budget") || "");
        payload.timeline = String(data.get("timeline") || "");
        payload.message = String(data.get("message") || "");
        track("lead_submit", { task: payload.task, budget: payload.budget, method: form.getAttribute("data-endpoint") ? "api" : "mailto" });
        var endpoint = form.getAttribute("data-endpoint") || "";
        var fallback = function () {
          var mail = form.getAttribute("data-email") || "hello@stacklight.by";
          var subject = encodeURIComponent("[Внедрение AI] Заявка со Stacklight");
          var body = encodeURIComponent(
            "Имя: " + payload.name + "\nКонтакт: " + payload.contact +
            "\nЗадача: " + payload.task + "\nБюджет: " + payload.budget +
            "\nСрок: " + payload.timeline + "\n\n" + payload.message
          );
          window.location.href = "mailto:" + mail + "?subject=" + subject + "&body=" + body;
          toast("Открываем почтовый клиент с готовой заявкой.");
        };
        if (!endpoint) {
          fallback();
          return;
        }
        var btn = form.querySelector('button[type="submit"]');
        if (btn) btn.disabled = true;
        postJson(endpoint, payload)
          .then(function (result) {
            form.reset();
            form.setAttribute("data-started", String(Date.now()));
            toast((result && result.message) || "Заявка отправлена. Ответим в течение двух рабочих дней.");
          })
          .catch(function (error) {
            if (error && error.status) {
              toast(error.message || "Не получилось отправить. Попробуйте ещё раз.");
            } else {
              fallback();
            }
          })
          .then(function () {
            if (btn) btn.disabled = false;
          });
      });
    });
  }

  function initPrint() {
    document.addEventListener("click", function (event) {
      if (event.target.closest("[data-print]")) {
        event.preventDefault();
        window.print();
      }
    });
  }

  function initAffiliateTracking() {
    document.addEventListener("click", function (event) {
      var link = event.target.closest('a[rel*="sponsored"]');
      if (!link) return;
      track("affiliate_click", {
        tool: link.getAttribute("data-tool") || "unknown",
        href: link.getAttribute("href") || ""
      });
    });
  }

  /* ------------------------------- Cookie ------------------------------ */

  function initCookie() {
    var banner = $("[data-cookie-banner]");
    $$("[data-cookie-settings]").forEach(function (button) {
      button.addEventListener("click", function () {
        setConsent("");
        if (window.__stacklightAnalyticsLoaded) {
          window.location.reload();
          return;
        }
        if (banner) banner.hidden = false;
      });
    });
    if (!banner) return;
    if (!getConsent()) banner.hidden = false;
    var accept = $("[data-cookie-accept]", banner);
    if (accept) {
      accept.addEventListener("click", function () {
        setConsent("granted");
        banner.hidden = true;
        loadAnalytics();
      });
    }
    var reject = $("[data-cookie-reject]", banner);
    if (reject) {
      reject.addEventListener("click", function () {
        setConsent("denied");
        banner.hidden = true;
      });
    }
  }

  /* ----------------------------- Misc bits ----------------------------- */

  function initCopyLink() {
    $$("[data-copy-link]").forEach(function (button) {
      button.addEventListener("click", function () {
        var done = function () { toast("Ссылка скопирована"); };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(window.location.href).then(done).catch(function () {
            toast("Не удалось скопировать");
          });
        } else {
          var input = document.createElement("input");
          input.value = window.location.href;
          document.body.appendChild(input);
          input.select();
          try { document.execCommand("copy"); done(); } catch (e) { toast("Не удалось скопировать"); }
          input.remove();
        }
      });
    });
  }

  function initReveal() {
    var items = $$(".reveal");
    if (!items.length) return;
    if (!("IntersectionObserver" in window)) {
      items.forEach(function (el) { el.classList.add("is-in"); });
      return;
    }
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-in");
            observer.unobserve(entry.target);
          }
        });
      },
      { rootMargin: "0px 0px -8% 0px", threshold: 0.05 }
    );
    items.forEach(function (el) { observer.observe(el); });
  }

  function initHeader() {
    var header = $("[data-header]");
    if (!header) return;
    var onScroll = function () {
      header.classList.toggle("is-scrolled", window.scrollY > 8);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  /* -------------------------------- Init ------------------------------- */

  updateSavedUI();
  renderSavedPage();
  renderTray();
  renderComparePage();
  initDirectory();
  initForms();
  initLeadForms();
  initQuiz();
  initCalculator();
  initGlossary();
  initPrint();
  initAffiliateTracking();
  initCookie();
  loadAnalytics();
  initCopyLink();
  initReveal();
  initHeader();
  document.addEventListener("stacklight:savedchange", renderSavedPage);
})();

