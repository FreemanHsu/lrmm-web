# T1088 · 宠18另一自有活动宠目标 UI

共同基线`ca7b8fd2`，分支`codex/t1088-pet18-other-ui`。已读完整T1087冻结合同及T1085审查。已实现有限UI并离线检查通过，待root集成与正常页面验收；不是实服结论，也不代表完整1707持续目标完成。

## 产品行为

正常I面板`pet-positive-target`增加`other_pet`，具体目标用`pet-positive-other-target`，配套label仅在该模式显示。按明确`other_pet_casters`候选列目标槽/名字/等级，并交叉验证当前完整存活active投影；缺第三能力、旧页缺控件、未知/额外字段、重复或非升序targets、同caster槽均不能授权。目标不必有18 caster profile，不要求目标MP≥16。名称以textContent呈现。

严格冻结target六字段kind/id/entry_generation/generation/resource/level和caster完整身份、profile、位置及casterMP；两宠generation可相同，槽位必不同。任一身份、位置、连接、能力变化取消未发预览，目标被撤回不静默改选另一宠。三方权威静止，Chebyshev距离仅取caster到target且≤8，主人距不替代。目标正常MP变化不失效、不补施法扣费。取消零POST，确认只原端点五顶层字段；pending/unconfirmed全部控件锁定，仍原共享CD和跨目标request_id。

pet_positive_other收据只允许双证result_observed，不接受owner confirmed或effect_observed=true。目标当前效果明确未知，不造倒计时/图标/增益或动画。匹配冻结flight的unconfirmed可在任一宠已被撤除/换代后接收，继续原一次恢复；迟成功不能挂到替换宠。终态、HTTP、旧stream/entry、刷新和历史隔离保持，刷新新实例默认owner。旧owner三证及self双证未降门，quickbar公共策略未改。

HTML只新增该面板控件及局部可收缩标签/select样式，hidden标签规则不被display覆盖；无其他面板改动。窄屏仅结构核验，不冒称实际Chrome布局通过。

## 已运行验证

- `node tests/js/test_pet_positive_other_ui.js`：16组通过。覆盖正常控件/安全名称/取消、明确第三能力、完整目标门、8/9格与主人距离独立、全部六向槽配对、等代际不同槽、冻结失效、双证两序、六字段/类型/双方身份拒绝、替换后迟成功与unconfirmed、全部终态与迟HTTP、一次恢复、共享CD/ID、旧流/epoch/历史与刷新零重放、撤回目标不替换。
- `node tests/js/test_pet_positive_ui.js`：23组通过。
- `node tests/js/test_pet_positive_self_ui.js`：14组通过。
- `node tests/js/test_pet_positive_quickbar.js`：14组通过。
- `node --check web/pet-positive-ui.js`及`git diff --check`：exit0。

日志保存var/t1088，首次全部通过，没有失败报告被覆盖；没有机械重跑全仓库。新增JS基于现真实组件，以合成world/能力/收据和fake DOM操作验证。HTML/CSS结构检查不是浏览器像素验收；本子任务按权限未启动Chrome/HTTP/服务。root仍须正常页/后端接线/真实操作验收，视听/Windows/目标效果收益与保存等另列欠项。

## 归属、产物与SHA256

仅修改web/pet-positive-ui.js、web/index.html、新独占tests/js与本文；未改gateway、world-player、quickbar、公共文档、其他树或共享配置/缓存。无HTTP/SQL/实服/角色/服务或进程操作。独有产物仅var/t1088，归档清理前保留日志及manifest.json。

- `web/pet-positive-ui.js`：`2e2c670f8c233ef9872e4131d5d7e81bc886cd4e2e754cd2d480928202ceed54`
- `web/index.html`：`4bbaba24af21fbc55b87a5790e80e972dc96583f0f532ba6a581a52912ee689b`
- `tests/js/test_pet_positive_other_ui.js`：`0e6e42e58a2f4d94c39a12e1b487f4e5d3e34c46e8092c3f7d5d53b53ef849da`
- `var/t1088/other01.log`：`3e4b3c756187d19ae942f304fb435229d317786ca78c6491747582d8df2880bf`
- `var/t1088/owner01.log`：`7a0e17d0a42dee1e048db88e8f087b22e5f90fb03c0002fb066f8d2653e6dca8`
- `var/t1088/self01.log`：`fa5367f04f4ee4851ff9a0f6b5b2d55caa1abb05282d8b39997739068645c597`
- `var/t1088/quickbar01.log`：`ab5eb540c9225834c58ec817845becda90c92eba9818925cbb632ca06440a80d`
- `var/t1088/regression01.json`：`1d0d703470fcf03e3a1c55575f3c1088d69e3e0c00867f8a3ff5f411c2193e09`

有限实现交付后停止待root验收，不主动新开任务或重演已有owner/self操作。
