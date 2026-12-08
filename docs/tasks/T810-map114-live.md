# T810 · 复用113驱动的114有限真实流程（待root执行）

2026-12-09，分派主库基线 `d14fbc6`。只修改 `tests/browser/test_map113_live.py` 和本记录；无提交/工作树，无实服/API/SQL/Chrome/进程/网络/配置/缓存操作。复用CURRENT/CONTRACTS、T799完整流程及已验修正、T803原资源/gate证据，不重做112或全图研究。已读共享 `live_owned_session`、地图离线入口 `test_map113_offline` 及其 `test_map003_offline` helper。

## 有限交付

同一驱动新增 `--map114`，参数化 `MODES` 的起点、gate、目标/返回图、内侧目标方向、预算、source集合和输出前缀。原不带参数的113模式保持112/111起点、112→111→113→111、80 moves/900秒、原四内侧目标、t799输出及observed_map113状态；历史证据不修改。

114模式只接受新登录完整快照中的111或113，不把历史111/[173,26]或离线preview当本轮位置。111沿原attr151进入113；113走原attr152，bbox x226..229/y57..65，经真实B0/B1及新66进入114；114内侧从当次新66坐标选最多四个东向候选之一，执行一次普通整队内侧移动流程。之后正常刷新零POST，同epoch/transport/写计数不变；唯一显式resync只64/69且新66仍114；从实际恢复位置经114 attr101 x25..28/y198..206返回113，完整最终资产和正常退出。

目的layer bbox仅作新66落点核验范围（114 x29..33/y196..204；返回113 x216..225/y58..65），坐标始终来自真实新66并与原包解码相等，不设定/推导出生点。每次目标gate必须metadata和bounds都匹配，114 bbox内缺失的那个属性格不会因矩形范围被当成门。

114最多120 move/1500秒，分段上限111接近40、113横穿64、内侧4、返回12；原每段最多8步/原native路线界限不变。加长总预算只覆盖113南端至东北出口的普通路径，不增加失败重发或其它业务。出现非目标切图、未知结果、资产变化、无法安全规划或预算耗尽均停止并正常退出；不会自动走112或另找业务路径。

T799已通过的owner75/pet76校验、当前代际/request_id/target、完整资产投影及HP/MP/时效差异规则、NPC碰撞revision变化时等待原整队目标且不重发全部复用。`PLAN`、`party_motion`、`assets`、`protected`、`box`、`digest`的AST/字面量与修改前相同。普通/resync/返回全部走同一个Flow，不复制驱动或验证基架。

source摘要追加T803证据与114五文件；默认113 source范围不变。114输出必须为不存在的 `var/t810-map114-actual*`，保留完整source SHA、源码提交、快照/完整资产、截图及本轮原捕获增量和SHA。成功终态只写 `observed_map114_roundtrip_requires_asset_review`，仍需root原包/截图/资产审查，不表示整个114已完整验收。

## root执行命令

先冻结源码/资源，确认独占租约、实际gateway PID、网关offline及既有transition-packets捕获；摘要必须在所有公共修改结束后重算。113旧命令不变；新模式摘要与执行均加 `--map114`：

```sh
.venv/bin/python -B tests/browser/test_map113_live.py --map114 --digest
.venv/bin/python -B tests/browser/test_map113_live.py --map114 --execute \
  --gateway-pid <root核实的PID> --source-digest <上述冻结摘要> \
  --output var/t810-map114-actual01
```

失败报告不可覆盖或改成功；修订后新输出目录。root复用T799验证思路，按实际目标图/状态名调整现有验证器，检查完整原75/66及transition、整队反馈、刷新/resync零重发、所有资产差异和正常offline。里程碑清理前归档必要报告、截图、原捕获和可复现source材料；本任务无独立工作树要清理。

## 已执行离线检查

- Python AST/import和两个模式的`--digest`纯计算通过。两模式起点/预算/source范围及T803两向属性bbox/目标layer精确一致。
- 与修改前AST比较，五个资产/运动纯函数和PLAN字面量保持一致；只读T799 actual03的21个完整连接快照，默认 `current()` 均通过。这是历史回归输入，不是本轮前像或新实服结果。
- Node只在内存使用现有 `Navigation/planPartyMove` 与当前113/114导出网格，五项通过：113往114首段/114返回113首段各四角色安全规划；两侧错误gate范围各拒绝；114静态layer内样本[31,200]向[37,200]普通内侧四角色规划。样本坐标是离线检查输入，未发送意图、不伪造服务器成功，不证明整条实际动态路径。
- `git diff --check`通过。当前共享manifest/其它生产文件由root及其它任务修改中，离线摘要不作为root最终冻结值。

未验：实际113横穿/动态实体和114整队切图、真实普通移动/刷新/恢复/返回及资产结果、114战斗/NPC/特殊机制、Windows外观/动画、拒绝/长时/SQL耐久。有限驱动已交付后停止，root自行验审和执行。

root actual01（4b60483）已保留失败：111→113后完成21次普通整队移动，最后目标180,109的75/76与全资产核对通过；下一规划抛Playwright Error，未发新移动，432正常offline。附近383移至182,106，固定4格避怪mask可能覆盖当前起点，T818正离线复现，不先认定产品缺陷。实际114尚未进入。报告、原包单独归档，不改旧报告成功。

T818离线已证原PLAN私有避怪mask覆盖当前已占位格；root只接已占位local前缀的单调离开，终点及reported仍四格避让，不更改原碰撞/预算/资产门禁，四反例通过。接下来使用新输出actual02与fresh113起点继续，actual01仍failed。

actual02（5374f10）4次移动到113/[210,90]后因reported历史起点203,90被当前怪物381/206,89的私有4格遮罩覆盖，240候选均被测试器拒绝；434正常下线、245源/6在线资产根核保持。T818再次离线证明该条件不是原版碰撞，root移除测试器人为怪物半径及逃离特例，统一复用原flags/metadata/gate和生产整队native路径；原双路径长度/代际/请求确认/HP与全部资产门禁不变，未新增自动战斗或任何资产写。actual03另用fresh位置继续，原两failed保留。
