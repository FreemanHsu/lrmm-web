# T1468 · 主人强击术2/lv7 → 自有出战宠

本批共同基线为本合同提交；前一产品314f9557（M静态599b64ff已交付）。原证T1466、接口复用T1467、选择依据T1465。仅固定2lv7，不改变原主人自用2、宠18或主人治愈6；不用第二账号，不召宠、不买物品、不重学/分点。root唯一实服/SQL/公共接线/缓存执行者。子任务沿既有gpt-6-astra/high上下文，仅独占var候选及有限离线检查，无现场权限。

## 固定事实与边界

T1466原归档37窗、原数据行及T697已信任完整行核同：60MP、切比雪夫距离8、主人共享4500ms冷却、配置持续4500ms/effect2；requireSP60不是施放再扣SP。两mask t1110000允许主人kind3→同owner宠0..2的relation2。普通存活/完整/权威静止宠可选，资源禁止位与地图射线仍由服务器判定，不称所有宠都能成功。

原11B98固定caster3/skill2/target活动槽0..2/当前主人entity/同连接私有identity5B。entity限99可相关0..1023；HTTP不能传私有identity、任意caster/profile/raw。99匹配caster3/skill2/冻结槽及主人id，尾2B不读、不作伤害。9A排除施放者，不要求own9A。

宠ApplySkillEffectiveTime只写内部effect槽与expiry，已核分支无属性发送；start45本路径仅target kind3。结果只可到`result_observed`，须匹配99(1)+主人写后相邻权威恰扣60MP。`effect_observed`恒false，不叫confirmed，不建立宠效果表/倒计时，不播放旧自用假动画，不以恢复67/主人66/45补ACK。覆盖、效果强度、结束、保存与Windows仍欠；活动宠HP/MP回退债务保持。

## 冻结公共接口

新`gateway/owner_pet_positive_intent.py`提供固定codec、profile常量及纯模型（无需额外codec文件）：

- `PROFILE={profile_id:'owner2-level7-own-pet-v1',skill:2,level:7,target:'own_active_pet',mp_cost:60,max_distance:8,cooldown_ms:4500,duration_ms:4500,effect:2}`。静态常量不是能力；session默认provider返回None，root从T697原已信任2lv7行及T1466独立关系证据明确启用，旧self provider形状不变。
- `owner_pet_positive_request(entity_id,target_slot,identity)`返回固定98，identity仅bytes长度5；没有可传skill/caster的参数。
- `OwnerPetPositive(request_id,target,barrier,*,mp,max_mp)`；target精确六字段 `{kind,id,entry_generation,generation,resource,level}`，kind0..2/id0..1023/代次正安全整数/resource1..65535/level1..255；预览MP60..65535且≤max_mp。
- `public()`精确业务字段 `{kind:'owner_pet_positive',request_id,skill:2,level:7,target,expected:{mp,cost:60},status,mp_observed,result_observed,effect_observed:false}`，已收到匹配99才增加`raw_result`。`result_observed`布尔表示已收到匹配回复；同名终态仅raw1与MP双证齐全成立。模型不暴露私有身份或99尾。
- `observe_stats(values,sequence)`只接主人stats字典；`observe_alarm(parsed99,sequence)`接现skill_cast.skill_alarm形状；`observe_other(sequence)`只推进其它实际RX水位；`finish('unconfirmed'|'conflict')`；返回当前终态或None。单一严格递增RX水位，sequence≤barrier/已消费序号无证且不修改；坏新输入原子。终态不可被改写。
- 主人自然MP上升可推进基线，不算消费；只有第一次相邻下降60算证。不同下降/第二次下降/maxMP变化冲突；未消费前同值更新合法。错误99槽/技能/源不算证；匹配非1在无成功或消费前缀时unconfirmed，有消费/成功前缀时conflict。无failed/rejected/resisted新分类，无退款/自动重发。

新`gateway/owner_pet_positive_session.py`类`OwnerPetPositiveSession(PetHealSession)`，root将FireballSession基类接到这一层。方法名冻结：`_owner_pet_positive_profile`、`owner_pet_positive_capability_view`（精确PROFILE或None）、`cast_owner_pet_positive`、`observe_owner_pet_positive_owner(body,before,after)`、`check_owner_pet_positive_continuity`。init/reset/idle/finish/owner stats/99 hook仅处理自身active，否则super保持旧链；私有辅助名可自主确定。

沿`world.skill_operation`和原`skill_operation`SSE。session补`epoch,started_ms`及历史时`prior_session`，保持原skills事件习惯，不开第二事件管线。新能力字段`owner_pet_positive_capability`在state；不扩self_effect_capabilities目标。

POST `/api/skill/owner-pet-positive`严格 `{epoch,request_id,expected:{skill:2,level:7,mp},target:<六字段>}`。root GameClient固定sender `send_owner_pet_positive_guarded(entity_id,target_slot,guard,on_write_started=None)`复用私有`_send_self_skill_guarded`，身份/socket捕获与真实无await write callback；on_write_started不是HTTP可选参数。

## 发送与连续性

共享主人`skill_intent/skill_context/skill_requests/skill_rx_seq/skill_cooldown_until`、request_lock及全部业务互斥。不是宠物caster/CD。跨类别ID和256容量必须在实际request_lock内核；旧技能不能复用新ID、新技能也不能复用宠target/positive或旧skills ID。同ID精确同意图/同角色只返回原收据。

预约与实际write guard两次核同：epoch/client/world/zone/entry/owner_pet_context，角色slot/name/type/entity，完整skills唯一2lv7、主人存活/expected MP、可信profile、完整库存/GP/SP/所有宠和owner effects前像，目标六字段与PetLifecycle/current PetView一致、存活/current stats。主人/目标权威cell==target、position_valid、无requires_resync/攻击运动污染且≤8格；不自动接近。不能把口袋origin当current active记录；不能要求未知宠effect2为空。写锁前改变任何必要前件则零98。

guard只排其他操作，不递归拒自己预约；实际write callback重建纯模型/RX floor/started_ms，并保守占主人4500ms CD。queued预约本身不扣MP/CD。发送可能已写后异常不得按退款处理；3秒有界发送/回复等待复用旧链。仅自身旧zone可触发既有未决恢复，新entry不被旧timer/回调中断。未决/冲突封历史并锁业务，恢复不补旧ACK。

每个owner/pet实际包先由原权威reducer投影，再按前后完整状态更新连续性。主人MP只由纯模型核；主人及宠自然HP/MP上升可按真实BD/BC逐步重放，但不能归因强击。目标宠MP下降、非vital/synergy/身份/装备/技能/资产意外变化、死亡撤回换代等停止，不通配归一。其它宠的已证自然更新不能被误当目标证；原66/67仅新快照，不证明持续。正常result_observed之后不冻结后续权威状态。

## 正常页面与协作归属

`web/owner-pet-positive-ui.js`类`OwnerPetPositiveUI(view)`沿PetHealUI的view（live/getTarget等按实际现view）及显式`ownerPetPositiveGate`；公开`sync(state,stream)`,`event(event,stream)`,`clear()`、只读`busy` getter、`select()`,`confirm()`,`cancel()`,`paint()`。只读完整当前能力/世界，独立I区块；DOM前缀`owner-pet-positive`，节点target/select/confirm/cancel/preview/status/results。选真实活动宠→预览名称/槽/60MP→取消0POST→唯一确认；MP或目标变代使预览失效。状态文案“已收到成功回复，主人消耗60 MP；宠物增益状态暂不可确认”。未决不可取消成退款；旧HTTP/SSE不降级、不挂到换代宠；刷新不重发。

root拥有client.py、Fireball基类、standalone provider/state/API/成功owner reducer钩子/packet-end连续性、index/world-player init/hydrate/事件/clear/双向busy/actionUIs、脚本测试与docs。新UI gate覆盖既有动作但不递归自己；旧快捷栏技能2继续self，首批不隐式改目标或新增快捷绑定。

T1469仅新pure/profile/codec文件与独立单测；T1470仅新session与独立真实Connection/harness检查；T1471仅新UI与独立JS检查。候选写各自var，主agent顺序审查拷入；独占输出，不改公共源或缓存。三任务接口以本文为准，有冲突及时报root，不自行扩族。

验收聚焦真实公共组合：MP与99双顺序、自然上升后消费/错下降/错target/旧RX/缺证/45无效、当前与queued换代零写、共享ID/CD/锁两个方向、旧self三证及PetHeal保持；正常隔离Chrome I取消/唯一确认/历史/旧HTTP/换代/刷新。root未来实服复用既有角色施法/完整资产/恢复框架作窄模式，不造另一套登录驱动；fresh独占租约及有限执行合同另立。当前未授权子任务或创建真实lease，历史866不直接作为发送依据。

接口澄清：UI busy沿现PetHeal只读getter，避免公共actionUIs把函数当忙；纯模型冲突前最新匹配非1可覆盖raw_result，成功前缀仍保留作conflict依据，终态后任何字段不再变化。root负责PetTarget/PetPositive旧入口锁内拒新主人请求ID的反向门，不能仅靠api_post锁外检查。
