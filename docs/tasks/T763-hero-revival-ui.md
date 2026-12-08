# T763 · hero-revival-ui

目标：将T761确认的普通角色死亡回城变成可操作流程，按CONTRACTS末尾T762/T763契约实施。基线为root冻结分派提交；必读README、CURRENT、CONTRACTS末节、T761研究及已有同类会话/UI。已确认C0单字节、own6E/status1、B0→完整新入图、重登自动复活不证明旧请求成功；30秒不是新增门禁。

独立worktree离线实施，仅允许web/hero-revival-ui.js、tests/js/hero-revival-ui.test.js和本任务记录；不得改其它公共文件/契约/index/world-player/配置/缓存，不得实服/SQL/Chrome/网关/原目录操作或递归分派。输入既有权威state/生命周期，输出契约规定的模块与必要生产接线/针对性离线测试。接口未知点立即向root反馈，不自行扩API。禁止假HP、假地图、自动重发和将重新登录归因为旧请求成功。

测试覆盖存活/不完整/旧epoch/旧revision拒绝、取消零发送、重复请求单发、真实发送锁guard、B0同图/跨服新entry、重连未确认、迟HTTP/事件隔离及超时；按负责层写有意义测试，非本层仅列root接线要求。完整产出提交、测试结果、未验证边界，本任务仅待验收，不能称实服通过。独有输出var/t763，交付列清单；完成后停止，root审查集成再有限里程碑清理。

## T763 实施交付 · 2026-12-09（待root验收）

已新增独立 `web/hero-revival-ui.js` 与 `tests/js/hero-revival-ui.test.js`。HeroRevivalUI只消费完整权威hero_revival；status1与eligible/death_revision共同开放普通死亡回城。预览/取消零请求，确认严格发送epoch/request_id/death_revision且本地单flight；HTTP不确认成功，不改HP/MP/位置/资产，不设30秒门禁或自动请求。pending/transitioning/confirmed/unconfirmed独立显示，unconfirmed保留锁；明确网关发送前拒绝仅在尚无权威回执时释放。未知HTTP只请求一次读同步，读失败提示手动同步，不重发。

正常B0允许operation.epoch旧、to.epoch当前；新epoch且world=null的中间快照/phase不会丢掉已发送操作。首次刷新在transitioning亦可恢复旧epoch操作等待完整entry。重连同角色prior_session历史只读展示，存活HP是当前状态，不升级旧未确认。epoch/stream/id/revision、请求ID/角色/原位置及终态守卫隔离旧事件与迟HTTP；换角色不显示他人历史。后端已由root确认death_revision全桥单调递增，entry/B0/重连/换角色不重置。

root生产接线要求：

- 正常面板DOM：`hero-revival-panel`，说明`hero-revival-description`，预览`hero-revival-preview`，按钮`hero-revival-select`、`hero-revival-confirm`、`hero-revival-cancel`，`hero-revival-status`使用role=status/aria-live=polite。按钮标题由index持有；存活无记录时模块隐藏面板。
- 在world-player前加载脚本，`window.heroRevivalUI=new HeroRevivalUI(view)`；view.live、view.liveWorld使用当前真实对象，`heroRevivalGate()`明确返回空字符串或阻断文案。公共gate只检查其他操作，不能用角色必须存活的技能gate，也不能递归读本UI自身gate。模块busy只报告本地preview/flight；root把busy加入共享操作锁，`/api/player/revive`只豁免自身占用，不阻止正常退出。
- 完整hydrate后调用sync(state,live.generation)，世界投影后调用event(e,stream)，生命周期clear()保留已发送意图并废弃预览；加入公共paint组。SSE是`type=hero_revival,state={eligible,death_revision,operation}`，不是e.operation。phase没有state仍支持；空world中间snapshot只保留，完整entry才完成。
- 根公共脚本/默认测试清单由root加入该Node文件。本任务不改scripts/test.sh或.gitignore；新web源在宽泛ignore下显式git add -f纳入版本控制，root可追加手写源白名单。

离线结果：`node --check web/hero-revival-ui.js`通过；`node tests/js/hero-revival-ui.test.js`20组通过；`git diff --check`通过。覆盖正常预览取消/重复发送/权威后态不变、存活与缺项拒绝、共享锁、变代变revision失效、HTTP仅传输、正常同图/跨图完整entry、中间空world、交接刷新、重连prior历史、服务端超时未确认、失败读同步、发送前拒绝、迟HTTP及旧epoch/stream/id/不同角色/source/ID/非法shape、后续新死亡与旧回执退休、无timer/自动写。

尚未验证：真实网络/服务端写guard/C0/B0/66/69时序与超时恢复由T762及root负责；正常浏览器DOM/共享gate/移动与其他系统互锁/真实死亡代价/保存及特殊101/102另待root。未运行Chrome、网关、SQL或实服，未触及配置/共享缓存。没有创建任何var/t763产物；需要保留的成果均为上述两源文件与本任务记录，无独有ignored证据待归档。交付提交后停等root验收与里程碑安全清理。
