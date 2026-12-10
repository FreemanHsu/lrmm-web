# T1346/T1347 · 原客户端被动生命观察公共合同

共同基线 eb4f1561。来源 T1332/T1344/T1345 与原1707固定EXE/现gateway协议；只补现有原客户端对照的早期白名单和连接证据，不新造登录、业务或测试服规则。主库唯一实现，研究库只读。子任务无实服/网络监听/VM/SQL/凭据/共享缓存权限；root负责顺序集成、既有bridge接入与真实前检。当前根操作权全部released，加载e88a4b8c的自有网关不被子任务改变。

## T1346 纯观察器

归属 gateway/native_vitals_observer.py、tests/unit/test_native_vitals_observer.py、本task交付补充；其它公共文件不改。新增 NativeVitalsObserver()，无IO/import副作用、无连接或认证。接口 feed(direction, data, at_ms) -> list[dict]、finish(direction, at_ms) -> list[dict]、summary() -> dict；direction仅rx/tx，data原bytes，at_ms有限非负单调值。每连接独立实例，connection_id由外层追加，不能跨连接复用身份。feed不修改输入。所有返回对象/summary/repr不得含认证明文/密文、nonce、mix/index、envelope/chain或任意异常文本。

复用现Framer/TABLE/纯parser。仅从新连接第一完整RX且长1推导瞬时65因子，TX先到或首帧形状不符则正文采集不可证；不能扫后续1B补锚，不循环自证认证。RX只先解opcode；只对白名单BC(31B actor0..2)/BD(5B actor0..2 index0..13)/67(121B合法active storage0/slot0..2)完整解码和严格验证。合法口袋67不记录正文，明确不覆盖全资产。BC可先于67，以同连接活动槽保留原序/原bytes；67后身份另事件绑定，不覆盖旧BC，不跨连接推断同宠。未知RX与全部TX仅长度/帧序/方向元数据，禁止TX envelope解析。原65帧不记录。

明确有限资源：单次chunk最多65536，原MAX_FRAME不变，每连接最多20000帧元数据、最多4096白名单正文/1MiB正文；到限或不合法帧仅停止该连接观察并清空解码/缓冲，返回固定一次不完整标记，不影响转发。结束时给每方向残帧计数、观察完整性/是否有早期锚/白名单范围，清除瞬时因子。parser字段错误亦只固定类别，不输出字节。输出允许白名单合法原宠物bytes，身份不是认证信息。防止大未知body被完整解码后误日志。

验证：合成65同chunk首BC、逐字节/分片、BC早于67、错首帧/中途接入/跨连接、合法口袋过滤、非法长度/actor/index/storage、未知RX/TX认证哨兵永不输出、上限与残帧/时间类型、原parser兼容。不用生产票据或凭据。结果是离线观察器，不是原Windows样本或生命修复。

## T1347 被动转发与关闭

归属 gateway/native_passive_relay.py、tests/unit/test_native_passive_relay.py、独立T1347交付task；不改bridge/protocol/Standalone/上述observer。提供 async relay_streams(client_reader, client_writer, server_reader, server_writer, *, observer, emit, clock, grace_seconds=3.0, close_seconds=2.0) -> dict。已建立四stream由root后续既有bridge接入，模块本身不打开连接/监听/文件，无HTTP或业务入口。observer按上方接口，emit只接受固定元数据加已过滤observer事件，clock单调毫秒。时间参数有限正数且有上限，不能无限等待。

每块先原样write/drain后观察，不等完整帧再转发；无改字节/nonce、无send_payload、无重连/注入/认证。observer或emit异常只停止该连接记录，转发继续；不泄异常消息/traceback或buffer。EOF正常半关闭对方writer（能write_eof时），有界等待另一方向尾部；错误、超时、取消、双方EOF分别标记，明确代理forced_cancel和真实对端EOF不同。收尾两个writer各close并有界await wait_closed，保留各开始/成功/失败/超时结果及最后成功转发序号/byte计数、观察残帧。只有双方EOF、无强制取消/错误且两wait_closed成功时可标normal_transport_close；任何字段不能叫save_ack。

可控假streams/async事件验证双向碎片原样、首BC、单边EOF后另一侧尾部/超时、不支持半关闭、读错/写错/drain错、取消、close错/timeout、observer/emit失败不改转发、无密钥哨兵输出、任务全部回收。允许离线独占本机socket测试需明确，仅不得连实际服务。交付时仍不接入/启动现网关或原客户端。根集成前独立审查接口及风险，产品旧Standalone/正常页面行为不变。

## 验收边界

原退出按钮的特定TX语义、SQL保存ACK、同次服务load/clamp运行值仍未证。被动观察能补首BC/67/BD与双向关闭顺序，不能据此写回HP/MP或放宽现资产守卫。Windows现输入问题单列，不能把合成采集冒称原版实测。所有失败原件保留，子交付待root审查后顺序集成。
