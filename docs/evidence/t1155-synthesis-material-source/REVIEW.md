# T1155 · 宠物合成单一普通8114辅助材料

**确有未实现的新分支。建议扩现有合成family，不另建intent、服务、锁或执行驱动。首批只接8114一件→第二位80；不开放全部type8、双材料、同性材料、保护或性别/新宠属性修饰。** 原机制与最小源码改动点已闭合至C1查询和一次A0执行/85消费；当前部署配置、实际合法持有/取得途径仍未确认，因此尚不能承诺马上实服可执行。C1实际C2为页面率值权威，不反算精确概率。

只读主库与1707原二进制/原静态业务表；无网络、SQL、实服、浏览器、进程或公共代码修改。14已有/新增有界窗口、两张jump table及8114/3315两行配置已核原SHA，另附原RemoveMyPocketItem窗口。`research.py`/`source-evidence.json`及`supplement.py`/`supplement.json`可重跑，首次旧工具临时asm路径失效的脚本和failure01原件保留，改为现有主库原源路径后02通过。没有以失败改期望或补造原包。

## 现状与具体差距

有效合同T646/T647/T651/T652/T655/T656/T668以及FEATURES D07/D08明确普通无材料80/80；当前源码核对一致：

- `gateway/pet_synthesis.py:synthesis_query_request`编码C1两材料固定80/80；`gateway/pet_synthesis_execution.py:synthesis_execute_request`同样固定80/80。
- 查询API、`PetSynthesisService.pending/result`和`PetSynthesisUI.query`只绑定双宠，没有材料选择/完整材料前像/材料profile；旧C2没有任何请求ID或材料回显。
- 执行`_pet_synthesis_candidate`明确异性及已核配方；全库存由`_pet_synthesis_assets`冻结。现continuity不允许任何材料85改变背包。
- `PetSynthesisIntent.observe`只识别91/67、BE、A3；BE后非A3直接conflict。因此仅放开wire或全背包比较都会错误，不可省略真实85消费建模。
- 网页正常组件已具有服务、双宠选择、查询、风险预览、取消/确认和历史恢复，可以增加一个有限材料选择，不重做导航/认证/transport。

T666有效C2和T668唯一A0是无材料；T668容量问题的原failed与修后离线回放不得算材料验收。既有已消费双源不能重演。

## 两槽原协议与原UI

C1为`C1 npc main sub material0 material1`共6B；A0为`A0 npc tax main sub material0 material1`共7B。材料字节是背包槽0..79，**80(0x50)明确无材料哨兵**，不是item ID、count或目标宠槽。原client `0049f6a0..0049f77a`/`004a0060..004a014b`按对象+0x18/+0x19原顺序发送两字节；server CheckMixItem也按0、1循环，80跳过。只用一项原协议支持[M,80]及[80,M]；首批产品固定**[M,80]**减少形状，无交换或自动补另一项。

材料拖入处理`004a0830..004a09c8`：当前背包源必须存在、未处于该客户端不可选状态、type8；目标控件`0x19c→0`、`0x19d→1`（`0049f5e0..0049f5fd`）。非零equip_type与另一已选材料相同则消息0x13b拒绝。`0049f4d0..0049f50d`不允许同一实际背包槽占两个材料位；80可重复。不是按不同item就能叠加，8114和3315均equip_type1，不能各用一本。

`0049f600..0049f66f`核require_type5/6对应合成技巧级别上下界；C2 handler`00404328..0040433a`会重新验证并清不合法选择。拖入时调用该函数读取的是现已选位，随后才assign，所以不能靠这一次客户端预检替代C2后重核/服务器验证。首批8114 require_type/value均0，避开该复杂边界；网页不复刻原时序疏漏。

## 服务器材料前件与效果

`CheckMixItem@080cad90..080cb160`先读角色装备type9效果，再处理两材料。材料不为80时必须<80、有槽记录、配置type8；非零equip_type组不能重复。它检查的是存在/type和局部条件，不是完整现代API记录验证；网页仍须冻结完整8字段并写前重核，不从旧C2推断当前材料尚在。

require_type5/6分别按传入技能参数与require_value比较，冲突返回-2；无效槽/类型返回-1。普通查询/执行均传0；查询`080cc4a6..080cc4ae`只跳过-1，而执行`080cb624..080cb62c`必须返回1。故其它require_type材料可能查询非零但不能执行，不能放开泛type8。首批require_type0明确通过这一分支。

`GetEchData(9)`及两跳表0812e100/0812e124决定实际效果。材料subtype3在`080cb0df..080cb0f7`执行 `coefficient=max(0,current_coefficient+value-100)`；8114 value110即加10。查询`080cc5e9..080cc629`和执行`080cb735..080cb783`再以此系数/100修饰内部基础率，加偏移、做边界裁剪。不是从C2显示百分比简单乘1.1再四舍五入，更不是客户端抽签。首批页面只展示实际C2 effective/base/minLoss/span，仍保留0不可合/255门槛与其它未知值不可执行。

原其它效果可以修改失败扣级、加减率、新宠性别、同性准入、其它新宠字段，但均不纳入本合同建议。8114没有这些效果；异性、当前完整44、存活、无角色/宠物装备、既有可信配方/baselevel等旧门保留。当前fee仍`100*(主等级+副等级)`后走NPC税；8114效果不改费用，本批保留已证tax100，不添加材料价格收费，也不改金币/技巧公式。

## 唯一候选8114的完整静态证据

原` s_item.MYD@420462`完整50字段（含name）、唯一`s_ItemEffectiveData.MYD@183157`六字段原文/hex在source-evidence。数值非零项仅：idx8114、type8、equip_type1、ech_type0=9、ech_typenum0=3、ech_x0=110、restrict_type262。**maxCnt0为不堆叠**；require_level/type/value0，duration/type0，全部其它ech与make_synergy0。

原client SCT也为type8/equip_type1，描述增率1.1倍；这是配置/文案，不是实际采样。3315仅静态对照同效果/同组，不建议首批同时开放两个ID。

拟产品source：`{slot,item:8114,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}`完整8字段严格int，槽0..79且当前原背包核同。只接受当前普通记录；不开放时效或aux其它值，不声称原server禁止一切非零aux。效果来自可信provider，不能由HTTP提交百分比、type、group或自选配置。消费后该槽必须实际空85；其他所有背包字段精确保留。

## 权威结果及非原子边界

成功仍双源91→新完整67；失败按原相同随机扣减分别降级置死67或删除91。两种分支之后统一技巧经验成功+2/失败+1、扣金币BE、按顺序处理材料0再材料1、最后完整7B A3。辅助材料不改变原成功/失败的定义。

首批正常链：**主宠实际效果→副宠实际效果→成功时新67→BE→8114空85→完整A3**。材料消费`080cbd12..080cbe04`各调用RemoveMyPocketItem(slot,1,false)；80跳过。`080a7240..080a7331`真实检查存在/数量，数量减1或清槽并SendRefreshPocketItem，非时效8114count1应空槽。两材料一般是BE→85(M0)→85(M1)→A3，不把两个85合并成一个推导消费。

**重要非原子窗口：** `080cbd83`/`080cbdfc`若Remove失败，只去`080cc1a3`/`080cc181`日志再继续；不会撤回之前宠物/金币/技巧，也可能仍发A3。必须记录部分事实并conflict/unconfirmed，不因A3成功自动补85或伪造材料已清。材料缺证、错槽、错量、额外库存变化、矛盾A3、跨代/超时不能confirmed；恢复完整68只展示现状，不补旧ACK、不重发A0/退款/补扣。

税变3B A3仍单独拒绝：无宠物/金币/材料变化才rejected，不混同7B随机失败。C2仍只读，材料不因查询/选择/取消消费。完整A3不能证明隐藏serial或持久保存，保存验收独立。

## 下一有限实现合同建议

1. 扩现有codec的显式两材料参数，默认80/80保持；首批trusted profile只允许[M,80]和旧[80,80]。HTTP建议新增单一`expected_material`（null或上述完整8字段）及固定可信material_profile_id；是否采用数组由root冻结，不能同时留下歧义的两套形状。
2. query、pending、result、candidate、execution intent与写前guard绑定同一完整材料前像/profile和原双宠/服务身份。材料变化立即失效旧结果/预览；同request_id不同材料拒绝。C2没有材料回显，必须沿唯一pending+RX floor+当前owner归属，不把旧无材料C2借给新材料执行。
3. 复用PetSynthesisIntent；增加有界库存前/后与原85解析，确认要求材料85，且原BE/A3顺序不弱化。原纯模型和adapter完整资产守卫都要认识**只这一槽一次清空**，其它库存仍逐字段相等；不要用删除整inventory字段的比较来放行。实际包必须通过真实world/lifecycle前后投影，不能提交stub。
4. UI只显示当前8114普通候选、可不选；改选择后明确重新查询，展示真实C2、GP费用、材料将消耗1及失败宠物风险；预览取消零POST、确认唯一A0。已发送不撤销/自动重查或重发。
5. 有意义离线验：默认80/80旧行为；[M,80]真实codec；错类型/非零aux/同槽/同group拒；查询与执行材料前像变化；成功与随机失败两类pet+BE+85+A3；缺85/错误85/A3先到/材料后回滚；未决恢复不补确认；正常UI取消和真实session写guard。首批不为了穷举新增全部多材料框架。
6. root实际只以fresh合法双宠、完整8114、当前可信profile与C2执行一次。任何正常随机结果都结束这一有限流程，完成态一次恢复和normalclose；不追成功/不重复旧T668资产。不需要另造认证/驱动。

## 当前配置与正常取得的真实阻塞

本次只有**原镜像静态值**，没有当前8114部署核查，也没有当前持有。最小当前配置读：s_item中idx8114唯一行及完整49数值（尤其type/maxCnt/require/equip_type/duration/restrict/七组ech/make_synergy）；s_ItemEffectiveData中item_idx8114的全部numeric effect行及计数，必须唯一effective_type9/sub_type3/value110，不能用LIMIT1掩盖额外效果。现已核s_item.frm/效果frm列名原证存在。既有配方与fee/44能力仍按root可信延续性复用，不重扫全配方。数据库行一致也不证明当前服务已加载。

**正常取得入口尚未闭合。** 本次定向核原`s_npc_sale.MYD`全部有效记录中的8114和3315，二者均零行（表SHA21829745513dab0aa02983073a61915701920f33cd9efac39180817374d5b9bc）。不能把price0当NPC77免费销售。已证NPC383原奖励调用清单及T228/T229不含8114；T668历史报告也未见该物品。本地旧script提取目录已空，不能声称“原游戏无奖励/掉落”，也没有扩大扫描掉落/任务系统。

最小下一材料是：root若有当前合法持有8114的fresh完整背包，可直接满足取得前件而无需新购；否则定向核当前s_npc_sale中sale_idx8114的行数和具体npc_idx/sale_type/buy_ratio，若确有合法当前sale，另需该NPC既有正常服务与fresh9C、可信普通生成profile及85+BE购买证据。若当前也无sale，则需要一份可信原8114奖励/掉落具体入口证据后才派取得任务，不能发放/改表/猜任务；本研究不能承诺“下一步立即实服”。这不阻止8114本身的有限模型/会话/UI实施，但应作为真实验收依赖保留，不能以只读查询代替一次完整执行验收。

主源SHA：client666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a；server5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb。原表、catalog、窗口和主源码输入SHA见同目录JSON。未改代码、未取实服权限，交付后停止。
