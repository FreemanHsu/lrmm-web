# T963 · 正常本人速攻术三级 UI

共同基线 `229595c1`，独立树 `/Users/jun/.codex/worktrees/t963/lrmm-web`，分支 `codex/t963-owner-speed-ui`。本交付仅离线正常 UI 模块及合成测试，待 root 顺序集成与实际正常页验收；不代表实服施放成功。

## 实现范围

`web/self-evasion-ui.js` 在原本人选择控件中明确新增 28 的三个等级，沿 `kind=self_effect` 与 `/api/skill/self-effect`。能力列表上限 24→27；28 精确校验 MP50/60/70、共享 CD15000/20000/25000ms、名义持续240000/360000/480000ms、effect13、target self。正常文案显示速攻术、各级 MP、15/20/25秒共享冷却及4/6/8分钟配置时长，不显示推导攻速、移动速度或效果倒计时。

仅当前完整已学列表中唯一对应技能等级可选，历史28lv3/allocated63不授予新请求许可。28预览及真正调用POST前均须完整、当前本人效果状态；任何技能占用12或13都阻止提交，重复槽、非法结构、部分状态同样拒绝。旧1/2/3/7仍只检查各自槽位，不受新双槽门影响。

28收据额外严格核对应等级成本；confirmed仍须 MP、99 result1、效果开始三证齐全。效果快照独立显示当前状态，不能补成旧ACK；已结束状态不会被迟到确认重开。沿既有请求身份、epoch/stream/map/actor、历史、迟HTTP与一次refresh隔离，不预扣MP、不改移动、不制造效果。取消零POST，pending共享原busy且不能自动重发。

原证：`docs/evidence/t959-owner-speed-contract/report.md`、`source.json`（SHA256 `3e4d947069ea9e366dd2a56ed72ff457a5497c5f733b09e0069c33371fcc3ac0`）；当前配置 `docs/evidence/t961-speed-configuration/profiles.json`（SHA256 `5e69c34a2573b74f4d7895e7950dc46946e3bba7dd458540b004e4721dcb2083`）。新测试直接用这两份独立证据生成期待参数，不从 UI 常量生成期待值。

## 有限验证

2026-12-09，以下命令在本任务树均 exit0：

- `node tests/js/test_owner_speed_ui.js`：15组；三级正常控件/取消/确认body、全27能力、参数漂移、唯一当前等级/MP、任意skill占12/13及发送前新增互斥、非法/不完整effects、冻结预览、共享pending、三证缺一、独立效果状态、迟HTTP、同代恢复、旧代历史、旧族门禁不变。
- `node tests/js/test_self_evasion_ui.js`：既有32组原样通过，包含legacy endpoint及family回归。
- `node tests/js/test_skill_effect_transport.js`：当前stream/epoch/actor效果传输与服务器结束。
- `node tests/js/test_quickbar_ui.js`：快捷键、持久绑定与生命周期既有检查。
- `node tests/js/test_quickbar_integration.js`：既有快捷栏零POST选择及目标族21项。
- `git diff --check`：通过。

所有新收据、世界与 DOM 都是合成输入；未运行 SQL、联网、浏览器、实服或配置/缓存构建，未改主树、公共接线或旧测试。

## root 接线与边界

`web/quickbar-ui.js` 普通skill绑定只检查整数ID与caster0；`web/quickbar-integration.js` 的 `sources()`（基线61行）及本人 `activate()`（基线139行）已通过 `selfEvasionUI.available()` 泛化，无需新增28公共白名单。root负责正常I/F1浏览器验证、backend显式selector/独立verified provider、能力发布、index与测试脚本注册；建议把 `node tests/js/test_owner_speed_ui.js` 加入已有JS入口。

基线没有 `web/skill-effects-ui.js`；实际效果状态经 `web/gameplay-ui.js` 的 `skill_effects` 处理及 `web/live-connection.js` 路由，由 SelfEvasionUI 自身核快照。本任务未另造模块。原表现资源、攻速实测、自然结束、失败/14、覆盖/抵消、保存与Windows均留原T961/T959边界。
