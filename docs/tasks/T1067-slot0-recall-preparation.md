# T1067 · slot0 正常召回准备组件

2026-12-10，基线 `bf193c1f`，分支 `codex/t1067-slot0-recall-preparation`。仅新增合同指定两份 Python 和本任务单，验证产物在独占 `var/t1067-recall-preparation/`。未改 gateway、正常 UI、公共 helpers、T1066、缓存或服务；无 HTTP、SSH、登录、退出、移动、恢复、凭据或进程操作。候选待 root 独审与集成，**没有实服召回成功声明**。

## 调用与根边界

```python
from npc300_recall_preparation import prepare_slot0_pocket_roster
final = prepare_slot0_pocket_roster(
    page, owned, report, raw_path=raw_path, entry_offset=entry_offset)
```

参数必须是同一个已认证 `OwnedSession`（可为 root subclass）及其 page/report；已有选角请求最后一项必须 slot0/arlen1707。强制 root `recall_preparation_boundary(stage, before, after)` 返回 `True`，阶段为 `fresh`、每笔 `confirm_before`、每笔 `confirmed`。无回调不写。root 保持真正 lease、attempt/context、dispatch 归属、源码绑定与失败 cleanup；组件不创建第二套认证或导航。

fresh 要求普通003、arlen1707/type0/Lv200、完整八宠、完整技能/任务/物品、同 epoch/entry_generation/retry/owner entity、静止完整 motion generation、无战斗或未决业务。读取原 capture 的完整 entry prefix，原66/八67/68/43/4A/46与当前权威逐项核；复用 `preparation_lifecycle` 将原 owner 宠物事件重放至当前完整 `_rows` 及 roster revision，不能用快照伪造生命周期。

当前实际 active 槽排序，仅每槽最多一次（总数≤3）。原本零 active 就返回八口袋快照；不补召历史来源。每笔正常 `#pet-recall-source` 选择、预览取消、核零 POST/零业务计数，再正常重选、核 `window.petUI.validSelection()`、`gate()` 与完整冻结 source，回调通过后唯一 `OwnedSession.write` 确认。API仅 epoch/request_id/active_slot/expected_source；不指定目的槽。

180秒同时约束 bridge 时间与 wall clock；单笔最多等待15秒，无未决重发。每槽在写前 reserve；异常记录 `failed` 并抛给 root。再次用同 report 调用会拒绝，不能清零业务计数或“补做”缺包。组件不负责 logout；正常结束后 root 另作正常退出/新 fresh 入图，不能把新口袋67拼成旧 entry 的初始集合。

## 原包与资产证明

复用现 `PetRecall`、原 `preparation_frames/preparation_lifecycle`、既有有界原 capture parser、完整资产投影。未复制宠物管理状态机。每笔必须唯一53→8E→完整67；每一中间 owner pet BC/BD 也依次交给原生命周期及 PetRecall。最终 public receipt、完整八宠全字段、代次及 roster revision必须与原重放完全相同，非源七只 origin/代次保留，收到未知/伤害/状态/经验/经济包即停。

报告 `send8c` 明示 `raw_captured=false`：原 capture 仅RX，8C证据为正常UI冻结HTTP及唯一gateway发送计数，`payload_hex`来自既有纯编码器，绝不称为捕获TX。重放 sequence是本地顺序，不冒充原gateway `skill_rx_seq`。所有原67的120B/hash、完整前后snapshot、变化分类、实际BC/BD及各收据原包均保留。capture只读、不裁剪。

仅九个历史地址允许库存timer正值、有界单调下降：pocket0/940、3/1411、4/1412、7/1050、8/4225、12/1051，equipment1/9315、3/9001、11/9485；同时核单观察间隔及从fresh起累计elapsed+5，物品其它字段保持。不能将同item不同位置升级成例外。

召回源当前active/resource543、三开放槽、三3709的装备timer，只有实际8E及新完整67核同才能接受正值单调下降（elapsed+5）。其余源equipment duration必须不变。该例外不施于任何已口袋宠；收到新67的目的完整raw成为后续基线，之后原文任何变化均停。支持源variant0/1、equipment_slots0..3；原本死宠不额外排除，但任何新观察到的生命下降停止。

owner、source及非source BC/BD分别保留；owner与非source只允许原包证实的有界HP/MP非下降，其余字段精确；召回源完整BC属性/协同只能由原模型解释，HP/MP下降仍停。没有“所有血蓝都属正常”归一化。始终 `persistence_verified=false`、`active_hpmp_persistence_debt='unresolved'`，不修饰T1052等活动宠跨入图保存债务。

T1052原capture中的46同时间同内容重复来自两个现有捕获入口（一条带 `redactions`，一条不带）。本组件保留两个原件，只接受这一精确重复形态，或一个完整46；其它重复拒绝。原4A未初始化尾字节沿现capture已有脱敏，不重造。

## 有限验证与保留失败

最终命令：

```sh
PYTHONPATH=tests/unit:tests/browser:gateway python3 -B -m unittest test_npc300_recall_preparation test_pet_recall -v
```

**50通过＝组件21＋原纯模型29**。零／一／三active、动态首空0/6/7、完整variant×开放槽、原本死宠、满袋、旧源/错entry/代次、每段缺包/倒序/重复、七只非源与GP/物品/技能/SP/任务/经验变化、真实BC/BD与未证实生命变化、伤害/未知包、九timer与累计边界、口袋543不继承活动例外、取消零POST、根回调前拒绝、未决无下一只且无retry均覆盖。

历史原件仅作离线prefix证据：`docs/evidence/t1052-actual01/report.json.gz` 与 `packets.ndjson.gz`，732完整八宠与entry proof通过；新召回回复与normal-UI adapter均明确合成，没有浏览器或服务器。原正常UI沿既有产品选择/取消/确认代码调用；本任务不把Mock UI检查称为实际浏览器验收。

`unit-first.log`保留初次17项中1失败：测试把variant改为1却未改120B身份，正式源门正确拒绝。修复仅使合成夹具完整raw、projection一致，并扩为完整53/8E/67正向。`unit-second.log`保留17通过，`unit-final.log`保留50通过。首次sandbox拒绝向分派树写入未造成文件内容变化，明确授权的定向提升随后成功；没有因此改主库。早期原46检查拒绝双记录，精确识别上述现有双capture后历史entry通过，未删原证据。

产物包括三个完整离线流程报告与原包（明确synthetic标签），重建脚本 `build_offline_evidence.py`，日志、输入/源码/输出 `size`＋SHA256清单。均在 `var/t1067-recall-preparation/`，不需要私有配置，不运行live模块。清单自身不作递归hash；root交付后应保留整个目录，不在未验收时清理工作树。
