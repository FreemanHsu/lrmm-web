# T413 · 技能 SP 分配 UI

2026-12-07；基于 db96cf5、T409/T411/T412 与 CONTRACTS 的 T413–414 接口。仅新增 web/skill-allocation-ui.js、tests/js/test_skill_allocation_ui.js、本文；无现有页面、共享门禁或运输接线改动，无网络、实服、SQL、凭据、缓存或进程操作。

## 交付

SkillAllocationUI(view) 导出 browser/CommonJS 类；提供 sync(state,generation)、event(e,generation)、clear()、paint()、busy，以及 choose(skill,points)、confirm()、cancel()。DOM 使用约定的 skill-allocation-select/points/preview/confirm/cancel/status；外层 skill-allocation-panel 由 root 放入现有 I 技能面板。select change 与数量 input 生成单项预览；关闭技能面板由 root 调用 cancel()。cancel 清未提交草稿且零 POST，不取消在途请求。

busy 只读本模块 choice/flight/request/unknown/未决收据，不调用外部门禁。view.skillAllocationGate() 必须存在并明确返回空字符串才开放；root 负责对其它 UI 自身忙态及既有共享操作状态做互斥，不能递归调用本模块 gate。模块没有生命、MP、角色等级、距离或施法冷却门槛。

完整已学全表、SP、当前 epoch/stream/map/actor 与选中技能的可信 capability 必须有效；capability 不代表已学。严格整数、唯一技能、精确字段、level0..9、SP u16、配置匹配及非递减累计阈值验证；浏览器 input 只接收规范十进制整数，不做浮点/指数/空白/布尔宽松转换。满级、零 SP、未学和缺配置有明确原因；同一全表/配置/余额/连接变化会丢弃草稿。

按 T411 从当前等级+1扫描累计阈值，支持未升级投入、恰达阈值、跨级、封顶少耗及 level0；不额外限制旧累计值所属阈值区间，支持相等/零阈值，实际消费<=0仍禁。预览展示实际旧等级/累计/余额、请求投入与预计实际消费/新等级/累计/剩余；只读且不写 world。确认只 POST /api/skills/allocate 精确 {epoch,request_id,skill,points,expected:{level,allocated_sp,skill_points}}，不传配置或 flag。

服务器 SSE/snapshot 的单项权威收据为结果来源，HTTP 自身不能确认。严格核收据形状、匹配语义、结果行与余额；可用可信配置时也核预测结果一致。终态锁存；同上下文快照优先在最多256条唯一 history 中找本 request，再考虑 latest。clear/换 stream 保留同上下文未决请求，迟到 HTTP 无效；换 epoch/actor/map 隔离旧请求，已知旧上下文 ID 不能再补确认。prior_session 旧 epoch 终态只读展示，不阻塞/确认新请求。结果不明最多一次只读 refresh，不重发；显式写前网关拒绝可解锁，已有服务器 pending 不被迟到拒绝解锁。

## 验证

`node tests/js/test_skill_allocation_ui.js`：20 组全部 PASS。合成 DOM/authority 覆盖：

- 原算法正常、等级不变、阈值、跨级、封顶裁减、level0、相等/零阈值和非规范旧累计。
- 确认前取消零发送、确认单次、发送后关闭不撤销、预测与收据不改权威 world。
- 缺配置/零点/满级/未知技能/重复技能/数值及配置畸形，门禁缺失与递归防护。
- 同 epoch history 优先本请求、重复/畸形 history、旧 snapshot、旧 stream/epoch/event ID/actor/map/错 RID。
- SSE/snapshot 终态胜迟到 HTTP；写前拒绝、已知拒绝、未知结果、一次 refresh、迟到读失败。
- 项目实际 LiveConnection.refresh 的离线 stream 重置与恢复回调，零真实 POST。

未运行全套测试；未执行浏览器、真实分配、角色进度、46/47实服结果或重登存档验收。root 负责 HTML/world-player/live-connection、I 关闭、共享 gate/paint 接线及一次实际浏览器验证。多项批量、flag1、学习、零消费不在本模块范围。

## 集成与清理

模块路径受 web/* 忽略规则覆盖，提交时仅显式 force-add 此新文件，不改公共 .gitignore。所有必要说明和可重现测试均已提交，没有 var 临时证据或缓存依赖；交付后停止子任务，root 验收并核补丁等价/实际集成记录后可在本里程碑清理本任务 worktree/临时分支。
