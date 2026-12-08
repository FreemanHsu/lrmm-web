# T696 · 自用持续效果族正常技能控件

基线 `7034acb`，隔离树 `/Users/jun/.codex/worktrees/t696/lrmm-web`，分支 `codex/t696-self-effect-ui`。有限离线前端交付；独占修改 `web/self-evasion-ui.js`、`web/index.html` 既有技能控件、原专项及本任务/证据。未改 world-player、live-connection、其它UI、standalone、配置、共享缓存、CURRENT、FEATURES 或 CONTRACTS；未联网、登录、SQL、Chrome或操作运行进程。

## 玩家流程与支持边界

正常 I 面板原回避区扩为“自用持续效果”，新增 `self-evasion-choice` 下拉，保留原 select/cast/cancel/status IDs 和 `SelfEvasionUI` 生命周期。只列出可信能力与完整已学技能的精确等级交集；角色同 skill 重复、不完整技能、缺能力都不提供候选。名称读取现有 `SkillCatalog`，不引入其它版本名称。选择技能可预览当前 MP、精确消耗、预计 MP、配置共享冷却/持续时间和当前同槽效果，再明确确认施放；切换候选或取消均不发请求。原 I 快捷键仍由 `SkillPanel` 管理，下拉/输入及 IME 不抢键。

新能力白名单 skill1/2/3/7，等级上限7/7/5/5，effect1/2/3/5。费用和时长来自经过 root 核对的能力，不在网页复制费用表或使用公式。完整当前角色效果且同槽无任何 skill 才开放新入口；已有同槽效果明确提示“本次暂不支持覆盖”，这是保守支持范围，不代表原版禁止刷新。共享冷却仅显示配置时长并说明服务器判定，不显示虚构剩余冷却；效果结束只跟随权威状态，不按配置时长本地删效果。

## root接线点

- snapshot 顶层 `self_effect_capabilities={profiles:[{skill,level,target:'self',mp_cost,effect,cooldown_ms,duration_ms}]}`。字段存在但空、畸形或重复时关闭新能力；只有字段缺失才兼容旧 `evasion_capability`，不借旧入口绕过新范围。
- 新 POST `/api/skill/self-effect` 精确 `{epoch,request_id,expected:{skill,level,mp}}`；旧模式继续 `/api/skill/self-evasion`，不附传 profile、target 或费用。root负责可信 provider、API和所有共享 beforePost/资产锁；原 `selfEvasionGate()` 继续由root提供。
- 新 `kind=self_effect` 与旧 `kind=self_evasion` 同走 `skill_operation` SSE/snapshot/history。receipt结构与三证验证保留；当前请求额外精确匹配 kind/skill/level/mp/cost/effect。恢复收据可独立于当前能力显示历史，不把未知收据补成成功。
- 原 sync/event/clear/paint/busy 接口不变，无新增 world-player 接口。旧请求隔离、终态锁存、一次 refresh、同epoch恢复锁和 prior_session只读语义保留。HTTP不确认成功，不乐观扣MP，不回放施放；只有MP、施放回复与效果开始三证和 raw_result1 才接受 confirmed。效果状态与收据相互独立。

## 离线验证

`node tests/js/test_self_evasion_ui.js` 32组通过：原22组全部保留；新增10组覆盖精确等级/目录名称、非均匀费用读取、候选切换取消、24个白名单等级的路由、能力畸形无降级、完整效果/空槽边界、动态预览失效、精确请求三证、迟到HTTP/SSE、未决只读恢复、跨epoch/流/地图/角色隔离及历史。24等级测试使用合成能力，证明前端路由边界，**不证明24个原配置或实际施放已验**。

相邻 `test_skill_ui.js`（原I快捷键、输入/IME隔离）、`test_skill_effect_transport.js`、`test_self_evasion_presentation.js`（19组）通过。`git diff --check`通过。证据摘要见 `docs/evidence/t696-self-effect-ui-offline.json`。未运行全仓默认或浏览器，不将DOM桩称作视觉验收。

## 留待root集成验收

当前配置提供、共享锁/API接线后正常I面板布局和实际点击、真实新族三证及效果时序、实际冷却/拒绝/随机结果、恢复/保存、其它视觉音效仍未在本任务验证。旧presentation仍只支持原固定回避profile，本任务没有给新技能假造动画/音效或战斗收益。有限任务交付后停工，由root集成验收并按里程碑规则清理本树/分支。没有仅存var的必要成果。
