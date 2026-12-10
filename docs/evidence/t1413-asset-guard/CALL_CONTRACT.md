# T1413 调用契约（纯函数，不发送）

模块 `var/t1413/asset_guard.py`。需要正常仓库现有pure模型/测试helper依赖；导入不执行main、认证或网络。ROOT由本文件位置定位，仅写root报告由调用者负责。

## root固定职责

实际slot0/arlen1707/type0/Lv200/057；当前有效鉴权与全部空锁/无战斗/当前party原地；独占权、每阶段预算、原14stats与完整候选留证、正常close。543三只必须由已审845完整原身份→W0 fresh唯一映射锁定原袋0那只，不以资源号第一只替代；2035/2034同样冻结。root必须在每次arm与dispatch重核expected_source、真实空target/首空袋、单次request_id和≤3次已证顺序。纯helper只核传入操作自身，不持有跨调用动作预算，也不授权下一阶段。

`rows`为当前entry从首66之前开始至本次after之后读取的完整、有界、原顺序RX行，字段epoch/received_ms/data；函数按真实snapshot时钟截断。不要去重实际包，不把稍后包移到before，不拼造67。基线保存原JSON，函数内部独立copy。

## 初始/收回前完整entry

`entry_proof(state, rows) -> evidence`

仅新fresh零业务，精确64/69计数；最多7空heartbeat且与实际66→snapshot时间界一致。原66身份/全owner经BC03/BD03、八67/当前lifecycle、唯一68、43/44/4A/46、完整空owner效果必须核同。保留首66前活动BC/BD到返回early_active_packets；它们不冒充PetLifecycle中已存在的身份。不能在已经召唤后的状态调用此函数当新fresh。

## 同entry逐步/取消/等待

`validate_step(before, after, rows, *, body=None, baseline=None) -> evidence`

- body=None：只读观察/取消；所有业务send不增。真实活动BC/BD只允许非目标HPMP单调及全部非vital/synergy保持。空心跳按既有T1385规则单独有界，不计业务。
- body为真实完整派发请求（含request_id），召唤字段正好epoch/request_id/active_slot/pocket_slot/expected_source/expected_target=None；收回只有epoch/request_id/active_slot/expected_source。root另核请求日志是唯一正常UI操作。
- baseline为本web阶段原完整fresh，建议每次显式传；同epoch/entry/retry，baseline≤before≤after≤baseline+180s。不能用上个阶段/W1作为W2同entry基线。若省略仅before起点更严，不默扩时间。
- `evidence['receipt']`是**positive_lifecycle的完整proof对象**，其内`['receipt']`才是公共operation；不是直接operation。未知/拒绝抛AssertionError且不会许可继续。
- 所有8宠实际reducer结果逐字段核after；只选中来源转换容许实际派生stats。非目标origin/generation/身份/XP/装备及非vital/synergy严格，真实包也不能授权额外变化。源HP下降拒绝；源MP下降仅已审召回BC在53前、同generation/epoch、三种已知装备配置和min(current,newmax)精确clamp。没有旧712阈值。
- 同entry inventory（含全部duration）严格不变；本阶段没有允许刷新68或物品动作。源转换三3709 duration仅真实8F/8E/67、正值单调、baseline到after≤180s+5。非源装备计时变化不自动归因。每条实际owner BC03/BD03通过owner_packets，非vital/free/budget/cell等全字段严格；45/效果变化、其它资产包均停。

## native后W1→W2跨entry

`compare_entries(W1, W2, W1_rows, W2_rows, *, intervals) -> evidence`

W1是原网页召唤后最后完整已核状态，W2是native正常退出后网页新fresh，root必须先独立核native身份/双EOF/全日志与账号归属（此函数不代替该门）。W2完整entry先过上面entry_proof。W1用真实preparation_lifecycle重建；同三active槽0/1/2+五口袋，不允许在两者之间召回/重新召唤替代源。

intervals是root审过的2..4个实际UTC在线包络，每项仅start/end/source；**首项必须覆盖W1来源原68时刻至W1实际退出**，后面分别覆盖原Windows A、B实际在线与最后网页fresh，正常离线间隙不得计入type1在线包络，不得把A至W2整个墙钟填成在线区间。root须以每阶段真实UTC与同host单调锚核定；本函数不读取现场clock/lease。wall≤901（900秒合同+原量化1秒），online≤904（最多4区间各原量化1秒）。用已有interval_budget/compare_inventory，type2墙钟，type1装备在线包络；九timer完整身份/原68缓存值匹配，过期/增加/其它字段/缺包均拒绝。不改变原输入时间。

三个活动宠仅HP/MP跨entry差异作为**未解决观察**单列，保留前后全14stats/origin和完整new67；current其它stats/max/synergy/budget/身份/XP/装备字段严格，真实新67不授权额外变化。三3709按实际受限在线时界下降可解释。五口袋完整decoded与raw保持，跨entry仅96..99 packet-local；活动origin可能仍是召唤前口袋地址，按真实current转换与new67绑定，原stats/synergy/时效字节只在已严格核真实投影与现字段后比较，不改origin。

owner除真实新entity外仍全字段严格（包括HPMP、budget、cell）。当前W1主人已满，不能以“自然回复”允许没有native原owner包的变化。若该门实际拒绝，保留候选止步root审，不在本函数加跨entry生命容差。完整inventory/GP/装备/六201/技能/SP/quests/44/XP均保持；owner效果两端都由完整原entry与空效果门约束。

返回值始终`vital_rollback_resolved=False`；它既不是保存证明，也不意味着native中间没有净零变化。W0历史845长离线另用已审compare_fresh，不能将这里≤900秒限定替代长离线算法。

## T1414窄复用

`_duration(old,new,seconds,evidence)`只核已相同身份/槽/items后的时效变化，秒数必须真实int/float有限0..905。三3709正值单调差额<=seconds，原样append观察。调用者先核native67全身份/非动态字段；此函数不核root时钟和身份，无变化时早return，不能独立当完整宠物证明。固定AST指纹见SHA清单/REVIEW。
