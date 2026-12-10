# T1148 · 首次正常脱下资产守卫

交付只在既有t1145树的var/t1148；不改主库、公共代码、原穿装组件或现有提交，不启动任何网络/浏览器/实服/SQL/服务。asset_guard.py为纯对照模块，无I/O、发送、恢复、自动重试或补偿。19项有界离线检查首次全部通过，unit-01.log原样保留。

## 接入接口

```python
asset_observation(initial, previous, state, receipt=None,
                  *, known_equip_receipt)
```

root先核固定归档T1137 report的SHA，再传入其 `pet_equipment_proof.receipt` 作为known_equip_receipt。本模块只把该已证普通源的四aux0与实际返还字段作本次额外对照，不把历史收据变成产品准入规则；duration和首空袋均取此次fresh，不固定36000或袋23。root继续负责新实际raw/SSE→完整receipt的证明、lease/owner/认证和正常退出。这里根据收据重放PetView验证投影，不把重构材料当作新原包捕获，也不能单独证明receipt来自服务器。

调用点与现有T1137守卫一致：fresh/取消/写前无receipt；取得真实完整四段confirmed后传完整同entry收据；恢复后仍传封账的原receipt，不能把历史prior_session标志包装成新业务ACK。函数不接受partial/unconfirmed/rejected/conflict作资产归一依据。异常后的身份清理继续由root原close路径负责，不能让资产失败阻止自有正常退出。

## 前件和四段结果

复用真实pet_equipment_flow.current校slot0/arlen1707/Lv200、map111、权威静止、八口袋无active、完整inventory/统计/origin与角色。该函数只做通用门，不要求已装槽；脱下完成或恢复后的目标槽可以为空。只有validate_initial额外要求八份原67完整公开投影逐字段吻合、pocket5/resource1318/Lv200/variant0/HP正、装备0当前3709和正u32 actual duration、容量/双零/已知3709依赖、可信新capability与动态首空背包。

成功收据精确字段、冻结epoch/entry/source generation/完整expected_pet/profile/firstfree/item/duration、四个观察flag及partialfalse/hiddenfalse均严格核。85实际八字段须匹配首空/item3709/count1/fresh actual duration；此次另与已归档普通源aux逐字段比对。产品模型允许非零actual aux，本守卫仅在首次已知普通来源验收拒绝该差异，不修改产品规则。

四段严格独立递增sequence，4C必须storage1/slot5/equip0/reason0。调用真实PetView从初始原67依次updated_pocket_stats(BC1)→removed_equipment(0)→updated_pocket_stats(BC2)，完整比对当前目标公开行。两次同值BC仍保留不同观察序号，第三段不能完成；中间BC1时装备仍在，4C后装备双零，第二BC才有最终属性。

报告完整初始、BC1、BC2的14统计与synergy、两段实际变化及HP/MP下降；始终vital_rollback_resolved=false、benefit_verified=false、complete_persistence_verified=false。真实可解释目标统计下降会显式列出，并不冒充无差异或历史保存债务已修复。

## 全资产与恢复

仅对深复制的三个比较快照撤销唯一实际返还袋项，并还原独立验证的目标行；原initial/previous/state/receipt/known全部不变。previous既可原前像，也可已确认脱下结果；目标不符或返还缺失/改字段即拒。独立核一次previous完整保护资产，避免中间GP/物品变化随后反向恢复而被隐藏。

其余资产完全复用tree_handoff_flow.asset_observation。九个timer再核npc300_recall_preparation.TIMERS的精确group/slot/item；正值、单调、初始累计窗口+5及共享1800秒总界不放宽。实际root的600秒lease更窄，由root执行壳约束；本模块不自创计时器容差或允许返还3709时长变化。

同entry完整目标必须等于上述真实派生投影，generation不变。跨entry先要求前向epoch/entry，再从实际新67重新解析完整公开行，decoded全部等于已证最终目标。120B只允许stats62..89、synergy100、目标装备0六字节102..107及已批准packet-local96..99；raw92..95/其它装备/地址/姓名/等级等均无例外。同一恢复entry连续检查仍禁止目标raw96..99或generation变化，不能用跨entry例外掩盖同entry变化。其它七宠继续原全decoded/120B规则，未对活动宠或其他装备放宽。

## 离线检查及边界

`PYTHONDONTWRITEBYTECODE=1 python3 var/t1148/test_asset_guard.py`

19项纯内存检查使用T1137实际789完整八宠/库存前像，再以生产PetLifecycle/PetUnequipIntent生成合成85→BC→4C→BC；confirmed由实际模型产生，未手造成功receipt。重入原67用显式synthetic编码，然后真实PetView/Lifecycle解析。fixture不是实服4D证据。

覆盖：fresh无receipt；完整四段/同值BC独立seq；previous已完成/恢复/同entry重复；实际非零aux的产品接受与首次审计拒绝；额外袋项/八字段差异/非首空；目标全投影/origin/generation和七宠/GP/任务/技能/SP；previous中间经济差异；九timer−5正例与超界/增长/返还时长变化；新67已证字段/96允许、地址/variant/等级/未证stats/synergy/92/其它装备拒绝；partial/缺第二BC不归一；真实模型产生两次统计下降并明确报告；fresh actual duration12345不被历史36000覆盖；错误角色/map/active/cap、全输入不可变、同epoch新entry/旧epoch拒。

首次19项直接通过，没有产品失败被覆盖。日志、示例输出和代码/依赖/历史输入SHA见manifest.json；该manifest单独绑定本次读入的主库实现，不用task树旧模型代替已集成模型。只完成有限守卫交付，正常页面/实际四包/SSE/恢复/保存仍由root单独验证；没有批准额外穿装、再次准备或自动回滚。
