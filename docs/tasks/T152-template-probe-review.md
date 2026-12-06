# T152 · 单次只读模板探针独立复核

2026-12-07。**PASS：本次有限离线复核未发现阻断 root 单次只读 03 查询的问题。** 初始受审 checkout 为 `bc762f709e3a1995585f3e41b802e5f96d0335ff` 加 T148/T150 未提交文件；复核期间 root 冻结为 `d253c9130ceeee506abf596d179328eb6cb09da1`，下列实际受审生产/工具文件指纹未变。本任务仅新增此记录，没有修改生产、工具或测试，也没有实际执行账号查询。

## 实际发送边界检查

阅读 T148/T149/T150 任务单、`gateway/client.py`、`gateway/character_creation.py`、`tools/probe_character_templates.py` 及相关测试，并检查依赖中的编帧与配置读取调用点。探针 import 与 `--print-source-digest` 不调用 account、不读配置、不创建连接。执行参数、摘要、新输出目录均在网络前验证；首次网络操作固定为 loopback `GET /api/state`，禁止 proxy/redirect，要求 standalone、offline、connected=false、ready=false、整数 epoch。随后再次核对源码与 HEAD，才导入并运行客户端。

实例 `_open` 守卫只接受 login `(22005,100)` 和 manager `(21286,29)`；实际 `Connection.open` 映射至本地 34005/33286。每角色最多尝试一次，不开放 Zone。守卫安装在认证发送前，要求不可变 bytes、wrapped 标志、精确 opcode/长度和一次性顺序：login `0a(5)/15(55)/1b(2)`；manager `00(45)/02(1)/03(1)`。02/03 必须恰为单字节，无额外字段。任何 05、06、其他 opcode、错误端点或重复发送均在原发送/打开前拒绝。位置在 await 前占用，失败不重发；原锁内 guard 保留，并叠加客户端关闭检查。

`creation_templates` 复用认证，但不进入 `_connect` 的选角/Zone 分支。Manager 00 必须明确结果1/2才接受02列表；提前02、拒绝认证、错误03响应均失败。工具只运行一次 `creation_templates`，无自动重试。现有 Connection 编帧仍有 UID 包络，但包络不进入公开证据，也不改变03有效载荷。

## 敏感信息与未初始化尾检查

03 parser 逐记录只读取13字节中的前11字节，检查 opcode、count、精确总长、type域与互异；尾部两字节不解释、不返回、不记录或散列。保留 wire 顺序与 type，不预设职业含义、四种类型或特定数值。

探针第二层白名单仅输出模板六字段、角色 slot/type/level 与计数/槽位、固定阶段、白名单 Manager 结果、方向/角色/opcode/长度计数、关闭与 offline/epoch、代码/commit指纹。角色名、完整角色数据、账号、密码、UID、ticket、认证包、原始03和尾字节均不输出。异常只记录固定 reason 或类型名，不输出外部 message/traceback/context。`GameClient` 内部角色列表包含名字，但探针报告显式丢弃。

## 关闭、单次性和前后检查

客户端主体30秒，随后自身清理等待最多2秒；所有自有 writer 在首个关闭 await 前撤销，等待并行进行。清理失败/超时/取消设置粘滞 `_close_wait_incomplete`，成功主体也不能绕过该标记。工具 finally 再尝试 client.close（3秒），再同步关闭所有已取得 writer，并并行等待逐连接关闭（3秒）；任一错误进入报告。成功要求两个连接均关闭返回且 writer.is_closing、客户端粘滞标记为 false、发送计数完整且02/03各一次。

finally 再做固定只读 GET，要求相同 offline/epoch，再验证逐文件 SHA 与 HEAD；漂移或任意检查/清理错误使报告失败，不再次操作账号。输出目录必须是 var 内新目录，已有输出与 symlink 拒绝。独占 lease 标志是 root 的声明，不是工具获得的跨进程锁；前后状态快照不能替代 root 在整个执行窗口的独占操作权。

## 离线验证

|命令/独立检查|结果|
|---|---|
|`.venv/bin/python -B -m unittest discover -s tests/unit -p 'test_character_template_probe.py' -v`|20 PASS|
|`.venv/bin/python -B -m unittest discover -s tests/unit -p 'test_client*.py'`|28 PASS|
|`.venv/bin/python -B -m unittest discover -s tests/unit -p 'test_character_creation.py'`|15 PASS|
|`.venv/bin/python -B -m unittest discover -s tests/unit -p 'test_manager_summon_review.py'`|1方法、timeout/cancel两subcase PASS|
|独立 stdin 合成集成检查：真实 GameClient + Guard/run_client + Connection.send/recv/frame/crypt；只替换 account 与 Connection.open 为合成内存连接|Manager结果1和2两场景 PASS|
|`git diff --check`|PASS|

合计64个既有测试方法通过。独立集成检查使用 socket.connect/getaddrinfo 审计拒绝器、内存 StreamReader/MemoryWriter，不访问网络。输入全部 fabricated；对实际 writer.frames 解密后断言 login/manager 有效载荷序列及长度、02/03精确内容、所有连接关闭、无清理错误、模板顺序 `[13,2]` 和结果1/2一致；报告不包含合成名字、账号、密码、identity或尾部标记。该检查仅通过 stdin 执行，没有落地新测试文件。

## 精确指纹与验证范围

纯离线 `--print-source-digest` 返回 `0459d23d90a02a8f80d0787252ca97121b2d979ebd1795d8b365e36da6f6754a`。该摘要定义为全部 `gateway/*.py` 与工具自身的 SHA 映射再摘要，不覆盖配置、解释器、标准库或非 Python 资源；下表另记实际编帧使用的 `cipher-table.json`，不把摘要宣称为整个运行环境的证明。root 实际执行前仍应使用当时精确摘要。

|受审文件|SHA-256|
|---|---|
|gateway/client.py|f2fb13b78727998dec352485558757aea44c568700296206d7afb7bace5e3492|
|gateway/character_creation.py|bbca0b14f72627b64b1545b2344cd07b6f4e4cb36010418c6caf3c7d759db7c6|
|gateway/entry.py|c9cbad163d607de0f98315a80f0b0cd82f34b373e9ca074a99d0c6281a4c3a8f|
|gateway/protocol.py|d020533e47da6110ae1c55d3c4aa90332973c480972efad1176c4682ae591135|
|gateway/settings.py|205b239042b8a2886a84ef8100b38caad7576ebf355d528f09172349a7817917|
|gateway/cipher-table.json|6518eedc5346ad3f3bd07fe051a7235e63a5a18888cec212fb1b2fb071927792|
|tools/probe_character_templates.py|312467955a321840212a9a7f675e0243651f5417c7e7131673af9d4b2c827de3|
|tests/unit/test_character_template_probe.py|3396e8bd81c2433b18e2092a94d2dd4c9164be2e78da2609a845a0192c3cb843|
|tests/unit/test_client_creation_templates.py|61cc3d8f94463c8fadf790468a44164ad7fc2bd1645bdb3ca6d31eefc2b97446|
|tests/unit/test_character_creation.py|705cc559dda82a40b1f07835848fed42bce2a5fb26127c00352b34da7fa5df53|
|tests/unit/test_manager_summon_review.py|54d98ed3c68b3d96d31528def4e4970a129a44fa4a1532cedca7e654aabf020e|

未访问18800、HTTP或游戏端口，未读取配置/凭据、调用SQL、停止进程、commit或旧研究原镜像。未做本任务之外的全仓回归；root报告的默认回归不是本复核自行执行的证据。有限关闭边界依赖实际 asyncio transport 正常响应取消，不涵盖恶意吞取消的替代实现。前后源码指纹不能证明后台 gateway 加载版本；探针单独导入客户端，而后台只接受状态 GET。

本结论只允许继续已有授权范围内的单次只读查询准备，不证明真实模板、实际角色槽位、空槽无关联资产、角色创建或耐久保存，也不授权05/06、Zone操作或真实召唤。

## Root 实服单次执行后的失败边界核对

离线 PASS 之后，root 通知已执行一次 T150。本复核仅读取其脱敏产物 `var/t150-character-templates-live-01/report.json`，没有自行访问网络。报告为 **failed / templates / ProtocolError**，不是模板发现成功；没有 templates、characters 或实际槽位统计结果。源码摘要及 HEAD 前后一致，和本次受审指纹相符。

报告显示 Manager 认证结果1；Manager发送00、02、03各一次，03长度1。03发送后首先记录到 Manager接收09、长度5，没有接收03记录。结合受审 `creation_templates` 的严格非03分支，可解释为遇到09即退出；记录不包含09内容，不能据此认定09语义，也不能判定后续03是否已由服务器发送或仍在传输。认证阶段另有07/长度7记录，不影响本次只读发送白名单。

关闭记录中 login/manager 均 close_returned=true、writer_is_closing=true，close_wait_incomplete=false，且无关闭错误；前后 gateway 都是 standalone/offline、connected=false、ready=false、epoch4，gateway_unchanged=true、source_stable=true。发送记录无05/06、无Zone。此次失败按现有严格边界结束，未输出真实模板或未初始化尾。

**实服兼容性验收尚未通过。** 需要先从可靠协议/实现证据调查09是否属于正常异步包及其合法形状，再决定是否调整接收逻辑；本复核未修改工具、未声称修复、未重新查询。原离线 PASS 仅针对上述安全边界，不扩展为正常实服响应序列已完整覆盖。

## T153 通知兼容改动复核

root 后续新增 `gateway/manager_notifications.py`，在等待03期间处理已识别的09。受审差异仅增加09解析/摘要、64条上限和工具白名单，不增加发送、重试、选角、Zone或配置/API操作。以下为新指纹的独立离线验证；前文首轮实服失败仍是历史事实，不因为代码变更而改称成功。

`guild_mark_notice` 要求 bytes/bytearray、opcode09、至少5字节，解析 gms_num:u8、more:u8、count:u16LE，验证 more∈{0,1}、count≤600 和严格总长 `5+3*count`。仅返回 kind/gms_num/more/entry_count，不解码或输出各entry数据。工具再按字段、精确整数/布尔类型和范围筛选，额外字段丢弃。未知opcode继续拒绝；第65条通知拒绝，主体30秒和原关闭边界不变。

**这些摘要仅表示等待03期间实际观察到的通知，不表示完整公会序列。** 客户端见到合法03立即返回，即使最后一条09的more=true；也不要求先见09。代码不追踪跨块序号、不合并guild列表、不把more=false作为创建或公会ready门禁。64是本探针的资源上限，不是已证明的协议总块数上限。

本轮独立执行 `test_manager_notifications.py` 2项、`test_client_creation_templates.py` 11项、`test_character_template_probe.py` 21项、`test_character_creation.py` 15项、`test_manager_summon_review.py` 1项，合计 **50测试方法 PASS**；`git diff --check` PASS。另以 stdin 在现有fabricated客户端fixture上分别输入1条和恰64条more=true的09后再给03，均取得模板并正常关闭；断言只输出实际通知摘要、extra entries丢弃、错误元数据拒绝。第65条拒绝及malformed09不重发由新增客户端测试覆盖。没有新增落地测试文件、读取配置或执行网络。

|新受审文件|SHA-256|
|---|---|
|gateway/client.py|90d624a77e1d16b60f33bcd293f8fb4d6530203a8e2ffa372e3933bb849dbc2a|
|gateway/manager_notifications.py|598870964c2144244745690d357e3b44fd5f6f9133adb0ec3e2f5261f701f89f|
|tools/probe_character_templates.py|8617f7bd9f6ffd2fa13d0f2ee35ca4b9e5516762bd25bc6a824cdfd90fcb59a5|
|tests/unit/test_client_creation_templates.py|b2e95926512e4d006e1d53fe8fdda5d03dc282e99a24464e4f29c3c174bd02e5|
|tests/unit/test_manager_notifications.py|b8d147663e2e34a773d43181d9b59ceffacd3990e12cb3578e3b9cfb432af26e|
|tests/unit/test_character_template_probe.py|8654ddd021139f8590a2da36abe5d7c915bacb6df8a158f026bdc323f1dcf302|

对应工具源码摘要为 `47b34db71c101ac15eb3aa1a2d60823c9bea0a1a29543c4eed7c3a987f3049ab`。新增纯Python解析器包含在摘要中。代码层复核未发现安全边界阻断；静态协议研究依据复核记录见后续补充。

### T153 静态依据复核与最终结论

已阅读 `docs/research/manager-notices.md`、`docs/tasks/T153-manager-notices.md`、新增复验器 `tools/research_manager_notices.py` 与 root 产物 `docs/evidence/t153-offline.json`。研究把09来源定位到 `CGuildManager::GuildMark_List@805ab80`，列出 `DB_Handle_MyGameData` 在 `807be76`先入队02、`807be98`调用09生成器，以及03独立GC路径、DB线程和逐次SendQ mutex的指令窗。其正文宽度、gms_num来源、more域、600单块上限、精确长度与实现一致；研究明确不保证全部09先于03，与代码的部分摘要语义一致。

复验器内嵌20窗，给出固定Manager SHA与归档SHA，显式输出 `absolute_09_before_03_order_proven=false`。本复核仅审阅源码/报告，没有再次提取或反汇编镜像，也没有执行 `--full-source`；20/20源窗验证由T153研究agent及root执行。`t153-offline.json`记录root的890 Python及全部默认JS测试通过、无资源检查跳过，其生产/工具指纹与本复核吻合；这些全仓结果作为root证据记录，不冒充本复核自行运行。

|研究依据|SHA-256|
|---|---|
|docs/research/manager-notices.md|0dac71cc1727f419647b14e65bb024e2113f001359412bb15c0c5197b2e9b22d|
|docs/tasks/T153-manager-notices.md|4fd9e15949ece7f9ee43b9fdb2d6a8da0604d7ded30213ef9e417429dfd13bbf|
|tools/research_manager_notices.py|27a12df67f0a080b37698442184437252948d60cfcfc887ccc4681b78f5150a5|
|docs/evidence/t153-offline.json|3b87f3af45bd773aa798ae6de848d77c1ddab84b8af5778acf6259698c9ebbb9|

**T153差异最终复核 PASS，无阻断问题。** 结论为严格通知形状兼容足以继续root已有授权下的独立、单次只读03验收；不是09所有业务字段、完整分块序列、公会同步或创建门禁的实现/验收。没有新增重试或发送，也未以本次离线结果宣称实服模板已取得。root冻结或修改源码后应使用新精确摘要；本任务未commit。

## T153 修复后单次实服证据独立核对

root在修复提交 `7e50d572351245d1f579a64111d839c9b30687bf` 上进行另一次明确发起的单次只读查询，产物为 `var/t150-character-templates-live-02/report.json`。本复核仅读取该脱敏报告并读取本地源码做哈希比对，没有访问网络。报告 SHA-256 为 `243a7e3313a1463caa343e7253993eb91b5a8e8d597e183a8c67de9c74b985b3`。

**修复后本次实服只读模板查询证据 PASS。** report status=passed、errors=[]；commit_start/commit_end均为上述修复提交，核对时本地HEAD相同。独立重算报告中全部源码的当前SHA，确认与source_sha256_start/end逐项相同，并重算规范映射摘要为 `47b34db71c101ac15eb3aa1a2d60823c9bea0a1a29543c4eed7c3a987f3049ab`，与报告及本轮受审摘要一致。

实收03长度54（`2+13*4`），公开模板按wire顺序为type0/1/2/3，各自str/dex/aim/luck=4、points=5。角色报告为count1、occupied_slots=[0]，唯一条目slot0/type0/level200。Manager认证结果1；等待期间观察到一条09摘要 gms_num21、more=false、entry_count0。这里仅记录收到的通知，不将它扩大为完整公会同步或创建门禁验收。

发送证据只有login `0a/15/1b`、manager `00/02/03`，各一次；02和03长度均1，无05/06或Zone。login/manager关闭均返回且writer_is_closing=true，close_wait_incomplete=false。前后gateway均standalone/offline、connected=false、ready=false、epoch4；gateway_unchanged/source_stable均true。报告不含原始03、尾部两字节或其散列、角色名字和认证材料。

该成功不覆盖所有实服异步顺序或多块公会通知，也不证明其余槽位无关联资产、类型可创建、名字合法、角色创建或持久化成功。首轮严格退出仍保留为失败记录；第二次是修复/冻结/复核后的root新操作，不是探针自动重试。本复核唯一写入仍为本任务单，未修改生产或工具、未自行查询实服。
