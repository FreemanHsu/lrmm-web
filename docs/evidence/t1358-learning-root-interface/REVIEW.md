# T1358 · 单3学习root外壳复用边界

**最小方案是只用T1060 make_session生成认证/归属Base，再写有限LearningOwned派生；不要继承T1337的RefinedOwned业务实现。** T1337仅参考anchor、自动恢复cleanup-only、一次完成后恢复和双层prewrite的结构。本轮仅读指定外壳、当前学习flow、T1356及必要OwnedSession/auth纯接口；未导入执行脚本、未读私密loader正文、未执行任何浏览器/HTTP/SQL/VM/服务操作。

当前主库run_target_learning仍只允许4/8，新3由T1357交付；下述是新root外壳设计要求，不称现flow已支持3或已通过真实流程。

## 最小派生接口

1. `build_session(runtime, lease, cfg)`：按固定SHA加载现T1060/auth/filter，调用 `m.make_session(OwnedSession, auth, filter, recovery, a, runtime, lease)`。保留m默认SLOT=2/CHARACTER=1707120702，不复制T1337改slot0/arlen的模块全局值；也不选slot0-pocket8 profile或preparation材料。a必须有lease路径/lease_sha256/runtime_sha256；runtime.driver_source_sha256必须与构造时完整OwnedSession.source相同。沿T1337区分lease.script_sha256绑定旧ENVELOPE与新wrapper_sha256绑定新文件，不能都指向新wrapper导致super认证路径拒绝，也不能省新wrapper本身的pin。
2. `__init__`：fresh完整资产initial/previous、唯一root学习receipt、ownership_anchor、auto_cleanup/cleanup_only、原包起始完整行offset。root报告单独字段，不篡改flow的learning_receipts。业务预算明确12moves/600sec/单learn3/单resync；来源冻结覆盖新wrapper/实际flow/helper/auth/filter及已加载backend证明、当前静态前端，HEAD不能代表已加载源。无需沿用T1337的881配置、880保存、predecessor/CROSS、两phase采购映射。
3. `snapshot(label,state=None)`：取得真实当前state并保存原快照；处理下面三个既有label。不要依赖flow新增事件系统。其它快照仅验证当前归属/已准业务资产，不自动把结果变成已确认。snapshot内不得递归调用自身。
4. `state/anchor/npc300_boundary/close`：复用T1337的独立auth证明与cleanup-only边界，见后文；方法名npc300_boundary是旧Base内部接缝，不代表开放NPC300业务。
5. `prewrite`：同一纯校验同时覆盖write预检与Base.guard实际dispatch；仅dispatch可消费resync或设置可能已发送状态。取消/HTTP未知绝不重试经济动作。Base.guard已回滚recovery/resync_stages/last_move/last_move_before/last_npc/last_npc_before/closing；它**不会**回滚你新增的receipt/anchor/learning计数，不能在continue前随意修改这些字段。首选从已保留请求列表计数，receipt只在真实四证核完时新增。

## 三个快照钩子的顺序

|label|应做什么|不能做什么|
|fresh_entry|先调用Base.npc300_boundary('fresh',None,s)，其用已选择角色与原auth/filter证明adopt；成功后立即anchor(s)，再核057/完整entry/六口袋动态key/noactive/技能3缺失/GP≥4000/无pending战斗及全部资产，最后设置initial/previous|不能先做业务资产门导致失败时失去已证明归属；不能仅有ready就自己adopt|
|learning_result_3|从s.skill_learning.operation独立核唯一已dispatch learn3请求、UUID/epoch/NPC/resource/revision/完整expected及observed，然后只读原包重放49/46/BE/A7与受保护资产；核定后存一个root receipt，后续相同快照只核相等，不重复添加|当前flow在此snapshot**之后**才检查status/四证、并append report.learning_receipts；不能信label或借其尚不存在的记录，也不能把pending/conflict当经济完成|
|recovered|要求已核唯一学习receipt且唯一显式resync；先Base.npc300_boundary('post_resync',before,s)，绑定state轮询记录的accepted latest_proof/latest_state，adopt后立即anchor，再核新完整entry与全部资产/无重放|不能按epoch变大就自己adopt；不能用新4A补旧49/46/BE/A7；不能要求永远initial+1而拒绝原允许manager0→manager1第二attempt|

学习root receipt应绑定唯一请求的完整body（实际dispatch形状含request_id，arm形状无UUID）、body.expected的完整原GP/SP/skills前像和本次before/after。confirmed状态、无prior_session、当前epoch、skill3及`{gold:beforeGP-4000,skill_points:beforeSP,skill:{skill:3,level:0,allocated_sp:0}}`均须确切；dialog必须同NPC、resource267、同request_id、revision=原+1，pending/uncertain均无。实际49/46/BE/A7用本次dispatch前offset与当前snapshot截止的原区间核，不用历史any匹配；保留现redaction规则。完整快照/含浮点received_ms的proof用T1337.json_equal语义；API字段和整数receipt可用严格类型比较，不能用Python bool==int或strict_equal拒绝合法快照浮点。

root_asset_gate必须能辨别学习前/已完成后：若post预检或后续dialog-close看到新的终态但snapshot尚未消费，先走上述独立确认入口或拒绝交root，不能还用学习前预期误拒已合法扣GP；也不能仅据GP变化推断已成功。禁止部分四证时开放close-dialog以外新业务/恢复，未知只允许归属清理。

## 业务白名单必须替换原特化

**新派生仅登录、选角/取消、logout可以按原super.prewrite认证路径委托；其它路径独立完整校验。** 原PATHS不含skills/learn和npc/close，原NPC只认283/300，原move给140段，原resync按guidance计数选pre/post且最多2次。透传它们必然误拒或扩大T1356范围。

- login最多1，body严格select_character=true；select最多1，slot2/name1707120702/type0与真实当前selection_id/epoch；取消或logout任一已尝试后无第二次关闭请求。lease.phase在外层固定此任务，不能利用原else route分支作为任意业务许可。
- move全程≤12且只057/owner slot0。完整actors仅一个，generation为当前权威latest owner；epoch/target字段类型和key严格，沿现navigation/原75运动守卫核合法路径和budget。NPC交互要求真正stationary、position_valid/无resync标记、cell==target，不能只看pending已清。旧hint `[89,118]`只是规划提示，必须由fresh唯一NPC267/near证明实际操作目标，不把历史坐标当依据。
- npc/open最多1、resource267/当前唯一可见near实体；等价于菜单路径首1。npc/select只按已确认顺序53→72→84→121，每个恰好一次；body完整epoch/npc_key/resource/revision/choice/dispatch UUID，当前dialog提供唯一对应option，A7绑定本次request/实体并递增revision。不得允许generic201、其它菜单/283transfer/300guidance/任意返回菜单。
- skills/learn最多1，skill=3、预检完整candidate去cost后与body严格相同；cost精确4000GP/0SP，旧skills无3，预期包含全部技能行和当前GP/SP；dispatch生成新canonical UUID且全请求未用。实际公共学习仍为专用/api/skills/learn，不能转成npc/select201。
- npc/close最多1，正常确认后精确当前dialog request_id/epoch；无其它字段、不能关闭不归属对话。若根想允许未知时本地对话关闭作为cleanup，必须单独明确范围；T1356主体建议未知直接正常logout，不发新的泛化业务。
- resync最多1，只在唯一四证confirmed、对话已关闭、硬刷新零POST已核之后；严格epoch body，无UUID。**独立**按post_resync建立recovery记录（before、完整行metadata offset、closes、origin_close），不要调用原guidance resync分支。只在dispatch设置recovery/resync_stages；若继承guard在continue前abort可回滚，进入continue即保守保留，不因HTTP晚/失败撤销。
- 所有业务写前重核600秒时界、lease/source未变、精确身份/epoch/retry/entry_generation/transport、无记录错误/不确定/自动恢复。时间到可清理归属连接，不重新login/learn/resync。不把硬刷新算恢复次数，也不让硬刷新发POST。

原send_budget仍有用：owner移动72、菜单及学习A6、恢复只100/105与合法空heartbeat；分配48、施放98、任何购买/卷轴/宠物业务为零。固定路径产生五个只读菜单A6与唯一学习A6，不能把600秒/12moves当协议允许任意额外A6的理由。

## 恢复、资产失败与正常退出

T1060 Base.state已有recovery.auth_progress，要求当前metadata/旧关闭到新accepted状态；它的public epoch和attempt/last_close需分开。新wrapper明确expected_map='057'/expected_character='1707120702'；保留一次真实manager0例外及其完整关闭证据，不能自己增加尝试次数。Base.npc300_boundary(post_resync)还核最新accepted binding（mode/epoch/retry/phase/ready/connected/entry_generation/transport/map/name/type/entity）及event水位，不允许flow传任意after自证。

沿T1337：auth adopt后立即anchor，后续asset失败仍只允许cleanup；cleanup调用npc300_boundary('fresh'/'post_resync')只做认证与anchor，不再运行失败业务资产门。close在已有显式恢复未accepted时只读等≤40秒（仍经state观察actual closes），之后只原Base.close；不再resync。自动retry变化/非online时以最后可信anchor启动auth_progress watcher，设置cleanup_only，确认归属后只logout，不能恢复学习或继续菜单。没有gate/transfer授权，新派生应拒绝transition或所有057→其它map；不要复制T1060的NPC283/地图ROUTE认领作为逃生通道。

Base.close保留selection阶段cancel、已证明online/logout、终态offline完整清理检查。它要求logout后epoch=已拥有public+1，retry相同，world/pending空，latest空，ready=false，zone/handoffs清零，last_close为实际attempt及准确roles。不能直接调用更宽的OwnedSession.close代替。非归属/未accepted/未知map仍拒绝操作并报告root待处置，不盲目close其它会话。root finally必须在flow的最终snapshot/资产失败时仍调用该清理，并独立封存原包/源/失败；原failed不能因清理成功改passed。

## 裸全局与当前flow缺口

现T1060 Base.close的两处evaluate使用裸worldPreview；它们通常在state已可读后运行，不能据此断言必然抛错，但T1356要求新路径统一window.，应在**新wrapper**等价覆盖关闭evaluate表达式，不修改旧冻结脚本。T1337自己的主等待已经window.，不能复制其slot0业务对象和旧源pins。

当前run_target_learning第288、307行等待裸skillLearningUI/npcUI，第311行resync evaluate裸worldPreview；旧run中的128行裸worldPreview等待属于旧skill2学习/分配/施放路径。本次新单3不调用旧run。`window.worldPreview?.live?.ready`等适合初始化/刷新等待，`window.skillLearningUI`/`window.npcUI`用于新路径所有公开对象；不能只修页面goto等待而遗漏硬刷新后的等待。当前target flow本身尚没有T1356硬刷新步骤，且targets仅4/8、stable_assets遗漏MP/budget与原宠raw；这些是T1357合同明确待交付，不把当前状态冒称新3回归，也不能由root以旧宽assert_target_assets替代新helper。待T1357冻结后再按实际snapshot时机/完整原entry/helper接口组合核验。

## 有限结论与来源

只需新薄wrapper，不新driver/认证；认证复用条件明确，业务必须收窄，三个label的独立认领与receipt校验顺序是本次最关键接入点。没有本次fresh/学习/保存事实。原活动宠债、全局生命回退及真实效果收益均不在本流程消除。

来源SHA、函数位置与旧specialization静态检查见source-review.json；此脚本只AST/文本，不导入root脚本或私密loader。完成有限研究后停止，root负责写新wrapper与后续窄验收。
