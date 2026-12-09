# T1032 公共实现独立审查

范围：主库未提交的 gateway/standalone.py、web/live-connection.js、web/world-player.js，及已到达的 subset_move_plan.py 接口。只读审查；未修改产品代码，未使用HTTP/SQL/账号/实服/服务/缓存。执行了内存中的Node合成事件/纯函数probe，无网络。此报告为唯一文件产物。root同步修改中，下列是本次观察和已发送的具体建议，不代表所有实现或浏览器验证通过。

## 尚需确认：waiting_slots 要处理新增等待，不能只取交集

位置：web/live-connection.js movePost（审查时约268行）和moveMembers（约286行）；gateway/standalone.py send_members最终gate（约1125行）及返回值（约1155行）。

现HTTP成功处理只遍历原pending并删除不在waiting_slots的槽。这修复了“POST时需要等、write时已同目标”的减少情况，却遗漏相反变化：POST时某槽target==旧T，所以本地Set没有它；真正write前收到新的权威目标T，导致target!=fresh T，后端会arm并返回waiting_slots含该槽。前端仍为空，可能允许后续请求或把旧投影当本次已完成。后端shared pending仍会拒绝不合时宜的新请求，所以这不是服务器无锁重入，但UI等待/完成判定不正确。

不能直接用Set(waiting_slots)覆盖，因为HTTP快照之后、HTTP响应之前可能已收到本批匹配wire_update，那会重新加入已经确认的槽。

建议token独立保存confirmed_slots：每个匹配request_id/epoch/generation/target/new revision的wire_update都记录（即使当时pending没有该槽）。收到HTTP成功后，验证waiting_slots为本批有序不同成员，移除不在其内的槽，补入尚未confirmed且身份仍当前的服务端等待槽。对初始同目标而实际重新发送的槽，也应纳入projection等待，防止旧静止投影被当作本批完成。可返回实际armed_slots/每槽基线revision来精确对接；或由前端token明确区分确认与投影已应用。

建议一条有限JS测试：本地初始某actor.target已经等于请求目标→该槽未入Set；写前权威target改变（reported C不等请求target，避免C歧义拒绝）→HTTP waiting_slots包含此槽；响应之后pending应包含它。配对测试：匹配本批wire_update先于HTTP返回时，不重新加入该槽。此反向边界已通知root，本次未独立运行完整backend/frontend联动probe。

## 本轮发现、root已修正且有限核验的路径

1. 未发第2成员在第1次drain期间收到早76，fresh T已等于目标：后端第2 gate不arm；前端旧Set仍等、原同目标74可不回ACK。首次内存Node复现输出 `{"pending":[1],"movingPost":null,"requestId":10}`。root现返回waiting_slots，并在归属不变的movePost成功中裁减本地等待；同一合成序列现PASS、pending为空。
2. 匹配75/76在后端立即清pending，但其延迟update会被更高motion_revision淘汰（standalone authoritative_update约965行）；原前端仅在延迟update里按request_id清等待，会永远等不到被丢弃的更新。root现将confirmMemberMove挂到即时wire_update；合成probe证实pending清空而live.motion仍旧revision，确认与画面更新分离。
3. 即时wire ACK先清pending，而sim尚未收到延迟update时，moveProgress原先会误判旧位置stalled。root现trackPartyMove保存projectionPending，并在revision尚未进入投影前返回pending。用实际moveProgress源码的内存probe覆盖“wire已确认/延迟未交付→pending”“更新为异目标静止→stalled”“初始同目标无需新revision→reached”，三例PASS。一次probe因root同期刚新增projectionPending、合成对象未带该字段而报TypeError；补齐真实对象字段后的上述三例PASS，不是产品回归。
4. 部分失败先set_phase后，旧movement.current=false会抑制世界页catch文案。root现转发members_move_unconfirmed并保存movementNotice，在phase和sync ready网络状态文字保留；静态已确认，未做真实DOM/浏览器视觉检查。
5. helper异常set_phase递增entry后，批外层owned为false导致partial事件丢失。root现把diagnostic emit的session归属与恢复owned分开；静态已确认。恢复仍不应把旧异常用于清除/关闭新entry的pending或zone。

## 所有权、锁、输入审查结论

- send_members外层一次reserve、一次request_lock；全部成员预验证；每条沿send_motion_action显式传同ticket；实际Connection.send自己持socket锁，没有重入锁链。含owner prepare一次；纯宠kind pet_move；没有漏ticket触发unknown路径。
- current闭包包含原epoch/client/world/zone/entry、pending对象身份、sequence、collision token及全部选中资格。逐write gate只arm当前槽，sending屏障避免第1条ACK提前释放整批。异常后不继续写、不重发。通过send_motion_action的drain后guard也能在首次已写后失效时停止后续成员。
- 外层恢复和timeout均捕获zone，owned包含entry，不用新self.client.zone进行abort；旧操作在新entry不清新pending。root的tests/unit/test_subset_move_session.py已包含真实Connection合成writer的new-entry不abort/不清替代pending用例，本审查未替root运行该测试。
- 前端movePost用Set对象身份和generation/epoch约束旧success/error，并以token身份释放movingPost；close使代次递增并清movingPost。三种移动入口共用in-flight门，同目标无ACK也不出现HTTP在途重入。这比原moveActor只核epoch/generation后clear更严谨。
- 新moveMembers严格数组2..4、精确actor字段、safe integer、u8目标、slot升序唯一、当前generation/variant0，并深拷贝target。world-player显式single/subset路由，none和未知模式在计划阶段拒绝；新端点不承载72。
- planSelectedMove中null actor已补拒绝，原复杂长度表达式已简化。subset短段文案已不再误称整队。canvas设置tabIndex并pointerdown focus已接入，MemberSelectionUI键盘作用域由另一个agent负责；本审查没有替该agent验证Ctrl/IME/焦点全套行为。
- memberContext的少数循环早退仍只return {ready:false}，未带identity；若新MemberUI会据空identity重置偏好，应让这些早退也带已算出的identity。是否构成实际偏好丢失取决于尚在集成的MemberUI，当前仅提示核对，不列已证缺陷。

## 推荐保留的验证

root已有真实Connection多包顺序、写前成员失效、first/second drain失败、early76、sending屏障、不同collision channel、单次ticket和new-entry所有权检查。建议补上本报告第一节反向waiting成员测试，并把projectionPending的三例放进可重复的离线JS套件。HTTP/SSE先后两种顺序、旧POST失败不影响新Set、partial notice跨reconnect保持均需保留。未进行实服或正常浏览器行为验证，不以合成probe代替这些证据。
