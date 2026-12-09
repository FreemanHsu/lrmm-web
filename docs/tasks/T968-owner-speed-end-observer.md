# T968 · 28速攻术本人自然结束只读观察

基线 `0ab15d0a`；独立分支 `codex/t968-speed-end-observer`。仅扩展既有 `tests/browser/observe_owned_session.py`，增加显式 `--owner-speed-end`；原默认和 `--resync` 的 `main` 保持 AST 原样。只拥有该观察器、本任务文档和 `tests/unit/test_owner_speed_end_observer.py`。

已读 T961/T964/T967、`docs/evidence/t964-speed-actual01/root-review.json` 以及 `t964-speed-observe01` 的根审、完整 fresh597 归档状态和原非认证捕获。首次28lv3已在595唯一施放；597/598新66保留28:13，offline599。不再施放28，也不重放9/10、学习、攻击、移动、恢复或其它业务。

## root 执行入口

```sh
python3 -B tests/browser/observe_owned_session.py --owner-speed-end --execute --slot 0 --gateway-pid <当次root核实PID> --output var/t968/actual01
```

仅slot0/arlen1707；禁止与 `--resync` 混用。输出必须为本checkout `var/t968/` 下全新直接子目录。PID是root当次操作权声明，不替代root核实进程加载代码、共享缓存和账号独占权。子任务没有网络、Chrome、账号、SQL或配置权限，未执行此入口。

复用 `OwnedSession` 正常登录/选人/退出、精确单次请求拦截和正常关闭。只允许login、characters/select、logout三个POST；复用T964发送预算，每个观察状态zone仅允许入口100/105各一次及不回退的空心跳。源代码哈希、epoch、本人实体、完整map003、20技能中唯一28lv3/allocated63、原profile、8宠结构和四个静止演员位置/代次持续核对；攻击、移动、目标、技能operation变化、其它write、换代或源变化即停止并正常关闭。

完整前置复用T964 `speed_scope`，资产投影复用 `_assets`，从不将28传入仅支持9/10的经济checker。fresh完整效果状态必须与进入前capture offset之后、当前epoch的唯一真实66本人/地图/效果一致。若fresh无28:13 active，明确 `not_observable`，不等待、不施法补条件，正常退出。

active后最多600秒，每秒只读状态并保留完整快照及独立 `*-assets.json`；资产记录标明fresh前像和上一观察标签，所有owner/pet vitals及完整保护资产均待root复核，不规范化宠HP/MP下降，也不声称宠HPMP保存通过。根审可按前像和时效边界另行比较保护资产，无新增大资产checker。

只有进入offset后、同epoch、kind3/当前本人、skill28/effect13/action1的真实45，且当前完整效果13无28并有known_absent13，才记为 `observed_natural_end`。其它实体或epoch不能作证；当前本人其它45动作或效果拒绝。原45早于状态读到时等待下一次服务器状态，绝不本地清效果。超时标 `unobserved`，正常退出，不补施法/恢复。两个未观察状态返回0仅表示有限流程正常完成，绝不表示自然结束已通过。

正常页面只读检查 `window.ownerSpeedPresentation.current` 为空，既有同连接零cast及HTTP/zone预算共同约束不补播原750ms一次性表现；没有硬刷新要求。每次检查的presentation值留在report。正常结束不证明精确480000ms，因为fresh剩余时间未知。

所有退出路径保存完整已观察状态、失败时当前状态和从入口offset起的原非认证capture字节及SHA256。结束/超时/无active均正常logout；已发但未验证logout不重试。`failed`、capture缺失、源变化、浏览器守卫错误或不完整关闭均返回非0。

## 有限离线验证

```sh
PYTHONPATH=tests/unit python3 -B -m unittest -v test_owner_speed_end_observer test_owner_speed_live_driver test_self_effect_family_live_driver
```

新增10项覆盖错误slot/模式/output/PID、缺active与真实66一致性、完整结构、45错误实体/技能/effect/action、入口offset/epoch/receive过滤、换代/移动/攻击/发送预算、超时不清状态、不补施法、源/表现守卫、完整前像与待审vitals，以及原main AST不变。夹具来自归档597，用于离线合成变更，绝不授权实服。

上述新旧回归38/38通过，日志 `var/t968/offline-tests-final.log`；首轮新增10/10通过，日志 `var/t968/offline-tests-first.log`。`git diff --check`通过。

本交付待root审查。自然45结束、完整保护资产根审、正常页面实际无补播、宠HPMP保存与精确持续时间均不由这些离线测试宣称通过。

root集成调整：1秒轮询仍保留每份完整前像，但每个观察写独立`observe_NNN-state.json.gz`并在report列SHA/索引；不把累计完整world每秒重复写入report，避免长观察的二次增长写入。fresh/failed_current继续原完整steps；资产投影仍逐份保留。离线圆回核状态内容与索引，不改变实服动作或验收边界。
