# T1346/T1347 · 原客户端被动生命观察公共合同

共同基线 eb4f1561。来源 T1332/T1344/T1345 与原1707固定EXE/现gateway协议；只补现有原客户端对照的早期白名单和连接证据，不新造登录、业务或测试服规则。主库唯一实现，研究库只读。子任务无实服/网络监听/VM/SQL/凭据/共享缓存权限；root负责顺序集成、既有bridge接入与真实前检。当前根操作权全部released，加载e88a4b8c的自有网关不被子任务改变。

## T1346 纯观察器

归属 gateway/native_vitals_observer.py、tests/unit/test_native_vitals_observer.py、本task交付补充；其它公共文件不改。新增 NativeVitalsObserver()，无IO/import副作用、无连接或认证。接口 feed(direction, data, at_ms) -> list[dict]、finish(direction, at_ms) -> list[dict]、summary() -> dict；direction仅rx/tx，data原bytes，at_ms有限非负单调值。每连接独立实例，connection_id由外层追加，不能跨连接复用身份。feed不修改输入。所有返回对象/summary/repr不得含认证明文/密文、nonce、mix/index、envelope/chain或任意异常文本。

复用现Framer/TABLE/纯parser。仅从新连接第一完整RX且长1推导瞬时65因子，TX先到或首帧形状不符则正文采集不可证；不能扫后续1B补锚，不循环自证认证。RX只先解opcode；只对白名单BC(31B actor0..2)/BD(5B actor0..2 index0..13)/67(121B合法active storage0/slot0..2)完整解码和严格验证。合法口袋67不记录正文，明确不覆盖全资产。BC可先于67，以同连接活动槽保留原序/原bytes；67后身份另事件绑定，不覆盖旧BC，不跨连接推断同宠。未知RX与全部TX仅长度/帧序/方向元数据，禁止TX envelope解析。原65帧不记录。

明确有限资源：单次chunk最多65536，原MAX_FRAME不变，每连接最多20000帧元数据、最多4096白名单正文/1MiB正文；到限或不合法帧仅停止该连接观察并清空解码/缓冲，返回固定一次不完整标记，不影响转发。结束时给每方向残帧计数、观察完整性/是否有早期锚/白名单范围，清除瞬时因子。parser字段错误亦只固定类别，不输出字节。输出允许白名单合法原宠物bytes，身份不是认证信息。防止大未知body被完整解码后误日志。

验证：合成65同chunk首BC、逐字节/分片、BC早于67、错首帧/中途接入/跨连接、合法口袋过滤、非法长度/actor/index/storage、未知RX/TX认证哨兵永不输出、上限与残帧/时间类型、原parser兼容。不用生产票据或凭据。结果是离线观察器，不是原Windows样本或生命修复。

## T1347 被动转发与关闭

归属 gateway/native_passive_relay.py、tests/unit/test_native_passive_relay.py、独立T1347交付task；不改bridge/protocol/Standalone/上述observer。提供 async relay_streams(client_reader, client_writer, server_reader, server_writer, *, observer, emit, clock, grace_seconds=3.0, close_seconds=2.0) -> dict。已建立四stream由root后续既有bridge接入，模块本身不打开连接/监听/文件，无HTTP或业务入口。observer按上方接口，emit只接受固定元数据加已过滤observer事件，clock单调毫秒。时间参数有限正数且有上限，不能无限等待。

每块原样write成功后同步观察，再await drain，不等完整帧再转发；观察只证明write接受，成功转发计数仍须drain成功。T1351真实组合反例证实等待drain后观察会让原客户端应答先于首65被观察，因此本条覆盖旧先drain后feed约定；无改字节/nonce、无send_payload、无重连/注入/认证。observer或emit异常只停止该连接记录，转发继续；不泄异常消息/traceback或buffer。EOF正常半关闭对方writer（能write_eof时），有界等待另一方向尾部；错误、超时、取消、双方EOF分别标记，明确代理forced_cancel和真实对端EOF不同。收尾两个writer各close并有界await wait_closed，保留各开始/成功/失败/超时结果及最后成功转发序号/byte计数、观察残帧。只有双方EOF、无强制取消/错误且两wait_closed成功时可标normal_transport_close；任何字段不能叫save_ack。

可控假streams/async事件验证双向碎片原样、首BC、单边EOF后另一侧尾部/超时、不支持半关闭、读错/写错/drain错、取消、close错/timeout、observer/emit失败不改转发、无密钥哨兵输出、任务全部回收。允许离线独占本机socket测试需明确，仅不得连实际服务。交付时仍不接入/启动现网关或原客户端。根集成前独立审查接口及风险，产品旧Standalone/正常页面行为不变。

## 验收边界

原退出按钮的特定TX语义、SQL保存ACK、同次服务load/clamp运行值仍未证。被动观察能补首BC/67/BD与双向关闭顺序，不能据此写回HP/MP或放宽现资产守卫。Windows现输入问题单列，不能把合成采集冒称原版实测。所有失败原件保留，子交付待root审查后顺序集成。

## T1346 子交付 · 纯观察器（待 root 验收）

实际共同基线 `700f20d356d99c05c8fcae9fba0e71c3d0e29aeb`，本任务只新增 `gateway/native_vitals_observer.py`、`tests/unit/test_native_vitals_observer.py` 并补本文。没有接入/修改 bridge、Standalone、protocol 或 T1347；没有启动任何监听、VM、浏览器、服务或真实游戏操作。

root 明确的分类补充覆盖上文简述：BC/BD 先只解 opcode 与 actor；不足两字节固定 malformed。任意非活动 actor（不限主人3/口袋10..29）均只留下通用 frame 元数据，不输出 actor/body，也不自行判定其它域非法。仅活动 actor0..2 强校31/5B及BD index0..13。67先校121B与storage/slot，合法口袋只保留通用元数据，非法地址停观察；活动67才输出原正文和独立身份绑定。因此合法全局入图流不会因主人BC/BD而误停。

接口输出固定如下（均为新建字典/列表，不暴露内部buffer）：

- `frame`：direction、该方向sequence、body字节长度bytes、at_ms。65只有此元数据，无原帧、opcode或解码因子；全部TX及非白名单RX也只此形状。
- `vitals`：仅活动BC/BD/67；direction=rx、sequence、at_ms、opcode、active_slot、合法原正文hex `data`；BC/67的14stats，BC的synergy，BD的index/value。`identity` 只在实际67后另发，同sequence，绑定resource/name/level，不回填或覆盖之前BC。
- `incomplete`：固定reason与最后有效at_ms，一次；清因子/两方向buffer，后续feed为空。非法输入/时间倒退/早TX/错首帧/活动包畸形/资源到限/结束残帧均停观察，不指示发送或断连。
- `finished`：direction、at_ms、residual_bytes；双方向finish完成后summary.complete才可能真。正常重复finish空返回。时间要求全实例跨方向非递减，允许两finish同时间；类型仅真int/float且有限非负。
- summary：complete/stopped/reason/early_anchor、双方向frames/bytes/finished/residual_bytes、总frames/body_records/body_bytes、scope=`active_pet_bc_bd_67_only`；authentication_verified始终false，persistence=`not_observed`，没有任何ACK键。残帧只计字节、不暴露内容。`repr`固定无状态。

容量为单chunk65536、原MAX_FRAME、总帧元数据20000、正文4096条/1MiB；到限即停止并一次标记不完整。正文最大单包121B，故4096条约束在当前白名单下比1MiB更紧，字节门仍独立保留。实例不积累事件历史，调用方必须按返回顺序接收；BC可在世界/67建立前记录，不调用需要已知源的PetLifecycle。每个实例只用于一个新连接。

仅瞬时解码因子在内存存在，未读取/输出真实mix/index/票据。依合同复用既有 `protocol.TABLE`：该依赖原模块导入会读取固定公开cipher-table.json；新模块自身不加IO/日志/连接副作用，不导入GameClient/Standalone。不把这种既有静态表加载描述为所有传递依赖绝无文件读取。单字节65只是已知明文锚，错明文亦能循环解成65，测试明确保留此限制，不称认证成功或当前原客户端已采到样本。

有限验证：新17项首轮通过；既有protocol5、entry9、pet_control21，合计52项通过。覆盖171种分割与逐字节、1024因子/nonce组合、首BC先于67、独立连接、秘密哨兵（未知RX/TX/残帧/异常消息）、prefix-only解码、owner/pocket域连续、非法长度/地址/index、真类型/时界、三类容量/清空、返回不别名。1MiB分支用局部更低阈值探针触达，未称默认会先于条数上限触发。

独占 `var/t1346` 保存全部首轮日志和SHA清单。本轮没有失败测试，不虚构原失败；没有覆盖历史失败。此子交付只是离线观察器，退出生命周期由T1347负责，原Windows退出TX语义/SQL保存ACK/活动生命债仍未解决。提交后停止，待root顺序审查集成。

根审补充：首轮summary使用save_ack=False虽未称保存成功，仍违反合同禁止ACK字段名；按root要求已移除，改persistence=not_observed。旧源码/测试留var/t1346供审计，修后只重跑新17项，旧依赖源码未改；不读取任何私密配置。
