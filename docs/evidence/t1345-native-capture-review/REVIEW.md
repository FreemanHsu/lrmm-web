# T1345 · 原 Windows 活动宠白名单采集的最小缺口

**现有代理不能原样完成，但协议并不要求先移动。已有可复用的更早锚是新 Zone 连接的单字节 RX `65` challenge；有限改造被动观察路径后，可以在不读取 Manager 认证/票据、不注入动作的情况下，从首 BC 前开始采集。** 本轮仅证明源码、原 EXE dispatch 和纯合成解码可行，没有执行原客户端/代理、访问服务、采集真实连接或证明原 Windows 正常退出发送链。活动宠生命回退与保存债均未解决。

“无密钥采集”在此必须准确区分：可以不读取、持久化或输出真实 index、mix、票据、认证明文/密文；解码仍须在进程内短暂计算一字节 mix。若要求连这种瞬时解码状态都不得存在，就不能解密 BC/67/BD。透明转发本身也不可避免短暂接触传输字节；不得因此把网络 buffer 或异常对象写日志。

## 1. 为什么旧代理依赖 72，为什么可提前

`resource-lab/live/protocol.py:19–27` 的对称变换为：

`plaintext[i] = ciphertext[i] XOR TABLE[511 - 2*(i&255)] XOR TABLE[2*nonce+1] XOR mix`

旧 `infer_movement` 并非协议握手：它只在已 arm 精确目标后，要求帧长等于九字节 TX envelope 加已知移动 payload，以 `raw[12]` 对应 payload 首字节 `72` 反求 mix，再比较全部预期目标。`bridge.py:140–150` 只有这条途径设置 mix。RX 在 mix 未知时仅转发；已知后也只识别 75/76。因此首次 BC/67/BD 既没缓存也没记录，后来的移动校准无法补回。

**更早的已知明文：**

- 当前 `gateway/client.py:340–349`：Manager 返回的 index 决定 Zone 的 `TABLE[index*2]`；每条新 Zone 连接严格先接收 `b'\x65'`，然后发送 64 认证。换图新连接也走同一 `enter_zone`（375–385）。这也说明无需为了观察解码去解析 Manager 06/B1 中的 index/ticket。
- 固定原 MixMaster.exe SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`：分发表 `415024[65]` 与 `414e3c[index]` 实际指向 `414966`，`41496b` 调 `402e00`，`402e35` 构造 opcode64；`4010b0` 比较 opcode65，后置接收处理 `414dff` 调它。原有反汇编与 PE 原字节核同，没有新批量反汇编。
- 因此**仅对从连接建立就观察到的首个完整 RX 帧**，必须长度1（总帧4B），可用 `raw[3] XOR TABLE[511] XOR TABLE[2*raw[2]+1] XOR 0x65` 得到瞬时 decoder 因子。没有要求原玩家先移动，没有新增发送。

这是已知明文解码锚，不是加密认证：任何单字节密文都能被某个 mix 解成65。“反求再解成65”循环自证无效。不能在中途接入时扫描任意1B帧，也不能漏首帧后把下一条当challenge；首帧不符合时应标记解码不可证并停止记录正文，转发继续。后续必须逐包严格验证长度/actor/字段与原67身份；仍不能据此声称抗恶意伪造或证明原Windows当前部署必定同版本。

## 2. 最小可验证改造，限被动观察路径

这是一份后续实现建议，不是本轮已交付或获准启动的代理。

1. 保留现端点转发结构，新增显式只读观察模式：不注册 arm/move/delay 等业务路由、不调用 `send_payload`，不保留认证 envelope/chain，不改 nonce/字节、无主动探活/重连。原 `Session.native` 在 injected 后会改包，不能原样用作被动观察器。转发与观察分开，观察异常不得改变既有原帧；不为等待解析完整帧而额外扣留后续转发字节。
2. 每条 Zone TCP 连接单独 connection_id、从建连开始的单调时间与 RX/TX frame序号。首65取得瞬时因子；非 Zone 只转发，不解码、不记录正文。RX 可只计算首opcode，非白名单不展开整个明文；不保留65原帧、nonce、mix/index、Manager06/B1、Zone64、UID或票据。错误输出只能是固定错误类别与无秘密位置，不输出 raw/repr/traceback局部变量。
3. 白名单正文先严格校验，再写入：活动 BC 长31、actor0..2、14×u16+synergy；BD 长5、actor0..2、index0..13、u16；67 长121、合法 storage/slot、120B原记录。可直接复用纯 `parse_pet_control` 与 `pet_entry`，保留原白名单字节、接收顺序和时间。若只研究活动槽，67只保留 storage0 的0..2；若需要全口袋资产证明，须明确扩大到合法storage1，而不是默称已有全资产采集。
4. **首BC不能依赖 world 已创建或 PetLifecycle 已有67。** 当前 `Standalone.on_packet:527` 的 raw捕获在后续world投影之前，体现了正确顺序；PetLifecycle 对未知源 stats 会拒绝，不适合作前67采集前置门。先按 connection_id/active_slot保存无身份推断的原BC，首67到达后绑定resource/name/完整14stats，保留初始低max→后增max→BD的原序。不得用首67覆盖之前BC，也不得将同槽跨连接直接当同一宠；缺完整身份链则结论未决。
5. 连接生命周期需要独立修补：记录双方 EOF/读错/写错、最后成功转发序号、解析残留字节数、各writer close开始/完成/timeout。只记录固定元数据，不存任意TX内容。正常一侧EOF后要区分原对端结束与代理取消，并有界等待另一侧尾部；必要的TCP半关闭/等待策略须离线验证。不能因为观察失败而主动断开玩家正常连接。后续实现应明确资源上限与超限只停止正文采集的策略，不无界保存初始帧或日志。

旧 `bridge.proxy:86–94` 在任一pump结束后立即取消另一pump，`closed` 事件发生于writer.close前，未await两个writer.wait_closed；且仅当前active会发closed，没有独立连接号/双向EOF/残帧信息。它会丢掉可归属的退出尾链，事件也不证明正常关闭完成。这是本次采集的第二个实质缺口。HTTP处理函数另有wait_closed，本轮探针已限定proxy AST，不能用它证明游戏连接完成。

## 3. 正常退出能证明到哪里

以上白名单加生命周期能回答：同一原客户端连接在退出前最后可见14stats是什么、原客户端是否先关闭、尾部是否又收BC/BD、下一新连接首次BC/67为何值。它**不能单独回答**正常退出是否还有特定保存TX。非白名单TX只留长度/时序/方向与连接完成信息，即使正文未记录，仍存在未知发送内容；不能据此宣称没有特殊协议。贸然记录所有已解TX则会越过本次“不采认证/票据”的边界。

最小仍缺的是原 Windows 正常退出按钮→确定发送opcode/shape→socket关闭这条静态链或经过单独审核的极窄TX字段白名单。当前有限查到的65/64登录锚不填补退出链。若后续只采BC/67/BD与连接生命周期，报告须继续明确“原退出TX语义未证/数据库保存ACK未证”，不为凑完整结论收任意包。已有网页普通logout→重登回退证据也不因本研究改变。

本轮没有确认原VM/客户端/端口重定向当前可用，没有校验当前服务二进制、执行新版代理或从原Windows采到第一帧；没有同次服务load-input/clamp运行值。原静态SendRefreshSTS机制与入图低值仍只是吻合，不成为网页补写HP/MP或放宽资产守卫的理由。

## 4. 有限验证与交付

`PYTHONDONTWRITEBYTECODE=1 python3 -B var/t1345/check.py`：

- 65,536组**合成** mix/nonce向量验证65锚代数；不读取或输出真实mix/index。
- 原Framer对65+BC+67+BD合成流171种双块切分和逐字节切分一致，包含同TCP读内65紧跟首BC；三类坏challenge形状拒绝。
- 显式反例：错首明文也可循环解成65，但后续BC不再是BC，证明不能以自解成功作认证。
- 真实现有纯parser接受合成三类包；固定EXE分发表和三个原指令核同。
- 研究输入前后SHA一致；没有加载/运行Bridge、GameClient、Standalone或原程序，没有打开网络。

首轮 `check-01.log` 失败源于检查脚本把HTTP函数的wait_closed误当游戏proxy中的wait_closed；原脚本 `check.failed01.py` 保留，第二轮仅缩为proxy AST检查后通过 `check-02.log`。没有生产源码变更，没有原实际报告变更。

输入清单及前后指纹见 `source-sha256.json`，验证结果见 `check-result.json`，最终产物见 `SHA256.json`。有限研究结束；建议下一步仅实现并离线审查上述被动模式和退出生命周期，不直接启动原客户端、不重复消耗药品、不补造任何HP/MP同步写包。
