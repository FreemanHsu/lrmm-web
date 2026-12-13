"use strict";

const assert = require("node:assert/strict");
const { test } = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const { allowed, changes, command, tuning, post } = require("./admin.js");
const read = file => fs.readFileSync(path.join(__dirname, file), "utf8");

test("permissions default to read-only and omit irrelevant fields", () => {
  for (const action of ["create", "enable", "disable", "announce", "publish", "rollback", "backup", "restore"]) {
    for (const role of ["viewer", "player", "unknown"]) {
      assert.throws(() => command(role, action, {}), /OPERATOR_DENIED/);
    }
    assert.equal(allowed("operator", action), ["create", "enable", "disable", "announce"].includes(action));
    assert.equal(allowed("maintainer", action), true);
  }
  assert.equal(allowed("maintainer", "constructor"), false);
  assert.deepEqual(command("operator", "disable", { account: " abc ", password: "irrelevant" }), { action: "disable", account: "abc" });
  assert.deepEqual(command("operator", "announce", { text: " 通知 ", password: "irrelevant" }), { action: "announce", text: "通知" });
  assert.throws(() => command("operator", "announce", { text: "通知\n换行" }), /INVALID_REQUEST/);
  for (const password of ["1234567", "密".repeat(25)]) {
    assert.throws(() => command("operator", "create", { account: "test", password }), /INVALID_REQUEST/);
  }
  assert.equal(command("operator", "create", { account: "test", password: "密".repeat(24) }).password.length, 24);
});

test("publication bounds, numeric comparisons and exact backup/version selection", () => {
  const values = Object.fromEntries(Object.entries(tuning).map(([key, [, min]]) => [key, min]));
  assert.deepEqual(command("maintainer", "publish", { values: { ...values, other: 42 } }), { action: "publish", values });
  for (const [key, [, min, max]] of Object.entries(tuning)) {
    for (const bad of [min - 1, max + 1, min + 0.5, NaN, "1"]) {
      assert.throws(() => command("maintainer", "publish", { values: { ...values, [key]: bad } }), /INVALID_RULES/);
    }
  }
  assert.deepEqual(changes({ xp: "经验" }, { xp: 100 }, { xp: 90 }), [["经验", 100, 90, -10]]);
  assert.throws(() => command("maintainer", "restore", { files: ["ok"], backup: "other" }), /INVALID_REQUEST/);
  assert.throws(() => command("maintainer", "rollback", { versions: [1], rollback: 2 }), /INVALID_RULES/);
  assert.deepEqual(command("maintainer", "restore", { files: ["ok"], backup: "ok" }), { action: "restore", backup: "ok" });
});

test("static resources and request transport are same-origin only", async t => {
  const html = read("index.html"), source = read("admin.js");
  assert.doesNotMatch(html, /https?:| on\w+=| style=|<script>/i);
  assert.doesNotMatch(source, /innerHTML|outerHTML|insertAdjacentHTML|localStorage|sessionStorage|indexedDB|document\.cookie|console\./i);
  assert.deepEqual([...html.matchAll(/(?:src|href)="([^"#]+)"/g)].map(m => m[1]), ["/ops/admin.css", "/ops/admin.js"]);
  const ids = [...html.matchAll(/\bid="([^"]+)"/g)].map(m => m[1]);
  assert.equal(ids.length, new Set(ids).size);
  for (const [, id] of source.matchAll(/\$\("([^"]+)"\)/g)) assert.ok(ids.includes(id), id);
  t.mock.method(globalThis, "fetch", async (url, init) => {
    assert.equal(url, "/ops/read");
    assert.equal(init.method, "POST");
    assert.equal(init.headers["X-LRMM-Admin"], "1");
    assert.equal(init.headers["Content-Type"], "application/json");
    assert.equal(init.redirect, "error");
    assert.equal(init.mode, "same-origin");
    assert.equal(init.cache, "no-store");
    assert.deepEqual(JSON.parse(init.body), { query: "test" });
    return { ok: false, status: 401, json: async () => ({}) };
  });
  await assert.rejects(post("read", { query: "test" }), /SESSION_EXPIRED/);
});

// Drive actual click handlers offline. No real DOM, browser profile, or API.
test("login clears password, preview requires a separate click, cancel/expiry invalidate it", async () => {
  class Element {
    constructor() {
      this.events = {};
      this.dataset = {};
      this.children = [];
      this.classList = { toggle() {} };
      this.value = "";
    }
    addEventListener(name, fn) { this.events[name] = fn; }
    append(...args) { this.children.push(...args); }
    replaceChildren(...args) { this.children = args; this.textContent = ""; }
    querySelectorAll() { return []; }
    close() { this.open = false; }
    showModal() { this.open = true; }
    focus() {}
    scrollIntoView() {}
    reset() {}
  }
  const elements = Object.fromEntries([...read("index.html").matchAll(/\bid="([^"]+)"/g)].map(m => [m[1], new Element()]));
  const form = { name: { value: "test" }, password: { value: "example" } };
  elements.login.elements = { namedItem: key => form[key] };
  const requests = [];
  let expired = false;
  const data = { name: "test", role: "operator", build: {}, data: {}, current: { version: 1, values: {} } };
  const fetch = async (url, init) => {
    requests.push([url, JSON.parse(init.body)]);
    const result = { "/ops/login": {}, "/ops/read": data, "/ops/preview": { token: "temporary", summary: "创建玩家" }, "/ops/confirm": { ok: true } };
    return { ok: !expired, status: expired ? 401 : 200, json: async () => result[url] };
  };
  const document = { getElementById: id => elements[id], createElement: () => new Element(), querySelectorAll: () => [] };
  vm.runInNewContext(read("admin.js"), { window: new Element(), document, fetch, TextEncoder });
  const tick = () => new Promise(resolve => setImmediate(resolve));
  elements.login.events.submit({ preventDefault() {} });
  assert.equal(form.password.value, "");
  await tick();
  assert.deepEqual(requests.map(([url]) => url), ["/ops/login", "/ops/read"]);
  const clickCreate = () => {
    elements.account.value = "tester";
    elements.password.value = "example-pass";
    elements.workspace.events.click({ target: { closest: () => ({ dataset: { action: "create" } }) } });
    assert.equal(elements.password.value, "");
  };
  clickCreate();
  await tick();
  assert.equal(elements.preview.open, true);
  assert.equal(requests.at(-1)[0], "/ops/preview");
  elements.cancel.events.click();
  elements.confirm.events.click();
  await tick();
  assert.equal(requests.length, 3);
  clickCreate();
  await tick();
  elements.confirm.events.click();
  elements.confirm.events.click();
  await tick();
  assert.deepEqual(requests.slice(-2), [["/ops/confirm", { token: "temporary" }], ["/ops/read", { query: "" }]]);
  expired = true;
  elements.refresh.events.click();
  await tick();
  assert.equal(elements.workspace.hidden, true);
  assert.equal(elements.login.hidden, false);
  assert.equal(elements.identity.textContent, "");
  assert.equal(elements.account.value, "");
});
