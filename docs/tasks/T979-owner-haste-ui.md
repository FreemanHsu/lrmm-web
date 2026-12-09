# T979 · 29 急行术本人 UI

状态：有限 UI 子交付，待 T978 主审与集成；不代表当前配置已核验、浏览器验收或实服施放完成。

基线 `eb1ea6d1`，分支 `codex/t979-owner-haste-ui`。只变更 `web/self-evasion-ui.js`，新增 `tests/js/test_owner_haste_ui.js` 与本文。

## 有限合同

沿用已有 `SelfEvasionUI` 选择器、预览、取消、确认和 `/api/skill/self-effect` 请求流程。新增 29 最大等级 2、effect 14，完整 family capability 上限由 27 调整为 29。

| 等级 | MP | 配置持续时间 | 共享冷却 |
| --- | --- | --- | --- |
| 1 | 50 | 360000 ms / 6 分钟 | 15000 ms / 15 秒 |
| 2 | 70 | 480000 ms / 8 分钟 | 25000 ms / 25 秒 |

Profile 必须精确满足以上值、effect 14、self 目标和原字段集合。当前已学快照必须完整，29 行必须唯一且等级精确匹配可信 capability。候选、缺失 capability、历史记录均不授信；UI 本身不承担独立当前配置核验。

当前本人效果快照必须完整，效果槽 11 和 14 均空才允许预览和发送；任何技能占用其中一槽都会拒绝，本批不抵消、不覆盖。28 仍只使用 12/13 门槛，1/2/3/7 保持原本单槽行为。

29 收据独立核对精确等级、成本与 effect 14；已确认仍需 MP、success、effect 三证及 raw_result 1。HTTP 单独返回不确认效果，不自动重发。旧 epoch、stream、map、actor、历史收据均继续隔离。效果生效与结束显示只服从服务器状态，6/8 分钟是配置文案，不形成倒计时或本地到期判断。

没有修改移动 budget、坐标、速度或到达状态，也不按 25%/50% 推导移动。原名“急行术”来自已有 catalog，并补同名 fallback。

## 离线验证

在独立工作树运行，日志位于 `var/t979-owner-haste-ui/`，每项文件名为 `<测试文件名>.log`：

| 命令 | 结果 |
| --- | --- |
| `node tests/js/test_owner_haste_ui.js` | 18 组通过 |
| `node tests/js/test_owner_speed_ui.js` | 15 组通过 |
| `node tests/js/test_self_effect_selection.js` | 9 组通过 |
| `node tests/js/test_self_evasion_ui.js` | 32 组通过 |
| `node tests/js/test_quickbar_integration.js` | 通过；验证基线 quickbar，无新增 29 接线声明 |
| `node tests/js/test_self_evasion_presentation.js` | 23 组通过 |
| `node tests/js/test_owner_speed_presentation.js` | 未运行到测试：独立树缺 `var/t967/pack/owner-speed-assets.js`，`MODULE_NOT_FOUND` |
| `git diff --check` | 通过 |

急行术测试覆盖两级正常选择与成本/分钟文案、取消零 POST、重复确认单次 POST、完整 29 profiles、畸形及缺失 capability、候选不授信、当前唯一已学行、精确 MP 边界、11/14 任意占用与发送前复核、28/29 门槛分离、不完整和错误归属效果、预览失效、共享 busy、精确恢复收据、三证不足、HTTP/SSE 顺序、未知结果不重试、同代刷新保留选择且不恢复预览、旧代历史隔离、服务器结束与旧族保持。合成 world 中的移动 budget、速度、坐标及 MP 在完整施放流程后保持未改。

全部测试使用合成 DOM/状态/传输，不连网络，不使用账号。附加速攻表现测试需要独立资源包，未读取或重建共享缓存；该限制随日志交主审，不冒称通过。

## 主集成边界

公共 API/provider/候选分派、当前配置独立核验、quickbar/F1 的 29 分派、Chrome、表现资源和实服由 root 继续。T979 未改这些文件、未操作账号/SQL/配置/服务进程/Chrome/共享缓存，未学习、分配或施放技能。
