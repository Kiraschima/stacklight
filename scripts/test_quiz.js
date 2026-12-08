"use strict";

const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const source = readFileSync(path.join(__dirname, "../assets/app.js"), "utf8");

function tool(slug, overrides = {}) {
  return {
    slug,
    name: slug,
    category: "writing",
    rating: 4.5,
    scores: { ease: 8, depth: 8 },
    priceUsd: 8,
    priceUnit: "мес",
    russiaAccess: "without_vpn",
    ruCard: true,
    regions: { BY: { access: "without_vpn", card: "yes" } },
    ...overrides
  };
}

function runQuiz(tools, choices = {}) {
  const { country = "BY", access = "prefer", budget = "low", team = "solo", seats = "2" } = choices;
  function element(props = {}) {
    return {
      events: {},
      style: {},
      classList: { toggle() {} },
      dataset: {},
      addEventListener(event, handler) { this.events[event] = handler; },
      getAttribute(name) { return this.attributes && this.attributes[name]; },
      setAttribute(name, value) { this.attributes ||= {}; this.attributes[name] = value; },
      removeAttribute(name) { if (this.attributes) delete this.attributes[name]; },
      querySelector() { return null; },
      querySelectorAll() { return []; },
      focus() {},
      ...props
    };
  }
  const inputs = [
    { name: "task", attrs: { "data-cats": '{"writing":3,"assistants":2}' } },
    { name: "ease", attrs: { "data-ease": "high" } },
    { name: "access", attrs: { "data-access": access } },
    { name: "budget", attrs: { "data-budget": budget } },
    { name: "team", attrs: { "data-team": team } }
  ].map(({ name, attrs }) => element({ name, value: name, attributes: attrs, closest() { return this; } }));
  const checked = [];
  const form = element({
    querySelector(selector) {
      const step = selector.match(/data-quiz-step='(\d)'/);
      return step ? checked[Number(step[1])] : null;
    }
  });
  const result = element({ hidden: true, innerHTML: "" });
  const next = element({ disabled: true });
  const countrySelect = element({ value: country });
  const seatField = element({ value: "", validity: { valid: true } });
  const root = element({
    querySelector(selector) {
      return {
        "[data-quiz-form]": form,
        "[data-quiz-result]": result,
        "[data-quiz-next]": next,
        "[data-quiz-country]": countrySelect,
        "[data-quiz-seats]": seatField
      }[selector] || null;
    },
    querySelectorAll(selector) {
      return selector === "[data-quiz-step]" ? inputs.map(() => element()) : [];
    }
  });
  const document = element({
    querySelector(selector) { return selector === "[data-quiz]" ? root : null; }
  });
  const window = element({
    STACKLIGHT: { tools, site: { pricing: { usdRub: 100, usdByn: 3 } } },
    __stacklightAnalyticsLoaded: true,
    dataLayer: []
  });
  const localStorage = { getItem(key) { return key === "stacklight:cookie" ? "granted" : null; } };
  vm.runInNewContext(source, { window, document, localStorage });
  inputs.forEach((input, index) => {
    checked[index] = input;
    form.events.change({ target: input });
    if (input.name === "team") seatField.value = seats;
    assert.equal(next.disabled, false, "usable next button after selecting " + input.name);
    next.events.click();
  });
  assert.equal(result.hidden, false);
  return {
    result,
    slugs: [...result.innerHTML.matchAll(/class="quiz-result-card" href="tools\/([^"]+)\.html"/g)]
      .map((match) => match[1]),
    events: window.dataLayer
  };
}

test("strict Belarus free mode excludes trials and unconfirmed access or card data", () => {
  const { result, slugs } = runQuiz([
    tool("free", { pricingEvidence: { freeKind: "free", freeLimit: "10 запросов в месяц" } }),
    tool("trial", { freePlan: true, pricingEvidence: { freeKind: "trial" } }),
    tool("unknown", { freePlan: true, regions: {} }),
    tool("card-unknown", { freePlan: true, regions: { BY: { access: "without_vpn", card: "unknown" } } }),
    tool("blocked", { freePlan: true, regions: { BY: { access: "blocked", card: "yes" } } })
  ], { access: "strict", budget: "free" });
  assert.deepEqual(slugs, ["free"]);
  assert.match(result.innerHTML, /0 BYN/);
  assert.match(result.innerHTML, /10 запросов в месяц/);
  assert.match(result.innerHTML, /совпал.*один инструмент|1 инструмент/iu);
});

test("strict Belarus mode explains results when no tool qualifies", () => {
  const { result, slugs } = runQuiz([tool("ru-only", { freePlan: true, regions: {} })],
    { access: "strict", budget: "free" });
  assert.deepEqual(slugs, []);
  assert.match(result.innerHTML, /Подходящих инструментов нет/);
  assert.match(result.innerHTML, /Изменить ответы/);
});

test("legacy free flags apply only when pricing evidence and trial markers are missing", () => {
  const { slugs } = runQuiz([
    tool("legacy-free", { freePlan: true }),
    tool("legacy-trial", { freePlan: true, pricingType: "trial" }),
    tool("unconfirmed", { freePlan: true, pricingEvidence: { freeKind: "unknown" } })
  ], { budget: "free" });
  assert.deepEqual(slugs, ["legacy-free"]);
});

test("a budget caps the full stack and excludes unrelated and unpriced tools", () => {
  const { result, slugs } = runQuiz([
    tool("one"),
    tool("two"),
    tool("three", { category: "assistants" }),
    tool("irrelevant", { category: "automation", freePlan: true }),
    tool("unpriced", { priceUsd: null })
  ]);
  assert.equal(slugs.length, 2);
  assert.ok(slugs.includes("three"));
  assert.ok(slugs.every((slug) => ["one", "two", "three"].includes(slug)));
  assert.match(result.innerHTML, /48 BYN/);
  assert.match(result.innerHTML, /calculator\.html\?budget=1600/);
});

test("a feasible full stack takes precedence over one expensive recommendation", () => {
  const { slugs } = runQuiz([
    tool("expensive", { priceUsd: 20, rating: 5, featured: true }),
    tool("one", { priceUsd: 6 }),
    tool("two", { priceUsd: 6 }),
    tool("three", { priceUsd: 6 })
  ], { country: "RU" });
  assert.deepEqual(slugs, ["one", "two", "three"]);
});

test("per-seat prices count each requested seat and paid trials count the post-trial price", () => {
  const { result, slugs } = runQuiz([
    tool("trial", { priceUnit: "место/мес", freePlan: true, pricingEvidence: { freeKind: "trial" } }),
    tool("seats", { priceUnit: "место/мес", rating: 4.2 })
  ], { team: "team", seats: "2" });
  assert.deepEqual(slugs, ["trial"]);
  assert.match(result.innerHTML, /48 BYN/);
  assert.match(result.innerHTML, /пробный период/iu);
  assert.match(result.innerHTML, /calculator\.html\?budget=1600&amp;people=2/);
});

test("tool clicks report the selected slug and region", () => {
  const { result, events } = runQuiz([tool("picked", { freePlan: true })]);
  result.events.click({
    target: { closest(selector) { return selector.includes("tool") ? { dataset: { quizTool: "picked" } } : null; } }
  });
  assert.equal(events.at(-2).event, "quiz_complete");
  assert.equal(events.at(-1).event, "quiz_tool_click");
  assert.equal(events.at(-1).slug, "picked");
  assert.equal(events.at(-1).country, "BY");
});
