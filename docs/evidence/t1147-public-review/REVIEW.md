# T1147 · 脱下公共接线只读独审

结论：在HEAD4a0f3e62及本次未提交公共差异的有限范围内，未发现阻塞。检查真实公开API/state、共用owner的kind隔离、生产LiveConnection分派、正常页面接线与双向本地忙门。仅内存执行3项根dispatch检查、生产JS函数探针及纯fixture生成；未运行119全组、浏览器、HTTP服务或实服。审查源码SHA见source-sha256.json，已审差异为root-public.diff。

## 具体接线

- gateway/standalone.py:384新增三个pet_unequip公开视图，:1409新API直接进入unequip_pocket_pet；未复制owner、原包归属或恢复栈。pet_equipment_session.py:143–162内部同owner、两个getter按kind过滤；requests仍共享同一256ID空间；最后同角色历史只出现在匹配方向，旧数组不会因混入新kind被整体拒绝。
- 既有Standalone on_packet的真实before/after → observe_pet_equipment链承载两种pure模型，无新增伪投影。共同SSE名仍pet_equipment_operation（session:167）；LiveConnection:179/225原有白名单已覆盖该事件，因此本批不需要另加事件名。
- web/world-player.js:94正常hydrate同步新组件，:436共同事件分派，:32 pagehide与:468正常退出清理。phase事件最终仍到组件；PetUnequipUI:129–134拒陈旧流、非online时clear，只收自身kind。旧PetEquipmentUI:80/96严格kind校验，虽然event入口未显式判断kind，仍先validOperation返回false，不能吞并/降级旧结果。
- index.html里pet-equipment-ui.js、pet-unequip-ui.js分别为第75/76个零基script，均早于world-player.js第116；新panel/source/preview/status/confirm/cancel/receipts每个ID恰一次。正常实例在world-player:750/751，早于actionUIs收集:890与最终resume；创建时其它实例未存在只经optional访问，之后动态读取。actionPainting保护仍为一层原始paint列表，新增组件没有另套递归重绘。

## 双向互锁与无自锁边界

world-player:744–748的petEquipmentExternalBusy枚举其它32个组件及shop/NPC原本地字段，不调用聚合shop.locked()/inventoryTransfer.locked()。750/751各自只额外读对侧busy；两个组件的busy getter都只读自身flight/request/unknown/operation（旧:40、新:46），没有回读externalBusy。探针直接运行这些生产函数，并让聚合locked()抛错：双方空闲通过；自身request不反锁自己、对侧request阻止；32个列明其它owner分别busy均阻止，未触发递归。

反方向已覆盖旧入口：gameplay post/背包选择与用药门、pet-ui.blocked、shop.locked、inventory-transfer.locked、NPC提交及按钮、root移动command/奖励与传送门。技能、成长、仓库/药品/附加/回城/宠技等沿world-player:793 allocationSharedGate读新busy；旧主人装备通过原inventoryTransfer/shop聚合门读新busy，不需要修改其本地busy getter。root新方向读取这些组件的本地busy，故没有形成回路。NPC/shop/storage正常close与logout/resync保留原清理例外，并未被新增统一阻断。

本结论针对新接线及现有调用链，不宣称遍历了所有未来入口或任意插件脚本。实际HTTP写前所有权和业务原子守卫仍由后端执行；UI锁不是唯一安全边界。

## 测试真实性及有限复验

checks01.log：root test_pet_unequip_dispatch.py三项通过。submit走真实Standalone.api_post新路由，接收走真实Standalone.on_packet，使用真实Session MRO/Connection与四包pure；共享历史fixture的writer只记录内存字节，未替换API/pure/生命周期。检查了四段pending→confirmed、实际3B4D、state新旧过滤、非零aux返回、原origin保留、partial断线封账，以及错epoch/首空/字段零发送。

该测试名称提到SSE，但断言重点为公开state；因此本审另用生产LiveConnection.event独立验证新kind事件同epoch/stream转发、旧stream/旧epoch及重复ID隔离，并以真实pure生成的五份收据验证新组件全部接受、旧组件全部拒绝。host02.log全部通过，无需调用网络。

test_pet_unequip_offline.py:16–44以T1137恢复原八份67/库存做历史夹具，真实PetLifecycle和PetUnequipIntent生成合成85→BC→4C→BC。返回aux显式非零且hidden_source_fields_verified=false，不声称原67知道aux；两BC是两次真实apply，不是重复终态字典。我仅运行fixture()并核五份收据/原八宠，未运行main/scenarios。setup绑定生产正常页实例与LiveConnection事件；它故意替换live.post为内存Promise，所以Chrome场景不能单独证明真实HTTP/最终后端guard或live.beforePost实际执行，需与上述真实API检查及根后续验收分开表述。固定role/gold/epoch替换均标synthetic，不是新角色基线。

## 原失败与限制

host01.log原探针失败保留，check_host01.js为当时脚本：提取“其它本地owner列表”的正则范围过宽，误把后面的shopUI局部变量也当作busy成员，因shop使用purchaseLocked/openFlight等真实字段而断言失败。修正只提取生产const others数组后host02通过；无产品代码改动、无守卫放宽。

源码指纹在checks执行前后核同，最终交付又核同。只新增本目录审查产物；未修改主库、未提交审查代码。公共接线仍待root正常页面/实际4D与完整八宠九timer/新67+68恢复验收，不能以本离线审查宣称真实脱下或保存。
