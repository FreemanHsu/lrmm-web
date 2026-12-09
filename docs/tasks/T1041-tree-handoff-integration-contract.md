# T1041 · NPC251 完成交接公共接线合同

主agent公共合同；共同代码基线8679a947（含已审T1040），以本合同提交为派工基线。T1035是原协议/隐藏语义依据；T1040纯模型已主审，不能等同可玩入口。T1039实服操作已结束，保存离线审查另行收束。所有子任务默认无网络/实服/服务/共享缓存权限。

## 玩家流程及证据边界

017当前可见神树251、fresh完整任务2 state2且完整资产/静止/距离/共享空闲资格满足时，正常任务面板显式“向神树询问后续”→本地预览→一次确认A6 choice1。取消零POST；不先普通open，不发choice0。旧menu_allowed、旧任务领取/提交保持。精确单项A7只标reply_observed，其它合法同NPC回复unexpected_reply、仅文本无选项。未决不自动重发。所有结果hidden_count=null、hidden_write_verified=false、persistence_verified=false。

本批每个可信角色/profile一旦may_have_sent，禁止新request_id重试；这是本批网页防误重放边界，不是原服一次性规则。原服重复累加事实保留，主动重复新意图仍为后续范围欠项。新entry解除一般业务的旧源隔离，不解除该功能重复保护。不得把隐藏保存未知变成全客户端永久锁定。

## 公共HTTP与状态

`POST /api/quests/tree-handoff`精确六字段：`{epoch,request_id,npc_key,expected_resource,revision,baseline_digest}`。epoch/revision严格非bool安全非负整数，request_id规范UUID，npc_key为实际5:0..63，resource严格251，digest64位小写SHA256。revision为本功能候选修订，不是dialog revision。客户端不传隐藏值/角色/路径/choice/map/奖励。

`state.quest_handoff`及同名SSE的state字段：
`{profile:'npc251-tree-handoff-v1',available,reason,candidates,operations,storage_fault,blocks_actions,prevents_repeat,revision}`。
候选为上述请求去掉request_id的五字段，最多64项；无完整当前资格时空数组。available仅指至少一个当前可预览候选。revision在候选前像/实体对象代次变化时推进，同值ABA不复用。

operations是当前可信角色最多16条本地历史，按准备顺序。每条是T1040.public字段，加`original_epoch,entry_generation,npc_key,candidate_revision,baseline_digest,operation_revision,journal_revision,delivery,reason,prior_session,storage_fault`。delivery为prepared/not_sent/may_have_sent；后者绝不降回not_sent。当前源pending/不确定用blocks_actions阻挡共享业务；历史prevents_repeat不作为全局busy。无可信当前角色时operations=[]，不串角色。隐藏三字段始终未知。

同角色同request_id先比较耐久完整六字段envelope：同义返回旧投影、零A6；异义拒绝。该查重在当前候选门之前，但在可信角色绑定之后。HTTP200不是结果，SSE终态先到后晚HTTP不能覆盖。

## T1042 journal独占范围与接口

仅新`gateway/quest_handoff_journal.py`、`tests/unit/test_quest_handoff_journal.py`和任务记录。复用AtomicJSONStore；不改通用store/奖励journal，不读实际runtime文件。固定profile独立aggregate目录和文件；宿主传固定程序路径，HTTP不能指定。一个运行目录只绑定现有同一部署/账号约束，切账号隔离另为宿主责任，不保存凭据。

`QuestHandoffJournal(directory)`：新目录按owned/no-symlink规则安全创建并持久初始化；已存在目录却缺文件、损坏、替换、CAS/写失败均锁存拒绝，不修复/重建/清空。源自T1041提案的设计可以复用，禁止复制奖励业务假设。

上限：64角色、每角色16条记录、aggregate 8MiB，单baseline规范ASCII JSON<=64KiB；每次prepare预留本记录32KiB终态增长空间（容量不足写前拒绝），原A7<=1000B。无历史淘汰。严格JSON和所有整数字段非bool安全范围；固定schema/profile。可信identity精确`{slot,name,type}`，复用项目现有同三字段合法范围原则；同tuple删除重建仍保留防重，身份digest只作本地namespace，不作为服务器身份认证。

方法返回深拷贝，具体私有存储字段可由实现选择，但公开接口固定：

- 属性`faulted`、`epoch_high_water`、`revision`；`advance_epoch(epoch)`不允许回退，同值幂等，修改必须耐久。
- `records(identity)`返回该角色本地record数组；`lookup(identity, request_id, envelope=None)`不存在返回None，给定envelope异义则ValueError。同义不创建/修改。
- `prepare(identity, envelope, *, context, baseline, sequence)`：context精确`{entry_generation,map,npc_id,npc_cell}`；map017/id与key一致/cell严格2个u8；完整baseline仅宿主供给，规范digest必须等于envelope.baseline_digest。sequence严格RX水位，纯TreeHandoffIntent pending初始receipt。record保存identity/envelope/context/baseline/receipt/delivery/reason/revision及可选raw观察；重复同ID同义只读返回，异义拒绝；已有may_have_sent任何ID拒绝新prepare。prepare的epoch必须等于当前已推进高水位。
- `mark_may_have_sent(identity, request_id, *, sequence)`：仅本实例新prepared、未seal、当前高水位的记录可转；水位不回退；同步耐久后返回新record。重复调用不授予许可（ValueError），不能靠loaded记录再次发送。
- `finish(identity, request_id, *, status='unconfirmed', reason, raw=None, sequence=None)`：只允许unconfirmed、reply_observed、unexpected_reply；后两者须may_have_sent且提供新水位原A7，用T1040相同纯解析重建验证精确结果，不相信外部自报成功/隐藏值。unconfirmed无raw；若原delivery prepared，封not_sent。已有终态只返回旧record，不能改观察/撤may_have_sent；所有理由为有界字符串。收据保留原初始/写水位。
- loaded prepared/pending在启动时耐久封not_sent/unconfirmed/restart_before_write；loaded may_have_sent/pending封unconfirmed/restart_after_maybe_write。已终态保留。任何loaded记录不得续发；原namespace/记录和epoch高水位不回退。底层存储启动/写失败不得声称旧cache代表磁盘，宿主公开保守storage_fault并阻止发送。

宿主只在真实Connection写锁内完整复核后调用mark，成功后立即同步标记内存T1040 marker，无await/emit/回调，随后唯一write。journal不负责网络和shared锁。实际发后错误不能改not_sent。标记方法故障亦按可能已标记保守封锁，不能重新new store重试。

## T1043 UI独占范围与接口

仅新`web/quest-handoff-ui.js`、`tests/js/test_quest_handoff_ui.js`及任务文档；不改index/world-player/live-connection/旧QuestActionUI（这些公共接线由root）。构造器与导出采用现项目UMD类风格`QuestHandoffUI`，适配注入`root,live,getState,gate,render`的现有UI模式；如实际惯例参数不同，先发消息确认有限接口再实现，不自造第二套事件系统。

public方法`sync(state)`、`event(event)`、`clear()`、`paint()`、`preview(npcKey?)`、`confirm()`、`cancel()`和getter`busy`。DOM仅在传入root内查固定data-role；根接线提供nodes：candidate/select/preview/confirm/cancel/status/details（具体selector清单交付task）。不本地推导服务器候选；明确所选当前key。busy仅本地draft/flight/当前blocks_actions，不反查共享gate造成递归。

预览冻结精确envelope、角色identity/epoch/stream及当前候选revision/digest；sync/事件中变化撤销预览，不续发。confirm仅首次生成UUID并一次POST；取消仅本地且flight后不可谎称撤销。未知显示可能已发送，不给重试。正常server reply文本textContent，unexpected_reply没有任何菜单选项。所有操作记录必须严格validate状态/隐藏未知字段/数值/身份，拒绝畸形与旧代次；晚HTTP/异常不盖SSE终态。硬刷新只显示state历史，不自动POST。实现与测试均禁止网络/浏览器实服。

建议玩家文案：“将向神树询问后续，可能更新任务进度。确认后提交一次，发送后不能撤销。”回复：“已收到神树的后续指引；保存结果尚未核验。”未决：“本次询问可能已发送，结果未确认；不会自动重发。”不在玩家流程暴露switch号、digest、journal或协议实现细节；必要的重复/保存后果要说清。

## root宿主接线与验收责任

新增QuestHandoffSession继承QuestActionSession；旧menu策略不动。复用完整资产/43就绪、owner静止/位置16格及碰撞、当前NPC对象identity、request_lock、真正send_guarded。共享idle链放check_shop_purchase_idle并核所有旁路；自身精确flow.pending豁免只用于本意图。

直接占DialogSession唯一choice1 pending并close（closed不撤pending）；专属A7路由先于generic.receive。写前旧包/错NPC不消费预约；畸形/错代/前像漂移封未决，严禁另开选项。实际写后同NPC新RX且上下文完整，T1040判断+耐久收据，再消费closed pending；通用dialog始终不出现其它菜单。所有资产包正常归约后持续复核。非online/换图/重建/退出先封旧源，恢复只解活连接隔离、不补旧结果。

root协调standalone启动journal、高水位与现奖励高水位、完整66绑定角色、state/SSE/API、NPC/任务面板和QuestActionUI组合busy。仅在全部依赖集成/必要离线与正常隔离页面通过后，再fresh核实际部署脚本、角色前像并取得独占操作权尝试真实流程；相关只读存档需要即时前像，不能拿T626旧值冒充当前。

完成单位仍为正常入口→权威原回复→拒绝/取消/未知→恢复/防重→可追踪证据；隐藏值保存未核就保留欠项。T1042/T1043只进待主审，不自合并、不实服、不写共享缓存、不清旧树或产物。

接口确认补充：UI getState为完整当前state，online character_selection为空，不从角色列表猜slot；冻结world.player严格name/type/entity_id、epoch/entry_generation及注入generation。HTTP200直接单条公共operation，SSE event.state为完整summary。reason为null或1..160字符，journal_revision>=operation_revision；server无cancelled记录。本地取消零POST。mark存储故障保守may_have_sent/unconfirmed/storage_fault=true时write_sequence可为null，正常may_have_sent必须有写水位；所有成功回复必须具备严格新RX及实际写水位。
