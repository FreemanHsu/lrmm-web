# T1690 — 023 root 候选有限独立审查

结论：在所核接线和最终 NAV 小差分内，未发现新的确定阻断。候选仍 `ROOT_REVIEWED=False`；本报告不是实际运行、现场来源、登录或未来成长成功证明。最终 source/pins 闭包与启用归 root 独立核定。

## 根壳及原接口

- `growth_root.py:42` 固定 T1682 原931完整前像，核 released932 与原 attempt929 的 login/manager/zone/zone 完整关闭；不以 cached32,172 代替原75目标164,151。fresh `:215` 先落原候选快照，再认证/adopt/完整 reference.compare_fresh，后接真实 Route023Assets。未重跑历史全部272 proof。
- `:25/:225` 共享600秒/570秒业务窗、4次普通 owner move、至多3轮 summon/attack/recall；无门、恢复或经济权限。只有 growth 尚未初始化时可移；arm/dispatch 都核完整资产和当前双 native geometry，dispatch 才 reserve_move。真实75完整 route proof 后清 pending。未 continue 的记录/移动数仅回退该未发调用；may-send 不回退、不重试。
- `:107` 各 cycle 复用相同私有 reducer module，独立 request_floor；实际 dispatch.before/body 和已收到的真实 HTTP reply/status 一致后才 register。checkpoint 先旧完整 complete，再 MotionLedger/GrowthAssets.from_checkpoint，全部 prefix 与历史健康检查延续。GrowthBudget/MotionLedger/GrowthAssets/run_growth_once 明确 map023；共享时限/攻击预算不因 cycle 重建。
- T1688 公共 motion 已保留原 OwnerPetSession seed：普通75的 C≠T 不再被误作无效，但派生宠 position_valid=False 保持，不改 C/T 或伪造到位。当前真实目标/正常页面、双路径与攻击写门仍必须成功；本次不保证新023 geometry 一定合格。
- 根类未覆盖 close；T1422 close 不调用 asset_gate/safe_events。root prewrite 的认证/正常退出分支在业务 uncertainty/time 门之前，main finally 仍 normalclose；失败可停止业务而不被自己的资产失败挡住正常清理。未决和自动恢复仍按父链 cleanup-only，不授权业务续发。

## 最终 NAV 差分

只修改 safe_events 与 approach_growth 两函数，另添加纯 NAV module 常量/加载。approach_complete 经完整 route asset_gate 后冻结唯一 navigation_boundary，跨所有 checkpoint 不变。safe_events 保留当前 epoch 的完整 request/attack_stopped 到独立 navigation 列表，不按旧边界静默丢掉后续事件；validator 接固定边界、全部 dispatch/proof/HTTP/raw 和 max_moves=4。原其它安全 SSE、原75及全 raw 保留。后边界新 request/attack_stopped、未知业务、缺边界均拒绝，metadata 已落盘。

生产 Standalone 普通72正是 request → 实际 send_motion_action → actor-less attack_stopped（当前源码1129–1150附近）；单成员/显式子集的带 actor 通知不满足本窄证书。NAV 不把通知当独立全资产证明，只绑定已接受完整 route proof。其文件 SHA 已在当前 pins 中精确匹配。本审查没有重跑 NAV 的非空历史导航矩阵。

## 检查与限度

- `check02.log`：6组纯 AST检查通过；原 `check01.log` 失败为本审查器对 `dict(...)` 误用 literal_eval，已保存原脚本，修为仅解析字面量关键词，不执行壳。
- `check-nav01.log`：5组提取纯函数/AST接线检查通过。明确 synthetic 零导航边界，核完整安全事件原样保留、后边界/未知事件拒绝、缺边界拒绝、一次固定边界/max4/全rows参数。不是实际移动、资产完整重放或认证测试。
- T1683 作者8项仅是其原接线替身测试；其 README/check 的“safe_events AST不变”等文字对应 NAV 前稿，不当作最终 NAV 版通过证据。最终 NAV 由此增量单列，旧材料保留。
- 未 import/运行 root envelope、attest/main/prepare/execute；未进行网络、SQL、浏览器、服务或游戏操作。未扩大审查继承认证栈、历史636源归档与全部 proof；source-sha256.json 固定本次实际读取版本。

完成后停止。root 还需实际来源/操作权及最终冻结；未来实体/路径、三轮完整结算和正常退出只能由实际材料证明。
