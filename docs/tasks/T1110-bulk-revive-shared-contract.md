# T1110 · C7全体口袋复活公共合同（root冻结）

状态：三模块及root公共接线已集成、离线有限验收通过，尚无C7实服。共同基线为本合同提交，根前置ac5ac4c8。总目标继续；用户虚拟资产授权有效，不另询问。主agent统筹公共接线/集成/验收，T1111纯模型、T1112会话、T1113正常UI在三个独立codex树，均无实服/HTTP/SQL/浏览器/服务/共享缓存权限。所有上下文沿已指定Astra/high。完成各自有限commit后停止待根审。

## 必读与已核差异

适用AGENTS、HANDOFF授权相关、CURRENT、CONTRACTS有效索引、FEATURES D09/D10，T1108完整原证及T1109预算审查，现有pet_revive/intent/payment_session/scroll_session、PetLifecycle与对应unit/JS。不得据历史775槽3/4操作；代表流程只在后续root fresh确认两只Lv38及完整20口袋后准备。

原C7三字节`C7 npc tax`，服务端只取npc，slot0..19逐次调用ReviveCore，无税版本核验、汇总ACK、失败break或回滚；成功每只独立BE→A4，可跳过早槽而后槽成功。当前税报价不是线上硬价限。每个state1口袋都属于请求，不能从单只可支付报价中选一个可支持子集。完整source/call/byte在evidence/t1108-bulk-pet-revive。

本批明确有限准入：全部待恢复源在现有可信16/35/38价格域、全部完整、金币覆盖各自tax0..255最高费的总和。该限制属于当前网页准入，**不称原客户端余额规则**；客户端baseSum精确数学分支、合法低余额提交入口仍留兼容欠项。独立预算归纳D<=min(G0,ΣM)已证但本批不扩这条入口。模型必须保留非前缀部分结果/未知，不以足额前像假定必全成功。未来两只38 root授权最高45396GP（实际税100预计17802，必须fresh重算），本合同不开始实服。

## 公开数据和唯一API

`pet_revive_capabilities(single_revive=False, all_revive=False)`在root加载新adapter后可显式投影`all_revive:true`，旧调用不改变。沿用既有type4资源16/17/28的open/close、严格4B9C，NPC90不适用。

既有`pet_revive_service`新增`bulk_quote`，缺条件为null，不能抛错破坏旧查询。有效完整形状：

```
{profile_id:'pet-revive-all-verified-v1',
 targets:[{pocket_slot,source_generation,level,fee,maximum_fee,price_profile}, ...],
 quoted_total,maximum_total_fee,gold_before,affordable}
```

targets按槽升序，1..20条，必须等于完整20口袋所有variant===1者。来源全部严格真类型/当前generation/stats/origin，未知variant、缺当前stats、未知等级/价格均使bulk不可用，不能漏掉。当前fee用现provider(level,current_tax)，maximum_fee仅复用同provider遍历256税取max，须同一非空price_profile、全u32且无未知。每次候选生成内按level复用局部计算，不能跨provider变更缓存。总和真u32，`affordable`恰为gold_before>=maximum_total_fee；报价可在不足时只读显示，确认不可用。

新POST `/api/pets/revive/all` 严格字段：

```
{epoch,request_id,expected_service,expected_pockets,expected_quotes,
 expected_gold,maximum_total_fee}
```

expected_service沿用完整七字段；expected_pockets为**长度20数组**，位置i为null或当前world.pets['1:'+i]完整公开对象，含全部活/死宠及空位；不是只传候选。expected_quotes逐值等于bulk_quote.targets。expected_gold等于当前gold_context余额，maximum_total_fee必须**精确等于**当前推导上界且<=余额，不接受调用方放宽或低报。全部结构strict_equal包括bool/int/float差异，拒额外键。UUID由正常UI生成；backend沿原1..80合法ID。

运行字段独立：`pet_revive_all_operation`、`pet_revive_all_operations`（本entry最多256历史）；SSE `pet_revive_all_operation` 携`operation`。不把all塞入one.kind。已观察真实资产由原world/PetLifecycle独立更新。

## 纯模型接口与收据

T1111：`gateway/pet_revive.py`只增加`revive_all_request(npc,tax_ratio_raw)`纯3Bcodec，旧one不变；新增`gateway/pet_revive_all_intent.py`。

```
PetReviveAllIntent(request_id,lifecycle,*,expected_pockets,service,
 expected_service,quotes,maximum_total_fee,gold,sequence)
.payload -> immutable bytes
.public() -> deep copied receipt including current status/progress
.observe(body,before,after,epoch,sequence,*,gold_before,gold_after)
 -> None while pending, or terminal 'confirmed'/'conflict'/'unconfirmed'
.finish_unconfirmed() -> latched terminal string
```

**纯模型expected_pockets**使用同样20位置数组，但每非空项为完整lifecycle snapshot.records['1:i']私有记录（包含projection）；adapter先严格比公开前像，再构造私有数组。quotes是已重算可信targets，pure另核槽/级/generation与全部state1集合一致、价格真类型及总和；不可把外部verified布尔当凭据。全部当前lifecycle保留连续性，活动宠可存在，不能把active HPMP变化改成口袋目标或修改原source。

`.public()`固定公共头：`kind='pet_revive_all',request_id,epoch,npc,resource,tax_ratio_raw,service_request_id,service_revision,quoted_total,maximum_total_fee,gold_before,status,targets,observed_gold,confirmed_total_fee,pending_gold,partial_observed`。status只四种pending/confirmed/conflict/unconfirmed。不得泄漏私有完整snapshot。

每targets行=报价六字段，加`status`（not_observed/confirmed/conflict）、`be_sequence,a4_sequence,gold_before,gold_after,observed_debit`（初始null）。真实source/A4归约与费用均吻合才行confirmed；费用异额仍保留已观察A4/真实delta并行conflict，不改旧fee。global observed_gold为最后实际已核u32；confirmed_total_fee只累计confirmed行。pending_gold为null或`{sequence,gold_before,gold_after}`，仅真实未配对BE，不先猜槽。partial_observed表示已有实际A4但尚未全confirmed。各字段、数组长度、顺序保持可验证；terminal后原收据冻结，真实world仍照常应用。

纯观察必须逐原包重放before→after、epoch/seq/RX floor及_last连续性，不能拿投影假造A4。一个真实BE后，下一成功A4指定槽才能绑定费用，成功槽必须递增唯一，可跳槽但跳过者不补成功。BE金额仅与对应槽fresh fee相等才确认；异额/超过上界/余额增加/二次不同扣款未配A4/重复或倒序A4/非候选A4/换源为conflict。允许未配对前相同绝对BE重复但不加已付次数；每个fee0 A4仍需新真实BE（上一行已消费的BE不能再用）。只总BE不能确认两只，A4先到不能后补BE。只BE/部分对/静默在期限或断开时unconfirmed，保留原逐行进度。不得造整体rejected、退款或自动续单。允许非目标自然生命周期事件按原归约连续前进；候选源在自己的A4之前必须未变，陌生67/8D/8C等换代/容器变化不能抹平。

## 会话适配接口与root公共责任

T1112新增`gateway/pet_revive_all_session.py`：`PetReviveAllSession(PetRevivePaymentSession)`，不改既有公共文件。利用同一request_lock/send_guarded/owner_context/服务context/gold_context/私有Lifecycle；新增`revive_all_pets(obj)`、`pet_revive_all_operation_view()`、`pet_revive_all_operations_view()`。

以super覆盖既有init/reset/check_pet_revive_idle/pet_revive_service_view/observe_pet_revive_payment/check_pet_revive_payment_continuity/invalidate_pet_revive_payment/abort_pet_revive_payment/invalidate_pet_revive_npc等已被Standalone调用的钩子，使one/all共用互斥和已有BE/主人事件路径。私有bulk pending/requests单列，one/all request_id冲突拒绝；两字典总数最多256，缓存同ID同意图不重发，旧请求可重复读取，不能淘汰未决。必要override revive_one_pet只做跨kind ID/总数门后super，不重写one发送栈。bulk pending时旧service.quotes清空，bulk_quote null，服务查询/关闭语义照旧。

guard在实际写锁内再次核epoch/entry/client/world/zone/NPC对象+坐标/服务revision/全20公开与私有source/quote/金币/互斥，更新RX floor；无await到write。正在pending时共享锁保持到最后目标双证或终态。借用已有phase失效和自有zone abort恢复，不新增transport/auth栈。BE→A4只供本entry已write_started操作；旧epoch/zone回调不能触碰当前。未知send/cancel/超时不重发；收到终态前send回调晚失败不能撤已得事实。关闭服务只隐藏，已派发不释放锁。

reset后同角色旧receipt标prior_session，仅历史；新66/67恢复不能回填漏ACK；跨角色历史不携带。全部公共输出深拷贝，SSE中间进度及时发布。真实52/F3不是C7整体拒绝ACK；NPC失效按现有连续性入口进入unknown/conflict并恢复。输入验证缺字段不崩旧open/one查询。

**root集成**：让PetReviveScrollSession继承新mixin，Standalone显式capability、snapshot及唯一API；保持旧owner/lifecycle/BE处理顺序，公共事件必要接线均由root；cipher/cache/价格provider不改。新backend未加载前禁止声称可实服。

## 正常UI接口与边界

T1113仅新增`web/pet-revive-all-ui.js`及对应独立JS窄测，class `PetReviveAllUI(view)`公开sync(state)、event(e)、clear()、paint()、纯get busy、preview()、cancel()、confirm()。root加HTML/加载/实例/事件/共享忙碌接线。DOM前缀`pet-revive-all-`，节点preview/confirm/cancel/summary/targets/status（targets为列表）；复用现有服务面板，不做新菜单栈。

只接显式all_revive能力、完整当前bulk_quote与20槽。一键预览列全部目标槽/名字/级、每只预计费、预计合计、最高总费和当前GP，说明逐只执行/部分结果可能/费率可变/已发不可取消。原Windows标签/声音未验不冒充。页面不自行算provider价格，不改HPMP/variant/GP。可校验后端合计与字段一致性。

预览/取消零POST；确认时重核完整公开20槽、quote、service、epoch/stream/世界引用、金币和共同busy；一个UI UUID、唯一API。忙碌getter仅自身flight/request/unknown/当前pending-conflict-unconfirmed收据，不能递归读取其它busy。外部门用既有petReviveUI的paymentBusy、query flight/intent/flow.pending/uncertain/localUnknown/closeFlight及externalBusy，**不能调用petReviveUI.busy**（root将把bulk.busy并入其中用于其它所有现有操作门）。root会在旧UI事件/paint更新时转发必要新状态；新增模块不改旧UI。

收据需完整元数据与目标固定字段匹配本次请求，状态进展单向；同request terminal SSE先到时晚HTTP失败不能覆盖，旧epoch/stream不得修改当前clock或选择。sync在本entry历史数组中优先找本地未决request后再看latest，不可被别的标签最新操作解锁；旧entry仅terminal+prior_session历史，不补当前ACK。部分进度明确“已观察N/M，其余待同步”；实际异额不称原价成功，HTTP200不能当游戏成功。localclose/cancel已发只隐藏，正常结束可另行新操作但不自动续单。

## 验证与交付

纯模型覆盖真实A4/Lifecycle和BE：两目标、0费每只独立BE、非前缀部分、异额、单总BE、不完整/重复/旧代/换源/额外字段、全20集合、深拷贝与终态。adapter覆盖真实继承one/all互斥、queued source/quote/余额/NPC更改零C7、重复ID/上限、BE/A4两证、超时部分/cleanup归属/旧流、局部查询不受损。UI覆盖完整前像预览取消、足额门/未知等级全体禁用、逐行/异常、SSE先于HTTP/多标签/历史/没有自动补发。只测新增实质边界，不为数字镜像实现。

所有子任务只在各自规定树/文件与独占var工作，遵守其task，保存原失败、命令与SHA；不改root docs/current/contracts/features/index/standalone/公共缓存；不推送/清理别的树。根审顺序集成后做正常隔离Chrome、相关回归、必要完整里程碑回归，再独占准备首个真实C7代表流程及恢复保存观察。完整目标、活动宠vital回退、低余额兼容和Windows/其它等级均保留。

## root集成准备记录

共同基线8e6bca4c，三个独立树已建立并附主聊天，现有Astra/high短期执行者各有单一文件归属。root公共后端待集成修改包括All置于Scroll/Payment之间、Scroll实际write时显式All共享门、all快照/API/能力；新模块未根验前不加载新网关。前端接线补丁暂存在var/t1110-root/frontend.patch，等组件交付后应用，避免提供缺失脚本。

root新正常Chrome场景复用T342隔离static/禁止API/正常LiveConnection框架；框架仅增可选setup/scenario/输出前缀/证据源参数，旧默认不变。历史来源为T1103原report.gz逐解压SHA及完整六口袋；第一版误取不存在final_assets步骤，生成setup时StopIteration、零浏览器/网络，原脚本/失败说明保留var/t1110-root/browser-preparation-01*，改用原quick_item_before_close后生成通过。不得将准备生成或合成场景当实服。

## root有限集成验收

T1111原399ad61e→da96da2b、T1113原2d3fe781→b8507617、T1112原d709cd66→dc891efe顺序集成；原树交付/所有日志逐SHA核同并归档evidence/t1110-bulk-revive-integration。root实际Standalone继承链5项通过，整组复活364项全部通过；日志末尾mock launch_chrome failed是既有故障清理测试预期输出，无真实Chrome启动失败。旧单只严格service keys断言加新bulk_quote，不放宽业务断言。

root正常Chrome使用最终新UI/真实LiveConnection/正常page，10场景通过：完整20槽及两目标/费用和最大值、预览取消、唯一POST和共同资产锁、部分双证不补全、SSE终态优先迟HTTP错误、未明保留、非目标源变化零写、旧entry/stream隔离及430窄屏。原单只默认Chrome11场景也通过；浏览器/独立静态服务均正常关闭、源SHA稳定，未连接18800或游戏API。截图有明确synthetic条幅。

原失败逐份保留：browser01默认沙箱不能绑定随机回环端口，零浏览器；browser02确认零POST，root遗漏old.externalBusy经inventoryTransfer.locked读回all自身锁，改localBusy并补原聚合中唯一未直接列出的petStatItemUI.busy；T1115真实三组件六例独审核同。browser03新增event未加入LiveConnection的当前epoch白名单与派发名单，导致已送合成SSE不进UI，补两个名单；browser04通过。旧scroll JS提取公共actionPaints的旧模块fixture无all实例而抛错，改为与其它新增模块一致的存在时push（正常页构造仍强制存在），旧19组恢复通过，最终browser05通过。没有将这些失败改写为通过。

当前验收不含新C7实服、随机部分结果/税变或保存。T1114复用现有OwnedSession/导航/根认证的600秒有限首次流程正准备，root需在部署加载、fresh全资产和操作权冻结后再执行。

T1116跨层独审用真实纯模型19序列/64快照逐值送实际UI，发现两笔未配对BE时conflict保留第一pending_gold和最新observed_gold，旧UI错误要求二者尾额相等而拒收。28a97cbc仅在conflict允许这两份事实不等，绝不补配A4；原64快照修后全部接受且逐值一致，30 UI组通过。原模型输出/失败/UI旧新源与SHA完整归档evidence/t1116-bulk-receipt-compat。必要完整默认回归已按28a97cbc冻结运行，未机械重跑旧基线。

T1111/T1112/T1113停止树在有限根验后清理：四个原提交（含T1112所接纯模型依赖）逐patch-id与主库保留祖先等价；23件独有ignored产物逐SHA与已提交归档相符，三个bundle的heads/先决对象核验后非强制移除树和精确旧分支。主聊天附件解除后bundle SHA不变、再次verify成功；仅保留活跃T1114附件。完整恢复映射和原附件记录在evidence/t1110-cleanup及var/milestone-archives/t1111..t1113，不依赖可能失效的旧附件ref。未触碰服务或活跃树。

完整默认回归28a97cbc结束：Python8095运行/7明确skip、后续JS/地图/缓存画布全部exit0，所枚举1715执行源SHA稳定，log SHA74dedb760b54f7fc5b8e4466a240976e386e1fc7033d7d7271ee5ea3954250c8。清单按gateway/web/tests/scripts/tools的py/js/html/css/sh枚举，范围不冒充旧1761清单完全相同；原日志/脚本/before/result归档evidence/t1110-default-28a97cbc。后T1114 b00543b1→bac42a48新增有限流程，根10项通过，默认组无需为纯驱动再次机械重跑。
