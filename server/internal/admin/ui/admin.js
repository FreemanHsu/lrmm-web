"use strict";

(() => {
  const roles = { viewer: "只读", operator: "运营", maintainer: "维护" };
  const actions = { create: "创建账号", disable: "停用账号", enable: "启用账号", announce: "发布公告",
    publish: "发布规则", rollback: "回退规则", backup: "备份", restore: "恢复到隔离库" };
  const tuning = {
    experience: ["经验倍率", 1, 5], gold: ["金币倍率", 1, 5], drop_percent: ["普通掉落 (%)", 25, 200],
    respawn_seconds: ["刷新时间 (秒)", 3, 120], market_percent: ["商店价格 (%)", 80, 300],
    mix_percent: ["合成费用 (%)", 50, 300], skill_percent: ["技能消耗 (%)", 50, 300],
    quest_percent: ["任务奖励 (%)", 50, 200], revive_gp: ["复活费用 (GP)", 1, 1000],
    core_percent: ["核心掉落 (%)", 25, 300], fusion_percent: ["合成成功率倍率 (%)", 50, 150]
  };
  const estimates = { xp: "经验", gp: "金币", shared: "共享掉落", potion: "药水价格", fusion: "合成费用",
    skill: "技能消耗", restoration: "复活费用", quest: "任务奖励", respawn: "刷新秒数",
    core: "核心（每千次有效击杀）", chance: "合成成功率 (%)" };
  const errors = {
    AUTH_FAILED: "账号或密码错误。", SESSION_EXPIRED: "登录已过期，请重新登录。",
    OPERATOR_DENIED: "当前身份没有操作权限。", INVALID_REQUEST: "请检查输入内容。",
    TEST_ONLY: "经验或金币超过 4 倍仅限隔离测试世界。",
    INVALID_RULES: "数值超出发布边界或版本不兼容。", STALE_RULES: "规则已更新，请刷新后重新预览。",
    PREVIEW_EXPIRED: "预览已失效，请重新预览。", ACCOUNT_EXISTS: "账号已存在。",
    ACCOUNT_NOT_FOUND: "找不到该账号。", ACCOUNT_STATE: "账号已经处于目标状态。",
    RULE_NOT_FOUND: "找不到该版本。", ID_CONFLICT: "请求号冲突，请刷新后核对审计记录。",
    RATE_LIMITED: "操作频繁，请稍后重试。", NETWORK: "请求未完成，请刷新后核对结果。"
  };
  const allowed = (role, action) => Object.hasOwn(actions, action) &&
    (role === "maintainer" || (role === "operator" && ["create", "enable", "disable", "announce"].includes(action)));
  const presets = { standard: "标准", casual: "休闲", test: "测试" };
  const categories = { maps: "地图", gates: "出口", encounters: "怪物分布", monsters: "怪物种类",
    quests: "任务", skills: "技能", recipes: "有向配方", pets: "宠物种类", items: "物品种类",
    bosses: "首领", spawns: "刷新点", shops: "商店", drops: "掉落", travel: "旅行", npcs: "NPC" };
  const validValues = values => !!values && Object.entries(tuning).every(([key, [, low, high]]) =>
    Number.isInteger(values[key]) && values[key] >= low && values[key] <= high);
  const restricted = (values, testWorld) => testWorld !== true && (values.experience > 4 || values.gold > 4);
  const sameValues = (a, b) => Object.keys(tuning).every(k => a?.[k] === b?.[k]);
  function availablePresets(result) {
    return Object.fromEntries(Object.keys(presets).filter(k => {
      const v = result.presets?.[k];
      return (k !== "test" || result.test_world === true) && validValues(v) && !restricted(v, result.test_world);
    }).map(k => [k, result.presets[k]]));
  }
  function rollbackBlock(row, build, testWorld) {
    if (!build.id || row.data?.manifest !== build.id) return "内容版本不同，需离线检查存档兼容性";
    if (!validValues(row.data.values)) return "历史参数不完整或越界，需先升级";
    if (restricted(row.data.values, testWorld)) return "仅限隔离测试世界";
    return "";
  }
  function verifyPreview(result, version, before, expected) {
    if (result.version !== version || !sameValues(before, result.before_values)) fail("STALE_RULES");
    if (!validValues(result.after_values) || !sameValues(expected, result.after_values) ||
        !Object.keys(estimates).every(k => Number.isFinite(result.before?.[k]) && Number.isFinite(result.after?.[k]))) {
      fail("INVALID_RULES");
    }
  }
  const changes = (labels, before, after) => Object.keys(labels).filter(key =>
    Number.isFinite(before?.[key]) && Number.isFinite(after?.[key])).map(key =>
    [Array.isArray(labels[key]) ? labels[key][0] : labels[key], before[key], after[key], after[key] - before[key]]);
  const fail = code => { throw new Error(code); };

  async function post(path, data) {
    const response = await fetch("/ops/" + path, {
      method: "POST", mode: "same-origin", credentials: "same-origin", cache: "no-store", redirect: "error",
      headers: { "Content-Type": "application/json", "X-LRMM-Admin": "1" }, body: JSON.stringify(data)
    });
    let body;
    try { body = await response.json(); } catch { body = null; }
    if (response.status === 401) fail(path === "login" ? "AUTH_FAILED" : "SESSION_EXPIRED");
    if (!response.ok || !body) fail(body?.code || "NETWORK");
    return body;
  }

  function command(role, action, input) {
    if (!allowed(role, action)) fail("OPERATOR_DENIED");
    const out = { action };
    if (["create", "enable", "disable"].includes(action)) {
      out.account = input.account.trim();
      if (!/^[A-Za-z0-9_-]{3,32}$/.test(out.account)) fail("INVALID_REQUEST");
      if (action === "create") {
        const length = new TextEncoder().encode(input.password).length;
        if (length < 8 || length > 72) fail("INVALID_REQUEST");
        out.password = input.password;
      }
    } else if (action === "announce") {
      out.text = input.text.trim();
      if (!out.text || [...out.text].length > 200 || /[\x00-\x1f\x7f]/.test(out.text)) fail("INVALID_REQUEST");
    } else if (action === "publish") {
      if (!validValues(input.values)) fail("INVALID_RULES");
      if (restricted(input.values, input.testWorld)) fail("TEST_ONLY");
      out.values = Object.fromEntries(Object.keys(tuning).map(k => [k, input.values[k]]));
    } else if (action === "rollback") {
      if (!input.versions.includes(input.rollback)) fail("INVALID_RULES");
      out.rollback = input.rollback;
    } else if (action === "restore") {
      if (!input.files.includes(input.backup)) fail("INVALID_REQUEST");
      out.backup = input.backup;
    }
    return out;
  }

  if (typeof document === "undefined") {
    module.exports = { allowed, changes, command, post, tuning, availablePresets, rollbackBlock, verifyPreview, estimates };
    return;
  }

  const $ = id => document.getElementById(id);
  const element = (tag, text) => {
    const el = document.createElement(tag);
    if (text != null) el.textContent = String(text);
    return el;
  };
  function table(columns, rows) {
    if (!rows.length) return element("p", "暂无记录");
    const box = element("div"), grid = element("table"), head = grid.createTHead().insertRow(), body = grid.createTBody();
    box.className = "scroll";
    for (const title of columns) head.append(element("th", title));
    for (const row of rows) {
      const tr = body.insertRow();
      for (const value of row) tr.insertCell().append(value instanceof Node ? value : String(value ?? "—"));
    }
    box.append(grid);
    return box;
  }
  function tiles(container, values, labels) {
    container.replaceChildren();
    for (const [key, name] of Object.entries(labels)) {
      const entry = element("div");
      entry.append(element("dt", name), element("dd", values?.[key] ?? "—"));
      container.append(entry);
    }
  }
  function details(title, content) {
    const box = element("details");
    box.append(element("summary", title), content);
    return box;
  }
  const at = ms => new Date(ms).toLocaleString("zh-CN", { hour12: false });
  const bound = value => value ? "绑定" : "流通";
  const item = v => v?.id ? [v.id, "种类 " + v.kind, "×" + v.qty, bound(v.bound), v.place].filter(Boolean).join(" · ") : "—";
  const places = { team: "出战", vault: "仓库", pocket: "携带", bag: "背包", gear: "装备" };
  const pet = v => v?.id ? [v.id, "种类 " + v.kind, "Lv." + (v.level ?? "—"), bound(v.bound),
    places[v.place] || v.place].filter(Boolean).join(" · ") : "—";
  const balance = (a, b) => (a ?? "—") + " → " + (b ?? "—");

  function character({ account, hero: h, assets: a, gp, items, pets, revivals }) {
    const box = element("article"), info = element("dl");
    info.className = "tiles";
    tiles(info, { account, id: h.id, slot: h.slot + 1, position: h.map + " · " + h.cell.join(", "),
      level: h.level, xp: h.experience, gold: h.gold, bound: a.bound_gold || 0, bank: a.bank, locked: a.bound_bank || 0,
      hp: h.stats.hp, mp: h.stats.mp, version: a.version, mix: a.mix_skill, points: a.points },
    { account: "账号", id: "角色 ID", slot: "角色槽", position: "地图 · 坐标", level: "等级", xp: "经验", gold: "随身 GP",
      bound: "其中绑定", bank: "银行 GP", locked: "其中绑定", hp: "生命", mp: "魔法", version: "存档版本", mix: "合成技能", points: "可用点数" });
    box.append(element("h3", h.name), info);
    const stock = [];
    for (const place of ["bag", "vault", "gear"]) {
      for (const [key, v] of Object.entries(a[place] || {})) stock.push([places[place], place === "gear" ? key : v.slot, item(v)]);
    }
    box.append(details("物品与装备", table(["位置", "槽位", "实例"], stock)),
      details("宠物与宠装", table(["宠物", "经验", "生命", "魔法", "装备"], (a.pets || []).map(v =>
        [pet(v), v.xp, v.hp + "/" + v.max_hp, v.mp + "/" + v.max_mp, item(v.gear)]))));
    const progress = [];
    for (const [key, title] of Object.entries({ quests: "任务", flags: "标记", skills: "技能", pity: "核心保底", material_miss: "材料未中", pet_dex: "宠物图鉴", recipe_dex: "合成图鉴", mix_miss: "合成未中", mix_bound: "合成绑定", grants: "已领取" })) {
      for (const [id, value] of Object.entries(a[key] || {})) progress.push([title, id, value === true ? "是" : value]);
    }
    box.append(details("任务、技能与保底", table(["类别", "编号", "状态"], progress)),
      details("复活费 · 最近 50 条", table(["版本", "费用", "扣费前（含击杀收入）", "扣费后"], (revivals || []).map(r =>
        [r.version, r.fee, r.wallet_before, r.wallet_after]))),
      details("GP 流水 · 最近 50 条", table(["版本", "原因", "变化", "随身", "银行", "绑定随身", "绑定银行"], (gp || []).map(g =>
        [g.version, g.reason, g.delta, balance(g.balance_before, g.balance_after), balance(g.bank_before, g.bank_after),
          balance(g.bound_before, g.bound_after), balance(g.bound_bank_before, g.bound_bank_after)]))));
    for (const [label, rows, formatter] of [["物品", items, item], ["宠物", pets, pet]]) {
      box.append(details(label + "流水 · 最近 50 条", table(["版本", "实例", "变更前", "变更后"], (rows || []).map(r =>
        [r.version, r.item_id ?? r.pet_id, formatter(r.prior), formatter(r.current_state)]))));
    }
    return box;
  }

  let role = "", pending = null, busy = false, versions = [], files = [], current = {};
  let testWorld = false, versionSeen = 0, choices = {}, history = new Map();
  const notice = (text, error = false) => {
    $("status").textContent = text;
    $("status").classList.toggle("error", error);
    if (error) $("status").scrollIntoView({ block: "nearest" });
  };
  function clearPreview() {
    pending = null;
    $("preview").close();
    $("summary").textContent = "";
    $("diff").replaceChildren();
  }
  function reset() {
    clearPreview();
    role = "";
    files = [];
    versions = [];
    current = {};
    testWorld = false;
    versionSeen = 0;
    choices = {};
    history.clear();
    $("login").reset();
    $("workspace").hidden = $("session").hidden = true;
    $("login").hidden = false;
    for (const id of ["identity","accounts","characters","rules","audit","values","backups","stats","counts","build","metrics","version","world-kind","build-base","increments","preset","draft-info","active-rule"]) $(id).replaceChildren();
    for (const id of ["query","account","password","announcement"]) $(id).value = "";
  }
  async function run(fn) {
    if (busy) return;
    busy = true;
    for (const button of document.querySelectorAll("button")) button.disabled = true;
    $("preset").disabled = true;
    for (const input of $("values").querySelectorAll("input")) input.disabled = true;
    try {
      await fn();
    } catch (error) {
      if (error.message === "SESSION_EXPIRED") reset();
      notice(Object.hasOwn(errors, error.message) ? errors[error.message] : errors.NETWORK, true);
    } finally {
      busy = false;
      $("preset").disabled = role !== "maintainer";
      for (const input of $("values").querySelectorAll("input")) input.disabled = false;
      for (const button of document.querySelectorAll("button")) button.disabled = false;
    }
  }
  function rowButton(action, data) {
    const b = element("button", "预览" + actions[action]);
    b.className = "quiet";
    Object.assign(b.dataset, { action }, data);
    return b;
  }
  const readValues = () => Object.fromEntries(Array.from($("values").querySelectorAll("input"),
    el => [el.name, el.valueAsNumber]));
  function describeDraft() {
    const draft = readValues();
    const invalid = !validValues(draft) || restricted(draft, testWorld);
    const count = Object.keys(tuning).filter(k => draft[k] !== current[k]).length;
    $("draft-info").classList.toggle("error", invalid);
    $("draft-info").textContent = invalid ? (restricted(draft, testWorld) ? errors.TEST_ONLY : errors.INVALID_RULES)
      : count ? "草稿变更 " + count + " 项。确认后对整个世界生效，刷新会清除草稿。" : "草稿与当前规则一致。";
  }
  $("preset").addEventListener("change", () => {
    if (busy || role !== "maintainer") return;
    const key = $("preset").value;
    const draft = key === "current" ? current : Object.hasOwn(choices, key) ? choices[key] : null;
    if (draft) for (const input of $("values").querySelectorAll("input")) input.value = draft[input.name];
    describeDraft();
  });
  $("values").addEventListener("input", () => {
    if (busy || role !== "maintainer") return;
    $("preset").value = "custom";
    describeDraft();
  });
  function render(result, query) {
    if (!Object.hasOwn(roles, result.role)) {
      reset();
      fail("OPERATOR_DENIED");
    }
    const { data, build, metrics } = result;
    role = result.role;
    const maintain = role === "maintainer";
    $("identity").textContent = result.name + " · " + roles[role];
    $("session").hidden = $("workspace").hidden = false;
    $("login").hidden = true;
    for (const el of document.querySelectorAll("[data-access]")) {
      el.hidden = el.dataset.access === "maintainer" ? !maintain : !allowed(role, "create");
    }
    tiles($("metrics"), { ...metrics, online: result.online }, { online: "在线人数", pending_max: "待处理峰值", channel_max: "通道峰值", overruns: "超时次数", overflow: "溢出次数" });
    tiles($("stats"), data.stats, { accounts: "账号总数", disabled: "已停用", characters: "角色", guilds: "公会", trades: "成交", kills: "击杀",
      items: "物品数量", pets: "宠物数量", gold: "随身 GP", bound_gold: "其中绑定", bank: "银行 GP", bound_bank: "其中绑定" });
    testWorld = result.test_world === true;
    $("world-kind").textContent = testWorld ? "隔离测试世界 · 资产仅限本环境" : "常规世界 · 经验和金币最高 4 倍";
    $("build").textContent = "当前内容 · 格式 " + (build.format ?? "未知") + " · " + build.id;
    $("build-base").textContent = "v07 基线 · " + (build.base || "未提供");
    const labels = keys => Object.fromEntries(keys.map(k => [k, Object.hasOwn(categories, k) ? categories[k] : k]));
    tiles($("counts"), build.counts, labels(Object.keys(build.counts || {})));
    const deltas = Object.entries(build.changes || {}).filter(([, n]) => Number.isSafeInteger(n));
    const increments = Object.fromEntries(deltas.map(([k, n]) => [k, n > 0 ? "+" + n : String(n)]));
    tiles($("increments"), increments, labels(Object.keys(increments)));
    $("change-note").textContent = deltas.length ? "相对 v07 的分类增量" : build.changes ? "相对 v07 暂无增量" : "未提供增量数据";
    $("accounts").replaceChildren(table(["账号", "状态", "角色"], (data.accounts || []).map(a =>
      [a.account, a.disabled ? "停用" : "启用", (a.names || []).join("、") || "—"])));
    $("characters").replaceChildren();
    if (query) {
      if (!data.characters?.length) $("characters").append(element("p", "未找到匹配的角色。"));
      for (const c of data.characters || []) $("characters").append(character(c));
    }
    current = result.current.values;
    versionSeen = result.current.version;
    $("version").textContent = "· 当前 v" + versionSeen;
    choices = availablePresets(result);
    const active = Object.keys(choices).find(key => sameValues(choices[key], current));
    $("active-rule").textContent = "生效方案 · " + (active ? presets[active] : "自定义") +
      (maintain ? "" : " · 仅维护账号可发布和回退");
    $("preset").replaceChildren();
    for (const [key, name] of [["current", "还原当前参数"], ...Object.keys(choices).map(k => [k, presets[k]]), ["custom", "自定义"]]) {
      const option = element("option", name);
      option.value = key;
      $("preset").append(option);
    }
    $("preset").value = "current";
    $("values").replaceChildren();
    for (const [key, [title, min, ceiling]] of Object.entries(tuning)) {
      const max = !testWorld && ["experience", "gold"].includes(key) ? 4 : ceiling;
      const label = element("label", title + (maintain ? " · " + min + "–" + max : ""));
      const input = element("input");
      Object.assign(input, { type: "number", name: key, min, max, step: 1, value: current[key], readOnly: !maintain });
      label.append(input);
      $("values").append(label);
    }
    describeDraft();
    versions = [];
    history.clear();
    $("rules").replaceChildren(table(["版本", "发布时间", "发布者", "状态"], (data.rules || []).map(r => {
      let state = r.version === result.current.version ? "生效中" : "历史";
      if (state === "历史") state = rollbackBlock(r, build, testWorld) || state;
      if (maintain && state === "历史") {
        versions.push(r.version);
        history.set(r.version, r.data.values);
        state = rowButton("rollback", { version: r.version });
      }
      return ["v" + r.version, at(r.at), r.author, state];
    })));
    $("audit").replaceChildren(table(["时间", "操作者", "权限", "动作", "操作目标", "规则版本", "结果", "请求号"], (data.audit || []).map(a =>
      [at(a.at), a.operator, roles[a.role], actions[a.action], [a.archive || a.account, a.destination].filter(Boolean).join(" → ") || "—", a.version, a.status === "pending" ? "待核对" : a.status === "failure" ? "失败" : "成功", a.request_id])));
    files = [];
    $("backups").replaceChildren();
    if (maintain) {
      files = (result.backups || []).filter(f => !f.invalid).map(f => f.name);
      $("backups").append(table(["备份文件", "字节", "时间", "操作"], (result.backups || []).map(f =>
        f.invalid ? [f.name, "—", "—", "无法验证，已隔离"] : [f.name, f.bytes, at(f.at), rowButton("restore", { backup: f.name })])));
    }
  }
  async function read(message) {
    const query = $("query").value.trim();
    const result = await post("read", { query });
    render(result, query);
    notice(message || "数据更新于 " + new Date().toLocaleTimeString("zh-CN"));
  }
  async function preview(button) {
    const { action, version, backup } = button.dataset;
    const values = readValues();
    let request;
    try {
      request = post("preview", command(role, action, { values, testWorld, rollback: Number(version), versions, backup, files,
        text: $("announcement").value, account: $("account").value, password: $("password").value }));
    } finally {
      $("password").value = "";
    }
    const result = await request;
    if (!result.token || typeof result.summary !== "string") fail("NETWORK");
    $("preview-title").textContent = actions[action];
    $("summary").textContent = result.summary;
    $("diff").replaceChildren();
    if (action === "publish" || action === "rollback") {
      verifyPreview(result, versionSeen, current, action === "publish" ? values : history.get(Number(version)));
      const rows = changes(tuning, result.before_values, result.after_values).filter(row => row[3] !== 0);
      const target = action === "publish" ? "发布草稿" : "采用 v" + version + " 的参数";
      $("diff").append(element("h3", "从 v" + versionSeen + " " + target + "，将新增一个版本"),
        rows.length ? table(["规则", "当前", "确认后", "差值"], rows) : element("p", "所有参数均未改变。"));
    }
    const rows = changes(estimates, result.before, result.after);
    if (rows.length) $("diff").append(element("h3", "预计影响"),
      element("p", "经验、金币和共享掉落按 100 次有效击杀估算。核心基准为每千次 40 枚，合成基准为 80%，最高 100%。实际结果受资格、配方和保底影响。"), table(["项目", "当前", "调整后", "差值"], rows));
    if (action === "restore") $("diff").append(element("p", "仅恢复到隔离库，不覆盖当前世界。"));
    pending = { token: result.token, action };
    $("preview").showModal();
    $("cancel").focus();
  }
  $("login").addEventListener("submit", event => {
    event.preventDefault();
    run(async () => {
      const form = $("login").elements;
      const request = post("login", { name: form.namedItem("name").value.trim(), password: form.namedItem("password").value });
      form.namedItem("password").value = "";
      await request;
      await read();
    });
  });
  $("logout").addEventListener("click", () => run(async () => {
    reset();
    await post("logout", {});
    notice("已退出登录。");
  }));
  $("search").addEventListener("submit", event => {
    event.preventDefault();
    run(() => read());
  });
  $("refresh").addEventListener("click", () => run(() => read()));
  $("workspace").addEventListener("click", event => {
    const button = event.target.closest("button[data-action]");
    if (button && !pending) run(() => preview(button));
  });
  $("cancel").addEventListener("click", clearPreview);
  $("preview").addEventListener("cancel", clearPreview);
  $("confirm").addEventListener("click", () => run(async () => {
    if (!pending || !$("preview").open) return;
    const { token, action } = pending;
    clearPreview();
    const result = await post("confirm", { token });
    if (result.ok !== true) fail("NETWORK");
    if (action === "announce") $("announcement").value = "";
    await read(actions[action] + "成功，数据已更新。");
    $("status").scrollIntoView({ block: "nearest" });
  }));
  window.addEventListener("pagehide", reset);
})();
