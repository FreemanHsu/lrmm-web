# T1368 两角色807资格与有限路线复用

建议优先 **slot2 / 1707120702** 做一次807不同色样本。两个角色现有历史末态均有精确23017缓存，不需要且不应为资格换装；本报告不授权登录、移动、购买或消费。当前普通807购买provider/完整配置未核准前不能执行。

## 实际资产与本地缓存

|原件末态|type/color|weapon/armor|精确目标key|限制|
|---|---|---|---|---|
|T1360 recovered849，slot2，057，Lv20|0 / 8569|0 / 0，完整68后equipment={} |0:0:0:23017|appearance0，六口袋无active；18袋行，7982824GP|
|T1337 refined_before_close845，slot0，057，Lv200|0 / 8569|9315 / 9001（装备1/3）|0:9315:9001:23017|appearance17原资源未解，八口袋无active；25袋行，4144069835GP|

slot2原件 `var/t1360-learning01/report.json#/steps[recovered]`；slot0 `docs/evidence/t1337-prepared01/actual/report.json.gz#/steps[refined_before_close]`。后者不是拿人物列表三项stats猜装备：直接核完整 inventory.equipment。slot2色8569→23017确实不同色；slot0也不同，但17特殊外观不属于普通发色缓存已还原范围。

只读 `web/avatar-assets.js`、两个23017及两个8569目录的avatar.json/atlas.png，逐字段核key/type/装备/color/render_profile=hair-layer4-v2/layer4/72clips，PNG签名/尺寸/文件SHA；两个新色atlas均实际存在且与各自旧色atlas不同。未重建、修改或浏览器加载缓存，不能称本次正常页面已渲染成功，更不能称Windows全帧一致。原资源像素依据仍是T787与 `tests/assets/test_dye_avatar_cache.py`，本轮没有重复原资源读取或像素重建。共享资源出处及SHA见evidence/source-sha256。

slot2袋0普通8326 duration10800保持严格完整行，不属于九已知timer豁免。slot0共12条正duration，其中九项既有计时器，另3746/4515/3709正duration不可仅因正值就按计时器放宽。两角色均没有现成807；历史首空13/25只作审计信息，不是下一次接收槽。slot2末态刚保留学习3/0级，必须连同旧1/2/4/8技能、SP8、全资产保护。

## 现有普通路线：只取057→111片段

历史完整实证 `docs/evidence/t1068-route02/report.json.gz`：753/057菜单283→唯一choice2→754/111；本轮重读原raw gzip，限定菜单前至入图快照区间，实际A7×1、B0×1、新66×1/67×8/68×1/43×1/44×1。它证明原路径存在，不证明今天实体或坐标未变。slot0/slot2最新快照均没有283实体，不能直接用历史实体5:32提交。

直接可复用：

- `tests/browser/npc300_guidance_flow.py:Npc300GuidanceFlow.transfer_283` 的限定片段：正常接近，level1..200/map057，`read_menu(283,1)`，唯一当前原A7包含choice2，冻结epoch/npc_key/expected_resource=283/revision，点击当前choice2。等待新111完整entry，核原B0及新66/67/68/43、实际75终点和transition。`GATES['057']`保存到达框125..138/109..119仅用于验后检查，不作为下一次位置。普通转图的public epoch不等于新认证attempt；root沿原trusted boundary认领，不能提前adopt。
- `live_owned_session.py:OwnedSession.approach(resource,fallback_cell,check,limit=12)` 和 `npc(state,resource,near=True)`：同一生产导航，当前碰撞、实际75、唯一可见NPC、整条reported route在16格内；写前另须stationary C==T。fallback_cell只可作已审普通地图的搜索提示，不能证明NPC存在/当前坐标。历史283(159,101)、商店66(175,120)只在历史来源中，任何最终交互均必须新可见实体；找不到即停止，不扩大地图。
- `Npc300GuidanceFlow.approach`本身要求初次就可见NPC，不可直接用于当前不可见283。可用上述OwnedSession有界探索，出现唯一真实283后再复用menu/transition片段。
- 到111后同样接近唯一当前resource66，正常商店UI。**不要调用Npc300GuidanceFlow.run()**，它还会继续113/300业务；也不要把它140段/1800秒总授权挪进本次。无需113、普通gate/回城卷或宠物召唤。

## 购买和染色接口及现存特化

普通来源的历史目录及配置边界以 `var/t1366/REVIEW.md` 为准：T090/T099 catalog有两条独立807，槽1/14和价100是历史；本轮没有原9C hex可重解析那些旧目录。不去重重排目录、不写死当前槽/价格。807还需独立当前完整22购买字段+唯一item/effect5/200/23017，随后仅新增封闭807 ordinary purchase profile；不开放整个染料族。

现产品无需新API：

1. `gateway/shop.py:shop_catalog` 精确解新9C；`gateway/shop_purchase.py:purchase_quote / OrdinaryPurchase` 根据受审807 profile、quantity1、当前目录unit price和GP构造首空完整新行，并由实际85/BE完成。`shop_purchase_session.py` 已校商人/目录revision/实际slot/税率100/完整expected及shared locks。`POST /api/shop/buy` body为 `{epoch,request_id,npc_key,expected_resource:66,revision,slot,expected:{kind:2,resource:807,base_price,tax_ratio:100,quantity:1,total,profile_id}}`，新包9D只写当前catalog slot；完整8字段普通807/实际GP证齐后才允许下一步。tax!=100、超预算、不明结果直接停。
2. `tests/browser/test_equipment_enchant_live.py:raw_proofs` 可复用新9C完整比较、特定85全行及BE余额原包验证；`one_command`核唯一9D。该文件Flow/RefinedFlow购买方法仍封闭201/精炼材料及057商人33/57，不可把807伪装成existing profile强行调用。应沿 `test_shop_purchase_live.py` 正常UI步骤最小提取/复用；其main本身硬编码806/100，也不是可直接执行807的入口。
3. `gateway/dye_profiles.py`、`DyeItemUse`、DyeItemSession、web/DyeItemUI已支持普通807，确认POST `/api/inventory/use-dye` 精确 `{epoch,request_id,source_slot,expected,expected_color}`。source_slot与八字段来自此次已确认85，expected_color来自临近确认的新状态，固定23017由已核profile决定而非请求任选。取消0POST；唯一84 slot03；实际FC00e959与85清槽双证（先后均可），共享写floor/代次/完整源/颜色检查；不明不重发、不补买。
4. 现 `tests/browser/test_dye_item_live.py:choose/proofs/run` 硬编码806/8569、slot0，并在resync后自行logout/relogin，不能原样用于本次。最小实施建议是在此既有driver追加封闭 `807-acquire-use-slot2` 模式（名称为建议，未冻结接口），保留旧默认806。让root提供已认证session、raw起点和trusted transition/recovery边界；该模式复用原UI preview/cancel/click/receipt/raw逻辑并前置上列283/66有限片段。禁止接受任意item/color/target参数；不新建认证或传输栈。
5. completed后硬刷新等待用 `window.worldPreview?.live?.ready` 与 `window.dyeItemUI`，不得复制旧裸global等待；比较POST数和当前receipt后一次completed resync，新66色23017/新68源不存在证明恢复状态，旧receipt只读prior_session，不能补ACK。只正常退出，不继承旧run的第二次自动登录；若另需重登或所选SQL，须root另立有限步骤。

## 资产门与有限预算建议

建议一次拥有租约、活动执行≤600秒，057接近283最多12段、111接近66最多12段，总≤24；一次283 open+choice2、一次shop open/buy quantity1/close、一次dye、一次completed resync、正常logout。GP支出上限可定500（是建议上限，不是预报价格）；新目录价须正整数、tax100、total=unitprice且≤500，否则停。无攻击/技能/装备变化/宠业务/SQL；达到段数或时界不自动续预算。转图后的新entity/generation/raw起点必须完整重新冻结，moves与时长不归零。

允许变化逐步而非最终相抵：

- fresh与已审849前像：全decoded资产/完整六宠raw、技能3/旧技能/SP/GP/库存字段严格衔接；只允许真实新66身份代次/位置（已证明保存位置）与跨entry宠packet-local96..99例外。未实际新fresh前不宣称准入；8326 duration未知变化要停。
- 导航：位置/预算只能由本次实际75串与原B0/新66证明，拒绝未知budget差、HP/MP下降、未归属效果。不能把历史坐标或elapsed作为运动证明。原CounterLearningAssets不支持budget移动变化，不能原样拿来作全路线守卫；复用既有75/owner-segment重放所证字段，剩余全部严格。
- 购买：仅当前首空新增一条普通807完整8字段与BE精确扣quote；其他槽/GP事件/装备/六宠/任务/技能/XP全等。源未知或收据部分不能继续消费。
- 染色：仅该已购807清槽与owner.color旧值→23017；GP保持购买后余额，其余全部严格。avatar选择只认新FC已投影的当前色与精确key，不能提前假改外观。
- 恢复：全66/六67/68/43/44/4A/46和原尾包重放；同entry宠全raw严格，跨entry只原有96..99，不放宽stats/equipment；新66不补旧经济ACK。主人自然回复只可重放真实BD且无回退，不能泛化之前其它任务的精确effect-end例外。slot2无九timer准入，不把8326当已知计时器。
- 归一仅在比对副本：先已验证购买/染色完整收据，再撤销唯一新807、还原GP/旧色作全资产比较，原JSON不变。保存全部业务前后/最后在线/关闭尾及source SHA。

未知明确保留：当前807完整配置、下一fresh资产/NPC实体/目录报价/路径预算是否足够、真实不同色正常页面/FC/持久化均尚未观察。普通23017缓存不解决appearance17/Windows全帧，也不解决活动宠HP/MP保存债。本轮未新登录、运行driver或SQL，不改变原学习/染色验收边界。

## 交付

`check.py`首轮通过，原日志check-01.log；evidence.json列两完整装备集、正duration行、历史首空/可见性和四个缓存文件指纹；source-sha256.json冻结只读来源。仅写var/t1368，无原件改写、私有配置/system.dat读取、原资源扫描、共享cache写入或公共代码更改。完成停止。
