# T1135 · slot0 口袋穿装的最小复用建议

只读结论：复用既有 OwnedSession + root make_session 的认证、双重dispatch检查、metadata恢复及精确close；只新增穿装动作/三证/资产差异的有限组合。**不要运行任一旧main/run。** 本次未实现驱动、未导入执行外壳、未跑测试或访问HTTP/进程/SQL/浏览器。历史758的袋23/3709×1/36000、口袋5/1318/Lv200只是候选，必须重新fresh核八宠、全背包、profile与真实来源；地图以fresh原66为准，历史末态是111，不是057。

## 直接可复用的接口

|来源及签名|前置与用法|
|---|---|
|`live_owned_session.OwnedSession(page,out,report,*,extra_sources=())`；`source_hashes(extra_sources=())`|root先核自有deployment/lease/offline。冻结全部导入browser/var外壳/auth/metadata与产品源。`snapshot(label,state=None)`保留真实前后像。|
|`OwnedSession.select_owned_character(slot,name,*,label='login')`|只用`0,'arlen1707'`；从fresh offline进入正常选择，不建角色。由root子类实际guard鉴权。|
|`t1060_root_runner.make_session(base,auth,auth_filter,recovery,a,runtime,lease)`|`base=OwnedSession`；a提供lease路径及lease/runtime SHA，runtime有driver_source_sha256和offline_state。复用内部`initial_auth(s,cleanup=False)`、`adopt(s,attempt)`、`exact(s,ready=True)`、`state()`、`write/guard/close`。鉴权原件AUTH/FILTER路径和SHA已在该文件冻结。|
|`OwnedSession.write(path,expected,action,*,fresh=False)` / `click(selector,path,expected,*,fresh=False)` / `wait(predicate,timeout=40)`|正常页面选源/目标/取消零POST；唯一confirm用fresh=True让UI生成UUID。root `prewrite(path,body,s,*,dispatch=False)`在调用前和真正派发前各核一次；未知不重试。|
|`t1091_metadata.metadata(path,offset,after_id,current,*,max_bytes=2097152)`；`t1060.complete_offset(path)`|沿T1114显式以partial绑定16MiB有限上限，不能照抄旧2MiB恢复读数；offset须完整换行边界。初始auth专用filter仍原2MiB，不声称这项绑定扩大了它。|
|`test_quest2_return_submit_live.auth_progress(s,events,closes,*,start_epoch,start_retry,origin_close=None,extra_available=True,goal='online',expected_map='017',expected_character='1707120702')`|必须显式传fresh/恢复前地图和`arlen1707`；复用原唯一manager0→1例外及真实完整前驱close。root已有state()记录每次proof，accepted后才adopt，不从新快照自行推断所有权。|
|`npc300_guidance_flow.entry_proof(rows,state,character_profile='slot2-pocket6',roster_baseline=None,*,roster_baseline_epoch=None)`|显式`slot0-pocket8`：核Lv200/type0/arlen、八个完整口袋120B、66/68/43。仅fresh/恢复后新枚举；穿装同entry之后不能要求初始68仍等当前库存。恢复后的目标有合法装备变化，不能将穿装前全八raw直接作为roster_baseline。|
|`quickbar_member_item_flow.packet_rows(raw,offset,end)`；`test_pet_target_live.snapshot_rx_prefix(s,rows)`|前者完整换行、最多8MiB原RX窗口；后者严格同epoch、有序有限时钟、截至snapshot。保留原行，不按payload/时间通用去重。`complete(s)`、`writes(s)`可直接复用作完整屏障和zone计数检查。|
|`test_map113_live.assets(world)` / `test_pet_target_live.full_assets(w)`|完整经济/成长/技能/任务/44/合成技术/全部宠decoded投影基础；必须另保留raw120B、SHA、origin、generation/revision、全部14stats。不能只用stable_assets（默认剔主人MP）或protected（会清除HPMP/timer）。|

## root外壳最少适配与调用顺序

1. 采用**当前**t1060模块的可配置SLOT/CHARACTER与make_session；不要沿T1114的`loading.m`直接拿到`var/t1060_root_runner_before_t1068.py`，该历史版本select写死slot2。新root wrapper只配置slot0/arlen，并冻结新的穿装scope/budget。当前t1060的`slot0-pocket8 + route`仍要求旧preparation归档且只许003/057，不能继承到111。最小做法是新的root专用`CHARACTER_PROFILE/lease.phase`标签（如slot0-pet-equipment/equipment），八宠业务准入另调用既有profile helper；只delegate认证/取消/退出到base prewrite，穿装与完成态resync由新scope精确检查。这是建议，尚未运行验证，不冒称旧route许可。
2. 开始前冻结metadata和raw offset，调用正常select，wait完整原入图，走root fresh鉴权边界，adopt/exact；八宠/全资产成为本次基线。补核完整4A/46/44与生命周期，复用现有原parser及46唯一已证脱敏双捕获形状；npc entry_proof本身只涵盖66/67/68/43。历史758不能拿来套本次1800秒timer窗口或直接操作。
3. 正常源/目标控件预览→取消（零请求且资产不变）→重新选择/冻结八字段→唯一4F；只认真实85删除袋源→4E目标item/actual duration→BC actor10+slot和同意图收据。没有NPC open、GP支付或移动步骤。保存各包before/after和原字节/序号依据；HTTP200不是确认。
4. 完整确认后正常硬刷新：记录请求数和writes前后相同、epoch/entry/transport不变、完整资产及终态收据不降级。可复用OwnedSession原页面reload/state/snapshot，不调用HandoffFlow.refresh（硬编码quest DOM/收据）。
5. 唯一**完成后**resync沿T1114_root_runner03.build_session中的模式：前置要求本次pet_equipment_operation confirmed且完整三证、计数唯一；dispatch冻结`recovery={stage:'post_resync',before,offset,closes:{},origin_close:{epoch:context.attempt,complete:True,roles:['login','manager']+['zone']*zone_connections}}`，标记一次预算。exact body `{epoch}`正常live.post，wait新完整entry；Base.state/auth_progress验证后，调用既有`npc300_boundary('post_resync',before,after)`采用已证明context。恢复只允许64/69，无4F重放，旧收据仅prior_session。
6. `RootOwned.close()`正常退出，并验证epoch+1、retry、空world/latest/pending、zero zone/handoffs与精确last_close角色链；初始selecting异常走唯一正常cancel。清理允许在期限/资产核验失败后关闭已证明context，但不重复close。T1114的正常完成恢复模式**不等于自动业务恢复的cleanup归属**：若唯一4F后自动重连，不能猜adopt或再resync；root应沿已有自动恢复cleanup政策单独绑定本次已派发完整body，不扩业务。

## 八宠与九timer：可复用部分和不能套用的假设

`tree_handoff_flow.asset_observation(initial,previous,state)`可直接用于**穿装前、无业务变化**的当前八口袋窗口。它不固定六宠，限制单次1800秒、原14stats、同entry raw/generation严格；跨entry仅storage_pet.matches_transfer_record默认readdress=False的96..99。库存timer从**initial权威值**累计elapsed+5（不是上次轮询间隔），正值单调。另叠加npc300_recall_preparation.TIMERS的九地址：pocket0=940、3=1411、4=1412、7=1050、8=4225、12=1051；equipment1=9315、3=9001、11=9485。不能只按item白名单允许迁槽；3709袋23不在这九timer豁免中。

**两处已证不能直接调用：**

- tree asset_observation内部validate_pet要求当前所有PetView字段==收到的原67、revision0/provenance packet；4E/BC派生的目标会被拒绝，库存删源也会被拒绝。不能为通过比较改写真实raw或把派生current伪造为新67。
- test_pet_target_live.preparation_frames/preparation_lifecycle只收旧召回控制和active BC<3，漏4E/4C/3D/4B及口袋BC10..29。它们可核fresh旧型枚举，不能直接证明穿装后的完整生命周期。复用snapshot_rx_prefix+真实PetLifecycle/OwnerPetSession与T1130逐包observe，在有限组合中显式加入新四opcode/口袋BC；不造第二套状态机，不倒推skill_rx_seq为原包事实。

穿装后最小比较层应先用原三证确认**仅袋23单件删除、目标一装备槽与真实BC全部统计/synergy改变**，再对比较副本中的这一组已解释字段单列核验，其余七宠/经济/成长/技能任务/九timer保持原保护；保留完整真实前后raw与差异。恢复新的目标67只接受已观察current字段的精确序列化结果；全120B其余字节和非目标raw仍严格（跨entry只既有96..99）。新目标1318口袋装备timer不能借旧active543三3709豁免；若真实3D/新67出现时长差须有单独精确证据。任何HPMP下降保留逐包事实，不称自然回复或持久性修复。

旧T1114 flow.current/selection/asset_observation/run固定slot2、057、6宠、两38/C7/45396GP/12move/NPC28；HandoffFlow.recover固定017/任务路线；npc300_recall_preparation.current固定003/召回准备。均不应调用来完成本次业务。首批只做当前口袋穿装，不学习、回城、召唤、召回、买物或卸装。若fresh出现活动宠，不能静默用八口袋helper接收，也不能自动召回；应由root按合同显式审定对应前件。
