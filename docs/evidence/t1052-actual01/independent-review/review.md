# T1052 actual01 独立根审

结论：这次唯一 F1 主人3704用药、硬刷新零POST、一次恢复后源数量保持、正常关闭可分别认定为已观察事实。原报告仍为 `failed / AssertionError: Non-vital opaque pet bytes changed`，没有改写、没有补执行、不得重用药。受保护资产及全部八宠原120B记录中，逐项分类后无剩余未分类差异；这不是全局宠物生命保存通过。

## 原件与独立方法

- `/Users/jun/Repos/lrmm-web/var/t1052-actual01/report.json` SHA256 `c428f1d54ac0f6926dbeffe20d6dc27b3b8bfba2f68d38018dd6db4de6242874`。
- 同目录 `packets.ndjson`：150行，SHA256 `9ccd41958b621b4ef75c95ddf9fa68fbaf6bc83d921ceabe255c4b5e93970c49`，与报告 raw_sha256 精确一致。
- 独立用原 `entry.map_entry/pet_entry`、`gameplay.inventory_entry/inventory_delta`、`PetView` 解析报文；按每个快照的 epoch/bridge_ms 截止回放66/67后BC/BD，主人及三活动宠全部14项属性逐快照匹配。稳定资产投影另逐字段比较，八宠120B另逐字节核验；没有调用新放宽的flow。
- 初始认证用报告保存的原metadata事件重新计算 pinned T1033 auth_boundary，结果与原proof完全一致。未访问外部journal、HTTP、实服、进程或凭据；只写独占tmp。审查结束重新核SHA，原件不变。

## 唯一入口与消耗证据

原请求严格为 login → select(slot0/arlen1707) → use-stat → resync → logout，共5笔，均HTTP200；五个guard窗口的请求计数依次0→1…4→5，errors=[]。

正常选择记录为 single owner，epoch732/entry_generation4、actors=[slot0,generation0]，F1绑定 `{kind:item,id:3704,caster:0}`，page0。冻结flow源码通过正常Digit1和唯一F1调用进入生产sender，没有直接构造额外药品请求。真实输入归属由该冻结代码、选择快照、唯一guarded意图共同支持；没有伪称抓到原按键或发送84字节。

- epoch732原66：packets第37行，map003，arlen1707/type0/entity22。主人HP/MP/max=39543/915/39543/915，完整player字段在恢复后仍精确一致。
- 原8份67在第39–46行，原完整68第47行；均与fresh快照原记录/完整库存精确一致。槽18 first3704普通源八字段完整、count983。
- 唯一use请求ID `92fc709f-5290-43cc-865e-ef4b924fd65e`，冻结slot18/count983及五个零附加字段。
- 第73行 `BD actor3 stat10 value39543`，第74行唯一85完整更新slot18/count982；均在before_use→result时间窗。先BD后85，与当前ID的confirmed/source=true/stat=true/value39543收据一致。
- 用前仅zone:send:100=1和105=1；结果增加且仅增加zone:send:132=1。RX归档不含原84；发送证据是精确HTTP意图与网关132计数差1，不把wire当作携带request_id的因果票据。
- 满HP仍消耗1件的本次事实已证；数量不是乐观前端更新。无购买、替代药、移动或宠物用药请求。

## 硬刷新、恢复与正常关闭

硬刷新仍epoch732/entry4；slot18为982，inventory_operation与结果收据完全一致，zone发送计数不变。请求总表和guard窗口中没有reload产生的额外POST，原 `hard_reload_zero_POST=true` 与这些独立比对相符。快捷绑定保持3704/caster0。

唯一resync发生于已确认用药之后。epoch733/entry9恢复，transport记录原732完整关闭，roles=[login,manager,zone]；无额外认证重试。新66第119行、新8份67第121–128行、新完整68第129行再次解析匹配恢复快照。新完整68的slot18为982，其余源字段不变，因此本次恢复后消耗源数量保持已证。733及最后快照只有入图100/105，无132、无重放。

最终唯一logout后epoch734/retry1/offline，ready=false、connected=false、world=null、latest=[]、pending=null、zone_connections=0、handoffs=[]；last_close精确为epoch733/complete=true/roles=[login,manager,zone]。normal_close_verified=true、ended_offline=true、root_action_required=false，与终态独立核验一致。没有cleanup_error/archive_error。

## 资产与计时差异分类

结果阶段相对fresh稳定资产唯一变化为slot18 count983→982。硬刷新/恢复前除该消耗外，仅活动宠HP/MP的原BD变化。

恢复及最后快照稳定资产差异仅：

- 背包时效：slot0/item940、slot3/1411、slot4/1412、slot7/1050、slot8/4225、slot12/1051，均减6。
- 主人装备时效：slot1/item9315、slot3/9001、slot11/9485，均减5。
- 活动pet0:0/resource543，equipment_slots=3，三装备均3709，三个duration均35056→35051。
- slot18消耗1件；活动pet0:0的HP观察变化。

九个库存timer均属于既有T489/EXISTING_TIMERS精确profile，保持正值且单调有界；fresh到recovered快照相隔5.920秒，所有减少满足既有 elapsed+5 上界。三件3709符合T930已证的活动543/三3709/profile、跨entry正值有界下降，原67记录104..107/110..113/116..119 u32与解析duration逐一一致。此为有限计时观察，不扩大成保存时钟或到期机制通过。

八宠原始120B逐字节比较：只有0:0的offset82/83（HP字段）及104/110/116（三装备duration低字节）变化；其余115B保持。其它七宠完整120B均相同；所有record92..99此次均不变，不能把失败归因T373的不确定packet96字段。完整player、GP/经验/等级、技能/点数、任务、合成技巧与原44保持；口袋五宠全部属性/活力/装备和原记录保持。没有未分类的受保护资产或宠物opaque byte差异。

世界其余变化为新入图clock、epoch/entry绑定元数据、完整68库存原文、远端怪物/NPC位置与观测时间/代际等。map_collision只有epoch/entry_generation变，地图数据不变；主人效果内容不变，仅skill_effects epoch变。此处没有宣称整个world对象逐字节不变。

## 活力观察与保存边界

|对象/属性|732原67|fresh快照|恢复前快照|733新67|恢复快照|
|---|---:|---:|---:|---:|---:|
|pet0:0 HP|13046|13056|13066|13066|13076|
|pet0:1 MP|712|731|750|712|731|
|pet0:2 MP|712|731|750|712|731|

732 BD第64–66行给出13056/731/731；第77–79行给出13066/750/750。733第147–149行给出13076/731/731。各值都由新67+后续BD解释，所有保存步骤均独立回放精确匹配。

因此pet0:1和0:2的MP在恢复快照相对恢复前下降19，而且新67自身为712，不能把这次主人药品闭环推广成活动宠活力持久化通过。pet0:0 HP没有同样下降也不证明全局保存正确；没有SQL、真正保存ACK、登出后另一次重新登录或Windows对照。本次只能保留入口/刷新/恢复源数量保持及独立活力观察，`vital_persistence_verified=false`应维持。

## 原失败与源码稳定

原flow允许活动宠HP/MP原文字节及packet96字段，却未分类三件3709 duration字节104/110/116，于recovered_assets观察时先行停止，尚未写出recovery_raw和最终完整flow通过字段。独审补解析新66/67/68说明这批计时差异有既有依据，但不能回填原report为passed或声称未执行的最终flow步骤已执行。

原记录source_hashes_stable=true；本次复核时523个冻结source路径均与报告SHA匹配，current_source_changed=[]。后续另一个agent修改离线flow不应倒写该历史稳定性，也不应改原失败报告。

可复核材料：`/private/tmp/t1052-actual-review/analyze.py`、`analysis.json`、`classification.json`及对应日志。独立分类结果 `unclassified_protected_assets=[]`、`unclassified_pet_raw=[]`。
