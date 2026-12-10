# T1353 · 被动观察模式接入前有限审查

**可在现 gateway/bridge.py 增加显式启动分支，复用两纯模块；不能直接复用旧 Bridge.proxy 或旧 main 收尾。** 当前只审既有源码和接口，最终模式尚待root提供。此报告不是部署/监听/原Windows登录验收；未运行bridge/settings、网络、VM、浏览器、配置loader或SQL。T1351原竞态证据原样保留。

## 最小接入点

- 保持无参数既有main及Bridge/Standalone默认路径不变；显式被动开关只在__main__/main选择入口处理，模块被Standalone import时不得解析命令行或创建新实例/监听。
- 被动分支独立对象或少量入口函数即可，**不要继承/实例化带业务能力的Bridge或创建Session**。旧Bridge构造即mkdir运行目录、生成HTTP token、配置SSE/共享事件；旧Session.native可能重写认证envelope链，send_payload能注入。靠“不调用页面”或隐藏按钮不等于不可达，正确边界是被动分支不注册HTTP、不暴露API、不接Session/update/send_move路径。
- 固定VM host `192.168.134.1` 的四监听仍仅接受 `192.168.134.128`；PORTS仍为22005→34005、21286→33286、20167→33167、20168→33168。只连接 `127.0.0.1` 对应既有上游，不接受客户端指定host/port，不自行建立SSH或外网连接。peername缺失/形状异常/不匹配必须在open_connection前拒绝，固定原因且有界close/wait_closed。
- 每次被接受的Zone TCP连接新建NativeVitalsObserver。不要共享Bridge.active、旧mix、宠物身份或跨连接frame序；外层统一附运行标识/connection_id/固定port。每次同port重连也必须新实例，不能等待移动或尝试恢复上次解码因子。
- Login/Manager **完全不透明**：复用原样双向relay的生命周期，但给极小opaque no-op observer（feed不看data/不Framer/不解码；summary只声明opaque）。不向NativeVitalsObserver喂认证连接，不使用旧protocol解析来记录opcode、nonce、首字段。只保留relay的chunk/byte计数、EOF/关闭等元数据，无认证明文/密文/异常局部变量日志。
- settings.py源码可复用RUNTIME常量，禁止调用local_config/account；其CONFIG只是路径，local_config才读正文。本轮未读取配置文件。独占被动日志文件/目录，不混live-events/standalone-events，不能借沿用Bridge.emit进入通用SSE/历史缓存。日志只接受已经过滤的observer事件和固定relay元数据；JSON错误只固定类别，不输出异常repr、原chunk或堆栈局部量。

## 必须覆盖的启动、取消、关闭路径

已证旧问题，不要求本轮改旧默认行为：

1. **部分监听失败**：现main第187/188行先创建全部TCP/HTTP服务器，第190行才进入try。第二至第四个bind失败时，已成功的监听不在finally范围内。新被动入口必须从第一个start_server前进入清理保护；所有成功创建的listener逐个close/wait_closed，即使另一个close失败也继续其它清理。只有四个都成功后才记录ready，绝不启动HTTP。
2. **连接handler未跟踪**：现Bridge.tasks由self.task登记，proxy未调用它；asyncio.start_server对async callback创建的连接任务不会因server.close自动取消/等待。新入口应在接收回调同步登记本次自有handler，done后移除并消费固定类别错误；设置closing门。关停先阻止新接收并close所有listeners，再取消/await这批handler，使relay完成双pump与两个writer的有界收尾。已接受但尚未open上游/尚未进入relay的连接也必须归属该清单，不能只跟踪“在线Zone”。
3. **上游连接前失败**：peer拒绝、connect失败/超时/取消、观察器或日志初始化失败都可能发生在relay接管前。这段由外层finally负责客户端及已经取得的upstream writer关闭；进入relay后让relay负责，不在外层抢先close导致反向尾被切断。固定分类，不持久化任何异常消息。connect超时应有明确界限，不能无限等待本机失效上游。
4. **外部取消**：取消listener服务不等于取消所有游戏连接。需等待handler经relay清理，再完成运行结束记录；task二次cancel不能跳过最后writer收尾。强制取消、单侧EOF后grace超时、两侧真实EOF分别记录，normal_transport_close只能来自relay实际结论；运行退出不能重命名成“原客户端正常退出”。
5. **记录失败**：observer或emit异常只停该连接记录，不主动close/重连或改数据。外层connection-open/close日志也要同样隔离，不能因为写入diagnostic失败直接跳过relay或断连接。发生记录损失时，外层不得输出“采集完整”。每连接observer的正文/帧上限不是全运行文件上限；应明确运行输出/连接数量的边界，超限停记录而非借记录需要干预原传输。

T1351已独立证实write→await drain→feed可能颠倒原65/响应TX观察顺序。root正在修两native模块，本次不把该授权变动当回归，也不复验旧错误。最终接入应引用修后冻结SHA，并同步说明观察时间/事实与成功drain计数的区别；不通过放宽早TX拒绝来掩盖错误顺序。

## 最小离线接入验收建议

不用启动任何真实端口，mock现asyncio.start_server/open_connection与假stream即可：

- 显式模式恰好四固定私有listener、零HTTP；默认入口/Standalone导入无新增监听与默认API差异。
- 第二或第三次start_server抛错：先前服务器全close/wait_closed，ready未发；主协程cancel时同样收束所有自有handler，包含阻塞open_upstream的handler。
- 非允许peer/None peer不调用open_connection，客户端关闭；合法peer仅能到冻结loopback映射。
- 两个Zone连接各自从65开始；新连接中途BC仍未锚拒绝，前连接身份不泄漏；Login/Manager合成秘密串完整转发而日志只固定元数据。
- 日志在connection-open/observer事件/final-close分别失败仍按策略完成原传输和关闭，报告损失；外层不吞掉CancelledError变成“normal”。

已读相关测试只用于判断旧兼容入口：test_event_stream保护旧HTTP/SSE语义、test_chat_log_privacy保护旧日志过滤、test_runtime_isolation保护RUNTIME/HTTP默认和实例隔离、test_settings验证loader错误脱敏。新模式不应删除或重解释这些旧测试；本次没有执行它们或任何子进程。旧全量测试与子模块52/11项均不冒充新入口已验。

## 限制与交付

sync emit/clock/observer必须及时返回，await必须合作取消；asyncio.wait_for不是对吞cancel协程的硬终止。磁盘同步emit若阻塞会阻塞loop，现模块只能保证“抛异常不打断转发”，不能笼统保证任意日志卡死不影响网络。此边界须在实际接入中明确，不为此另造线程/进程框架。

原Windows退出TX语义、SQL保存确认、活动宠同次load/clamp仍未证；新模式只补白名单与传输生命周期，不解决生命债。不读私密system.dat/账户资料，不扫描研究资源。

`check.py`只做AST/文本路径核对，`source-review.json`保存所读源码前后SHA与旧listener清理位置、Session可达和任务未登记证据。最终入口接口尚待root通知，当前结论只是接入约束/旧具体缺口，不宣称新代码通过。所有产物限var/t1353；没有改实现/公共文档/工作树。完成本轮后停止，待root最终接口。
