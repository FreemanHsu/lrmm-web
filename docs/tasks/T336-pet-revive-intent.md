# T336 — 单只宠物复活请求与双证纯模型

2026-12-07；root分派基线`45c3033`，分支`codex/t336-revive-intent`。只新增本报告、`gateway/pet_revive_intent.py`、`tests/unit/test_pet_revive_intent.py`。交付是后续可玩复活入口的中间依赖，待root主审与生产接线；不是功能完成或实服消费验收。

按用户最新推进方向，复用既有原版证据、生命周期和真实脱敏67，不重启已验研究或实服实验。未联网、登录、读取凭据、SQL、操纵进程、改缓存、实际发送9F或消费资产。精确费用由T335另行闭合，本模型不计算pow、不读本机数学库、不接受客户端报价可信标志。

## 已批准的小合同

```python
PetReviveIntent(
    request_id, pocket_slot, lifecycle,
    expected_source=..., service=..., expected_service=...,
    fee=..., gold=..., sequence=...,
)
intent.payload
intent.public()
intent.observe(body, before, after, epoch, sequence,
               gold_before=..., gold_after=...)
intent.finish_unconfirmed()
```

- `lifecycle`/`before`/`after`必须为真实`PetLifecycle`实例，不能传快照字典或子类替代已应用状态。
- `expected_source`是`snapshot()['records']['1:<slot>']`完整`{generation, projection}`，不只hash、槽或浏览器旧预览。严格递归类型相等，bool不等于int；额外、缺失或变更字段均拒绝。HTTP的`world.pets`行转接与全世界一致性由适配器完成。
- 当前源须storage1、variant严格1、`stats_current=True`、level严格u16、开放装备槽严格0..3，无retired。不要求HP0；满HP仍可准备。不增加`provenance=packet`或`revision=0`限制，以当前完整投影为准，不误用origin中的历史variant。当前合法转换产生`stats_current=False`，该不完整派生源不能报价；不是把所有派生源一概拒绝。
- 当前公开合法生命周期中，口袋派生仅有8E（属性屏障false）与A4（variant0），BC/BD/6E只作用active或已归属retired，尚无可由公开消息链得到的“口袋派生variant1且属性完整”正例。准入不人为禁止该形状，但测试不调用私有方法造出不存在的收包链；已覆盖真实满HP variant1与合法8E不完整源拒绝。
- `service`与`expected_service`是现有`PetReviveService.service`的完整七字段：`service='pet_revive', npc, mode=0, tax_ratio_raw, resource, request_id, revision`，严格类型、精确键集且全等。NPC0..63、税0..255、resource1..65535、revision1..safe_integer；本地revision/request_id用于前像绑定，不是线上事务ID。
- `fee`和`gold`是适配器已经核实且冻结的u32费用/余额前像，要求fee<=gold。报价可信性、当前等级与税的绑定由调用方承担；不从HTTP接受任意fee，不用`verified=true`绕过证据。零费是允许的数值域，不意味着存在免费实服许可。
- `sequence`为发送前RX floor，严格非负safe_integer且不早于当前lifecycle.last_sequence。epoch同样严格非负safe_integer。请求ID使用既有1..80位ASCII字母数字/下划线/连字符格式。
- `payload`是既有`revive_one_request`编码的不可变`9F npc tax pocket`，读取payload不是授权或发送。`public()`深拷贝返回`kind='pet_revive'`、请求ID、epoch、口袋槽、源generation、NPC/resource/tax、service_request_id/service_revision、fee和gold_before；不输出伪造的扣款后余额或宠物记录。

## 观察与终态

调用方须在唯一资产操作窗口内，向同一个实例交付所有当前BE和每个成功应用的主人宠物生命周期事件；before/after为应用前后真实版本。BE必须提供未改变的lifecycle及真实金币前后值，严格5B解析复用`shop.gold_update`。宠物消息在副本上复演既有`PetLifecycle.apply`，完整后态必须相等；不再实现A4字段归约。

确认只接受实际BE后实际A4，A4必须指向冻结源槽，且BE前、BE后至A4前完整源记录/generation不变。生命周期观察缺口即使无关槽的新67后来被隐藏，也不可由可疑后态修复。接收序号允许跨过其他包族，不能跳过生命周期修订；同字节67重新出现是新generation并冲突。

|观察|结果|
|---|---|
|fee>0，尚未扣款的初始余额BE|继续pending，不当拒绝或成功|
|BE精确等于gold_before-fee|仅记金币证据，仍pending|
|已观察预期余额后重复同值BE|维持证据，不累计扣款|
|fee0、实际收到等值BE|可以建立BE证据，仍须后续A4|
|没有BE，单独A4或A4先到|conflict，不倒填成功|
|BE已匹配，冻结源的实际A4|confirmed|
|其他宠物A4、源替换/移除、跳过生命周期观察|conflict|
|意外余额、已扣款后回到初始余额、金币前像不连续|conflict|
|匹配或不匹配槽的90|不是复活拒绝，单独不确认|
|静默、仅BE、发送/断线/超时不明|调用finish_unconfirmed，锁存unconfirmed|
|旧epoch或已消费接收序号|解析前忽略，不累计证据|
|新鲜畸形输入或无法复演的before/after|ValueError，零证据提交；调用方恢复|

终态只可能confirmed/conflict/unconfirmed，全部锁存，无rejected路径。相同实际BE消息的不同接收事件按绝对余额处理，不按body去重；相同接收序号才是重复投影。新鲜重复A4仍由原生命周期因当前variant0拒绝，不放宽成合法ACK。终态之后模型不再评价新包，调用方仍须独立更新真实资产并处理生命周期错误，不能因为收据已confirmed忽略后续异常。

## 必须由生产适配器补齐的责任

1. 真实type4 NPC、当前实体对象/资源/坐标、权威16格距离、当前9C来源与税、完整入图/角色状态/金币屏障、连接client/world/zone/entry_generation归属。
2. 同一共享资产锁/请求ID空间/256不淘汰限制，提交与取得连接写锁后再次核完整源、服务、精确报价和余额；同ID不得构造新实例重发。纯模型不持跨请求注册表。
3. 唯一发送9F及有界等待；关闭服务不取消已发送消费。服务/NPC失效、非BE金币变化、不可归属6E等事件应锁存未确认并只恢复自己的上下文，不能静默漏掉后再补成功。
4. 所有BE及主人生命周期事件的真实前后状态传递。若只是值相同的错误本地前像，纯值模型没有能力证明它来自哪个网络事件；适配器须保有接收上下文，不能造序号或补帧。
5. 保留权威资产投影，未知只重同步；不退款、不回滚、不重发、不把新epoch全量快照当旧操作ACK。确认只描述隔离窗口的可见后置条件，不证明永久serial、因果事务ID或存档持久化。

## 复用证据与离线样本

- T206已证9F三u8、NPC类型4/距离<=16、源variant1且无HP0前置、BE先A4、状态0/HPMP恢复max。T215已完成A4生命周期，fresh重复拒绝/旧seq忽略，以及origin/generation保留。本任务没有重新研究二进制或修改这些实现。
- T258已证费用算术结构但没有目标环境精确费。本模块不把其条件模型包装成报价；费用输入仅由后续可信调用方冻结。
- BE同值前像、扣款后重复余额与回退冲突复用现有`BuyOne806.observe_gold`语义。BE为绝对余额且无事务身份。
- 测试直接只读`tests/fixtures/t287-pet-pocket-move/starter-records.json`，固定SHA256 `b265c024de3b66c9ea844c9e6926876bbaf90fc04ccb71a48566e8ae368a60b9`。该归档来自T266-03真实历史六个67，source报告SHA `38f8b237a83566b4464a680aaae0ab9b12a1e2522dc9460e5e9d68a8397ab1e6`，不是当前实时状态。
- BE/A4、fee1024/gold5000及边界值全部明确合成离线输入；改HP/地址/状态/装备槽的记录变体也显式标注synthetic。未把fixture的真实67与合成BE/A4串成实服交易证据。

## 实际检查

`python3 -B -m unittest discover -s tests/unit -p test_pet_revive_intent.py -q`：25 tests通过。

`PYTHONPATH=tests/unit python3 -B -m unittest test_pet_revive_intent test_pet_revive test_pet_revive_service test_pet_revive_update test_pet_lifecycle test_pet_summon test_pet_recall test_shop_purchase -q`：176 tests / 0.318s通过。含新模型、现有codec/只读service/A4、生命周期、召唤/收回及BE经济前例；没有重跑全仓、浏览器或任何实服操作。

测试覆盖完整9F字段域及bool/float/string拒绝、完整服务及源前像、六个真实variant1满HP候选、0..3装备槽、费用/余额u32边界、零费必须BE、BE→A4顺序、只有一证/静默、重复BE与fresh重复A4、旧epoch/旧seq、同字节新generation、源更换/移除/其他宠A4、隐藏revision缺口、实际金币不符、畸形输入原子性、非法/伪造前后态、余下五宠及原始origin全等、不造67/退款、终态不倒填。

源码没有生产API/HTTP/UI接入；没有验证真实报价、实际9F拒绝/消费、真实BE/A4归属、网络中断切点、客户端窗口行为、保存或重登一致性。此次有限交付不能替代后续玩家可操作入口、服务器结果及异常恢复完整闭环。
