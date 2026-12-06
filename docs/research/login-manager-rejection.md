# T076 · manager 首次拒绝与重试的有限静态研究

2026-12-07；起点 `9afa807`。仅交付本报告、`tools/research_login_manager_rejection.py`、T076 任务单，待主审，未提交。只读原 1707 PE、既有客户端反汇编、离线 ext 快照中两个白名单 ELF 和仓库文件；未联网、登录、SQL、读取配置/凭据/账户表、执行原客户端、输出认证报文或修改生产代码。没有找到配套 C/C++ 源码，本报告服务端依据是带符号 ELF 的机器代码；不把反汇编叫源码。

## 结论与证据边界

**已确认兼容性缺口：`gateway/client.py` 仅接受 manager `opcode=0,result=1`，但原客户端和配套服务端明确支持 `result=2` 后继续取角色列表。** 2 表示登录中心已有该 ID 的会话记录并替换记录，旧记录会被安排踢出；不能将它一概当认证失败。原客户端结果 4 也继续请求，但本轮未确认当前服务端产生 4 的路径，不建议随同放宽。

**尚不能认定这是 T074 的实际根因。** 当前记录只有异常类和阶段，没有 manager 结果码。`characters` 覆盖 manager 握手、角色查找、选角，单凭该阶段不能严格定位哪条 `LoginRejected`。若主另有仅 opcode/长度的发送记录，可进一步缩小范围；本研究未读取原始认证捕获。

T055 归档中首次 epoch1 在 characters 后拒绝，epoch2 自动成功；后续正常重登 epoch4 直接成功。T074 归档 `main_agent_review.phase_and_confirmation_events` 显示新进 epoch1、重登 epoch4 都在 characters 后拒绝，各自约 1003ms 后新建 login 尝试成功；characters→拒绝约 23ms、33ms。T074 正常下线到新 login 约 5ms。时间差不证明旧会话尚未清理、键尚未到达或结果是 2。

## 白名单结果码与代码链

地址均为 VA；客户端 PE ImageBase `0x400000`，ELF 为32位小端。

| result | 已确认静态含义/来源 | 原1707行为 | 处理建议 |
| --- | --- | --- | --- |
| 0 | `HC_Login@080833f0` 的 `CheckLoginKey@08089150` 返回 false，`080835c4` 传0给 `SendGCLogin`。其他 billing 映射/调用也能产生0，不能仅凭0断言唯一来源 | `00407781` 显示失败并给回退回调 | 保留拒绝，记录白名单数值；不重放同一键 |
| 1 | 登录中心新建会话，manager LS 回应路径设置认证标记后发送 | `004077a3` 发2请求角色列表 | 接受 |
| 2 | 登录中心会话索引命中旧ID记录，替换为新记录，通知旧连接退出，再确认新连接 | `004077e5` 显示提示，`00407812` 发2 | 与1同样继续角色列表；本次是否收到2未知 |
| 3 | `HC_Login` 比较4字节浮点版本失败，`080834d9` 传3；输入非数也进失败分支 | `00407842` 显示字符串错误 | 保留拒绝 |
| 4 | 原客户端结果表有独立继续分支；当前服务端生成路径未确认 | `00407854` 提示后`00407885`发2 | 仅观察，不擅自接受 |
| 101..108 | `LoginRInfoFromBS@0804e3c0` 静态映射表；billing源结果语义未充分还原 | 对应独立提示分支 | 记录数值，不臆造面向用户的失败原因 |
| 105 / 109 | `CheckLastUser@0804d880` 还可分别向新/旧 manager 槽发送这两个值，取决于旧内部状态；109也用于踢出路径 | 显示提示并给回退回调 | 不将所有这些值笼统称为密码错误 |
| 110 / 111 | 原客户端有提示分支，当前产生路径未确认 | 提示/回退 | 仅观察 |
| 其他 | 未确认 | 默认分支 | 归一为 `unknown`；不要输出未知字节串 |

`SendGCLogin@08083b10` 先 Clean，再 AddByte(0)，再 AddByte(result)，因此正常结果形状为恰好2字节。研究工具的最小投影只接受这一形状，输出 `shape` 和白名单 result；畸形帧不解释第二字节，不输出 payload、身份、用户名、键、ticket、异常 repr 或认证包 hash。

原结果2提示已定位为 `systemmessage.sct` 的ID2：**`@ 断开连接`**。`004077f2` 将2、0传给 `0042f190`；category0跳到 `0042f1a8` 查询 `0x19ec7e0`。`0042dfc0` 经路径指针 `0051c2bc` 读取 `.\Data\script\systemmessage.sct`，`0042e13f` 填入该map。原文虽称“断开连接”，代码随后确实继续发02；不得凭这句话推翻握手控制流或宣称新连接被断开。若网页改成语义提示“账号登录已切换至本次会话”，应明确是产品文案差异，原文和原模态未完全复刻。原SCT SHA为 `c49c612159e0048749fbdf67bd9c5cbad88bc107177b68af648a386185cf220d`；工具full-source只解码这一非秘密静态资源并核对ID2，不保存其它行。

服务端闭环：

1. `GC_Manager@08083cc0` 读取包络后取 opcode；未认证连接仅允许0，在 `08083e25` 调 `HC_Login`。其鉴权成功后由 `LS_Manager` 设置 `slot+0x83d0861=1`，认证后的 opcode2 表项 `080c2460→08083e46` 调 `HC_MyGame_Data@08082e90`。
2. `HC_Login` 读版本、两个dword和32字节用户名；先验证非零ID/长度/版本，再调用 `CheckLoginKey`。该函数在512项表匹配两个dword，匹配成功在 `080891a8` 将该项ID清零，一次性消费。版本不符发3；未匹配发0并排队断开；匹配后启动 billing 事件。
3. `LoginRInfoFromBS` 的成功路径生成发往 LoginServer 的0x35内部消息。`LoginFromGms@08051be6` 调 `CClientManager::AddClient@0804c63a`。旧ID存在时 `0804c791` 设结果2，缺失时 `0804c7ae` 设1；两条分支都写入新会话记录。结果2先排队0x38到旧会话，随后排队0x36（携带1或2）到新会话。
4. manager `LS_Manager@08089f00` 在 `0808a051` 对结果减1后比较<=1，即仅接受1/2走后续确认。校验槽/ID仍匹配后，`0808a2fe` **先设置认证标记**，`0808a30f` 再 `SendGCLogin(result)`。因此结果2不是“未认证但客户端硬闯”。
5. 原1707 opcode0分发表 `00415024[0]→00414e3c[index]→004146ee` 调 `00407720`。结果二级表在 `004079c0/0040797c`；工具从机器字节独立确认1/2/4均走发2路径。现网关只允许1，确实偏离这条闭环。

## 区服选择、关闭与异步时序

LoginServer `SelectGMSServer@0804e20e` 在 `0804e35e` 设置选区完成标记；随后 `0804e476` 把内部0x34（登录键通知）加入发往 manager 的队列，`0804e4d4` 把0x1c（区服选择结果）加入客户端队列。此处只证明**入队顺序**，并没有等 manager 确认已经安装键。

manager `LS_Manager` 从自己的接收队列消费0x34，在 `08089fb4/08089fbb` 写512项环形键表。`HC_Login` 走另一客户端接收队列。因此“客户端已经收到0x1c”不等于“manager已经消费0x34”。这是可成立的异步窗口，但不是已确认实测因果。固定加1秒 sleep 不能当成根因修复。

原客户端0x1c处理：`004076a0` 取8字节结果，`004076d4` 调 `00453a70` 关闭旧socket；后者经 `004f5cc8→IAT 0051b3a4` 是 `closesocket`。接着 `004076e8→0042f660→004537e0` 连接目标区服并设cipher索引29，`004076fe→004242b0` 构建并发送manager opcode0。该片段没有显式sleep或等服务器清理的应用层barrier。当前网关“收0x1c→close login→open manager→发0”的总体顺序与其一致，不应无证据改成保留login连接。

LoginServer `ClientDisconnect@0804e74e` 只有已认证、未完成选区且ID非零的分支才排队内部logout；`SelectGMSServer` 已设置的标记会跳过该路径。故“关闭login必然注销刚拿到的manager登录身份”不符合这个版本代码。

manager `GC_Disconnect@080841f0` 包含 billing logout、通知 LoginServer 的排队路径；`Make_GC_Disconnect_UserInfo@08083c40` 也仅排队关闭控制项。网关 `Connection.close().wait_closed()` 只能确认本地transport关闭，不能证明远端billing/会话索引已清理。正常重登可能遇到旧记录，但不能据此假定记录会在固定时间清除。T074的5ms重登间隔只是观察。

## 最小可审实现与后续观察

建议主审先加局部诊断：在 manager opcode0 且长度严格为2处，发一个固定事件名，字段只含 epoch、`stage=manager_auth`、shape、白名单 result、从0x1c接收到此处的单调耗时。登录、选区、manager握手、角色未找到、选角拒绝应有独立固定错误stage；异常消息不能包含包或凭据。保留现有不记录认证payload的trace边界。

兼容修复的可审最小范围为：严格形状通过后仅对1/2继续现有opcode2流程，其余沿原有有限重试。不要因此自动接受4、不绕过认证、不增加账号数据查询、不重用已消费键、不新增无限重连，也不把result2映射为“同时在线成功”。当前六次有限重试、每次finally关闭自己的连接和1/2/4/8秒退避可保持。

离线测试应证明：合成 `00 01` 与 `00 02` 各只发送一次现有角色列表请求；0、3、4、101..111及畸形帧不继续；公开事件无认证内容；下一次重试仍从login新取身份。工具的260个纯合成投影检查仅验证诊断白名单，不替代生产握手测试。

若下一次已授权真实观察看到2且新逻辑成功，应报告“证实此次误判2已修复”；看到0只能缩小到相关分支，仍需区别键未到、已消费、其他billing路径，不能直接宣布竞态。仅被动记录这一结果就有价值，不需要重写登录系统或制造重复登录实验。本研究没有申请或使用新的真实登录。

## 可复验来源与归档

| 输入 | SHA-256 |
| --- | --- |
| 原1707 `client-test/猎人mm客户端/MixMaster.exe` | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| 离线镜像 `/root/mm2/server/gms/GameManagerServer` | `74c0984ce25221bf8840d5dfc6aaebfdb68e635e3fec714ad9ad5fecfd3babc8` |
| 离线镜像 `/root/mm2/server/lgs/LoginServer` | `63f2af2bc55b668408007d712dae226a2c05fdfec704984a1db0cc2190bc2149` |

镜像容器为 `/Users/jun/Documents/lrmm/server-test/run/root-read.raw`；只解析ext目录和上述两个可执行文件成员，未挂载/启动镜像，未扫描数据库或配置。没有哈希整个镜像。客户端既有反汇编用于定位，关键结论由原PE字节复核。此前 ZoneServer 指纹一致不能证明这两个 Login/Manager ELF 就是现服运行映像；本轮未做任何网络核验。

工具归档45个机器码/静态跳转表/资源路径窗口，存完整可执行文件SHA，不保存原认证流量。默认stdlib即可检查归档结果表与260个合成投影；`--full-source` 对两个白名单ELF及PE校验SHA和全部窗口，并核对上述静态提示资源，无输出文件、无运行包。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_login_manager_rejection.py
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_login_manager_rejection.py --full-source
```

研究时机器码解码使用旧项目已有 `resource-lab/.venv` 的capstone，仅用于查看受限函数；复验工具不依赖它。两个命令通过后由主agent审核再决定生产改动，本报告本身不宣称首次登录已修复。
