# T291 — 宠物口袋纯确认与 API 独立有限审查

2026-12-07，root 指定主库基线 `aea48d7`、T287 `362adb6`。本轮没有调用 Git；实际读取文件 SHA256 保存在 `var/t291-review-evidence.json`，以此描述审查字节，不将父任务基线声明冒充本轮 Git 核验。

结论：本次有限审查没有找到可复现的生产缺陷，未提出生产修复。新增独立定向回归 `tests/unit/test_pet_pocket_move_review.py` 共9项通过；不重复 root 已跑的82项相邻套件，不将离线通过解释为实服操作或保存证明。

## 静态审查

已读 CURRENT、CONTRACTS 末尾 T287/T289、T287/T289 任务记录、纯确认器、move/recall/summon session、共享 recall 确认器、owner session、Standalone 实际 owner hook/路由及相关现有测试。未发现适用 AGENTS。

- 失败归因：空目标要求源91后目标完整67；交换要求源完整旧目标后目标完整旧源。源/目标原118个非地址字节全部参与匹配。失败枚举原槽67不能作为空移首证；可区分交换的原源刷新不等于旧目标。90不被移动解释为明确拒绝。
- 可区分性：`_distinguishing_bytes` 排除自身时效92..99及三装备duration104..107、110..113、116..119；仅地址或这些字段不同的双方拒绝构造。实际成功比较仍包含时效，所以合法时效变化可能保守conflict，不能解释成服务器拒绝。
- origin/current：准备仅接受真实PetLifecycle中packet/revision0/stats_current及origin/current地址一致的口袋投影。8E派生口袋的旧active origin不能冒充当前完整67；收到新完整67后才重建支持域。
- 连续性：纯模块精确重放body验证完整after，并要求before等于上次完整post；不是只对两槽作后置比较。Standalone hook在真实owner归约替换lifecycle后同步调用观察器；move session额外保存完整observed_snapshot，漏观察直接unconfirmed并恢复。
- 共享与写前核验：move复用既有pet_summon_pending/requests与request_lock；跨kind同ID意图不相等即拒绝。Connection锁中的guard重复核ready、其它共享操作及完整lifecycle snapshot/world全部宠物rows，不只检查源hash。
- 上下文与发送：操作捕获epoch/client/world/zone/entry_generation/owner_pet_context，终态不被迟到drain异常降级；旧上下文只能结束私有收据，不向新world发布或关闭新transport。未知结果没有重发分支。恢复后owner context失效，旧ID必须拒绝；私有unconfirmed收据仍保留，不能为返回缓存而放宽门禁。

## 新增定向回归

|测试|本轮实际验证|
|---|---|
|API仅时效不同交换|自身两字段与装备三字段，共5组；请求全部拒绝且零发送/零收据|
|派生origin/current|真实53→8E生成派生口袋；作为源或目标均拒绝；完整新67后可准备|
|写锁等待|目标新67、源world行漂移、目标world行漂移、无关world行漂移、绕过hook占用/清空隐藏周期共5组；均unconfirmed且零write|
|真实owner连续观察|源91与目标67间穿插无关67及90，仍可确认，证明并非一律拒绝穿插事件|
|缺失观察|首证后绕过hook占用/清空恢复原槽表；后续真实目标67仍只unconfirmed，权威目标记录保留|
|迟到发送异常|drain中双证确认后抛OSError；结果保持confirmed，不恢复、不另设timer|
|旧上下文回调|epoch/world/zone/entry_generation/owner_context五坐标×error/timer，共10组；旧收据unconfirmed，新world/events不改且不abort|
|反向共享ID与锁|先recall，同IDmove及新IDmove均拒绝，只有原recall一次发送|
|部分确认超时|首91后超时，后到67不补confirmed；恢复后旧ID拒绝，总发送仍1|

执行：

```sh
PYTHONPATH=tests/unit .venv/bin/python -B -m unittest test_pet_pocket_move_review -v
```

结果9项、0失败、0错误、0skip，unittest报告0.147秒。测试仅借用既有setup/helpers，不继承或重新执行原套件。所有输入为明确合成记录，真实Standalone/Connection配mock writer，临时fixture目录固定在`var/t291-*`并由fixture清理；没有连接游戏服务。新测试内存compile及行尾空白检查通过。

首次运行有2个新测试harness错误：嵌套TemporaryDirectory patch捕获了已patch的lambda，不接受prefix参数。已在新测试内固定引用原factory；与生产实现无关，没有改生产代码迎合测试。

## 边界与交付

本轮只新增上述测试、本文和`var/t291-review-evidence.json`。未改生产、公共docs、Git、凭据、进程、共享cache或旧目录；没有实服HTTP、SQL、console或真实83。

真实服务器时效配置、不同自然变化是否会保守冲突、真实正常/拒绝/中断回复、重登保存仍未验证。67缺少事务ID和永久serial，本审查只接受T287明确的严格有限归因域，不声称协议获得了更强身份保证。无生产失败回归可交；root如需扩大范围应另行调度。本任务完成后停写，待root验收。

root复验：读完整独立用例与生产回调路径，9项独立重跑通过（0.151秒）。发现测试原先依赖仓库var目录已存在，补mkdir以支持干净副本；未改生产语义或断言。后续默认检查包含该修正。
