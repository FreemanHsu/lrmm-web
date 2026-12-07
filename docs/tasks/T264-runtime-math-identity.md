# T264 — 目标运行数学库身份只读工具（离线待审）

2026-12-07；root 分派共同 HEAD `23bc840`。只新增本工具、独立单测及本文，未提交、未改公共 helper/生产代码/缓存。未连接 HTTP、SSH、console、SQL，未读取配置秘密、运行 journal、本机或目标进程，未下载或执行目标数学库。本地 Bash 验证只重组文本，不执行 guest 程序。已读 CURRENT/CONTRACTS、T258、T211/T220、T259/T261/T262；CURRENT 中旧 T250 失败状态不代替 root 交接的 T250-04 完整九 SELECT，也不把交接状态视为以后自动可用。

## 外层门禁和身份声明

执行须 root 独占且另行冻结/审查：`--exclusive-root-lease --read-only`、固定网关 PID54500、完整 loaded commit `3041bb8fa927e84d8a9a4b8fd8fdd681b5a4ab6a`、40位工具 commit 声明、当前固定源码摘要及既有安装文档/新 var JSON 路径。commit/PID/lease 是声明，不是自动 Git 核验、进程证明或取得锁。工具源码与实际网关加载版本分别记录。

复用已审本地 GET/no-proxy/no-redirect、严格离线投影及全局180秒 deadline；console 前后分别 GET，要求 standalone/offline6/retry0/connected=false/ready=false，last_close epoch5/complete=true/roles 精确 login、manager、zone。每次采样前后核源码，console 前和发布前也核源码；漂移拒绝，不自动更新预期。失败也尽力完成最终 GET，若网络/总 deadline 阻断则不能声称收尾已验证。helper 的投影不含 world，不额外声称独立验证 world 字段。

CLI 不接受任意 guest 路径、PID、shell、SQL 或查询参数；拒绝重复/缩写/混合 digest 模式，输出只允许新建非符号链接 var JSON。`--setup-doc` 是既有 helper 的本机私有凭据文档参数，不是 guest 文件选择器。load_credentials 原 helper 在内存提取四项，但本工具仅把 system_user/system_password 送入 SSH stdin；数据库用户名和密码均不传输，无数据库操作。凭据字典 finally 清除；不归档安装文档、原始 console、完整命令或异常正文。

## 一次自有 console 与固定输入

mini上的适配器也以 Python3 -B -S 禁止字节码写入及site初始化。只连接固定 mini/console.sock 一次。初始只发空行并识别完整 login；已有 shell 拒绝，绝不接管或 exit。只有完整 Password prompt 后发送系统密码，再确认新 shell。系统认证沿 T261 的 login/Password 握手；没有数据库密码读取，故无需 T261 的额外 stty/read/export 凭据阶段，也不更改 TTY 状态。

先用两个固定 `command -v` 检查 python 和 sha256sum，缺项正常退出后只报对应固定 gap。guest 源被编码成 `repr` 生成的单行 ASCII Python 字符串字面量；片段最多48编码字符，经 shlex.quote 后每条命令（含换行）最多192B。收到独立递增 SETUP marker 和完整 shell prompt 才发下一片。编码中的换行均为反斜杠序列，shell 实际输入不含物理换行/PS2；源码中引号也不改变组装结果。固定 Python bootstrap 只在空 builtins 的 eval 环境解码这个内部固定字面量，再执行其源，不接收任意用户程序。

当前 guest 5498B，字面量5654B，118条准备命令，实际最大命令146B。保持 T261 的共享8秒 setup、15秒 probe、50秒 SSH、180秒全局 deadline、2MiB累计 console 接收限制；BEGIN 握手最多8秒，其余普通prompt阶段最多8秒。118次响应是否能在真实8秒内完成尚未验证；现有公共 T261/T262材料没有逐片延迟依据，因此没有为方便运行扩大预算。root 若认为预算不足应先独立审查，不能在超时后自动重试或就地放宽。

执行结果无论正常还是明确失败，都在确认 DONE+shell 后仅发送一次 exit，确认 login 才归档成功。未知 prompt、错marker、仅命令回显、传输异常和logout未确认均停止、只关闭本次socket；无盲exit、重试、信号、服务写入或恢复动作。一次会话避免 T259/T262 所记录的反复登录退出抖动；不声称该历史问题根因已证。

## 旧 guest 的最小内建依赖

既有 T211/部署 helper 证明该环境曾执行 `python -c` 并导入 os/glob/pipes；这些公开证据没有 Python 具体版本。不能据此声称有 hashlib/json，也不能强加只支持 Python2.6 的 dont_write_bytecode 门禁。

本 guest 用 `python -S` 禁止 site 初始化，仅导入 sys 和确认存在于 `sys.builtin_module_names` 的 posix。文件读取、数字/字符串解析、ELF头拆解均用内建功能，不导入 os/re/struct/stat/subprocess/binascii/codec，也不做字符串 decode；避免旧 Python 导入 .py 时写 pyc。SHA 借旧 posix.popen 调用固定 sha256sum，返回 close() 必须为 None（旧Python成功约定）；非零或整数0均拒绝。命令文件参数只来自已绑定的固定 proc exe 或映射路径，且仅 ASCII 绝对路径安全字符 `/A-Za-z0-9_.+-`，拒绝空白、引号、反斜杠、美元/反引号/分号及 `//`、`/./`、`/../`，不接受 shell 元字符。

如果缺 python、sha256sum、内建 posix 或 posix.popen，报告对应固定 gap 并正常退出。这里只记录待 root 决定的缺口；不安装、更换解释器、修改服务、寻找其它目录或降级执行。Python2.4 兼容性来自所用语法/内建API选择和mock逻辑，尚未在真实 guest 验证；不声称 Python3 的 posix 有 popen。

## 绑定、读取与一致性

1. 有限枚举 `/proc` 的数字条目，最多8192总条目、4096数字PID；只对数字条目读 `/proc/PID/exe` 链接，不读 cmdline/environ/cwd。仅精确链接到 `/root/mm2/server/zs1/ZoneServer` 与 `/root/mm2/server/zs2/ZoneServer` 的两个目标可继续；缺失、重复或目标deleted链接失败。不沿用4894/4895。
2. 对这两个目标读取 stat 的 starttime（正确越过含空格/括号的 comm）、exe ELF32小端/i386/ET_EXEC头及完整 SHA。只有两者 SHA 均为 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` 后才读取任何 maps。
3. 每个目标仅读取其精确 maps（每份最多1MiB）。按已映射 basename 提取 libm 与 libgcc_s，各必须唯一绝对路径；允许同库多段映射，不允许多个候选文件、deleted或不安全路径。需要 maps 的dev/inode与该文件 stat 相符，避免当前磁盘同路径已替换却仍冒充映射文件。
4. 只读这些映射文件的字节数、完整SHA和52B必要ELF头。文件须普通文件、52B..64MiB，ELF32/小端/i386/ET_DYN、版本1、ehsize52。fstat/stat的dev/inode/size/mtime/ctime前后相等；sha256sum的唯一输出必须精确对应当前路径。没有扫描/lib目录、猜发行版或从SONAME推断路径。
5. 第一轮两个目标全部读完后，第二轮逐目标重新核starttime/exe路径/hash、映射路径/段/dev/inode、库size/hash/header与stat元数据，再核maps及starttime/exe。任何变化、读取失败或来源不一致都不发布部分目标/库结果。重复观察不是原子快照，也不能排除两次观察间短暂变化。

成功输出仅两个绑定PID/exe路径/starttime/固定SHA，各自两库的路径/字节数/SHA/52B ELF头及一致性标志，外加必要门禁、来源指纹和固定诊断。raw maps只在guest内存，不传出、不归档；不输出地址段/无关映射/原命令或密码。

文件身份不能证明页内存未被修改、运行时符号插入/PLT解析、powf实现返回精度、FPU控制字、精确收费或实际9C税。`exact_target_fee_verified=false`、`fpu_state_known=false`、`library_bytes_archived=false`保持不变。本次size/hash仅作为后续root有限取库依据；无库下载/函数调用/游戏动作或消费许可。

## 离线验证

`python3 -B -m unittest discover -s tests/unit -p test_runtime_math_identity.py -v`：21 tests PASS。真实guest逻辑在假builtin posix、内存/proc文件和假popen上执行，未读本机/proc。覆盖新PID绑定、精确exe路径、重复目标、ELF64/坏头、缺库/多库/deleted/错inode/路径注入、前后starttime/maps/hash变化、popen None/非None状态、严格输出及源漂移。

socket/SSH/HTTP/凭据测试均mock，覆盖单会话/一次退出、已有shell拒绝、marker错序/仅回显、依赖缺口正常退出、退出未知不重试、短命令及源码逐字重组、DB凭据未进入SSH、前后离线不符无部分结论、失败后最终GET、CLI frozen门禁/任意参数拒绝/重复JSON键。额外真实本机 `/bin/bash --noprofile --norc` 只执行收到的短赋值和printf，将组装字面量送回本地验证与原源逐字相同；没有执行 bootstrap 或guest源。

root 后续需独立审查、冻结摘要、确认当前独占及网关状态后才决定是否执行。本工具准备不构成真实执行授权，本报告没有新增实服数学库观察。

## Root 实际01失败与最小诊断补丁

本节真实观察全部来自 root 转交，agent 未读取运行报告、进程或配置。root 告知：冻结 `b676c51816aa0c7abdb590b2a9ac7635ee72a169` 的01执行总耗时4.36秒，完整传输且 console 正常退出；前后 offline6/close5不变。原报告 `var/t264-runtime-math-identity-01.json` 为 `identity_rejected`、`stage=result`、received17192，没有可用库字段。原泛化报告保留不改；这仅说明该版8秒setup实际完成，不能从泛化失败推断任何目标库路径、hash或失败根因。

此次补丁只增加失败定位，原枚举/读取/校验/退出行为及时间预算不变。对原32条 `need` 首参数的AST表达式集合做独立摘要校验，仍为 `970fe98ee16e271f3ffba8968d830fc82b52e8267396e8d5cb761164c5d618cd`，测试固定该摘要，避免以诊断名义放宽条件。

失败记录只含四个严格白名单字段：

- `stage`：discovery、exe_initial、maps_initial、library_initial、exe_final、maps_final、library_final、publication。
- `check`：process_discovery、process_identity、exe_hash、read_bound、file_stat、elf_header、sha256、maps_parse、maps_device_inode、library_cardinality、stability、publication。
- `target_ordinal`：-1表示尚未绑定当前目标；0/1分别是固定zs1/zs2顺序，不输出失败阶段的未知PID。
- `library_kind`：none、libm、libgcc_s。不输出路径或原始观察数值。

显式条件失败报当前固定检查类别；异常只报事先设置的固定操作类别，不含异常类型/正文。该类别标识“失败发生在这项检查或读取”，不把I/O异常断言成已证数据不符。guest的单条失败记录通过完整RESULT/DONE包围及正常退出后，remote和host分别严格检查四键、枚举与类型；未知/重复/附加行返回固定invalid_probe_reply，不保留原文。只有result阶段、probe已发送且正常logout的identity_rejected可携带guest_diagnostic。成功结果不能夹带诊断；未取得库结果时依然不发布部分目标或库结论。

诊断后guest源7012B、编码7210B、151条setup，最长命令仍146B；增加的33轮也不扩大共享8秒setup。01的4.36秒不构成新版本的时限保证，下一次是否执行仍需root重新审查/冻结。

本次离线验证：28 tests PASS，新增真实guest函数失败到remote/host的贯通测试，精确覆盖目标发现、第二目标坏ELF、maps inode/缺库、库ELF、二次映射变化、异常正文脱敏、所有未知诊断字段/类型/上下文拒绝；序列化SSH适配器在独立空globals与假socket中执行，确认白名单依赖完整。原真实Bash仅赋值重组测试继续通过；未真实联网或执行guest探针。修改仍仅原三文件，不提交、不修改原失败报告。

## Root 实际02与旧 Python 兼容修正

root 转交：02冻结 `398bee1` 正常退出、耗时5.14秒，前后offline6稳定；诊断为discovery/process_identity/ordinal=-1/library_kind=none。agent没有独立读取实际报告、guest进程、配置或解释器版本。root指出新诊断调用了 `paths.index(...)`，而旧Python的tuple没有该方法；该调用可在尚未设置ordinal时抛AttributeError，与02阶段相符。**这是新补丁的兼容性缺陷，不能据此声称02根因已在guest证明；01没有该调用，更不能将01归为同因。**

三处tuple.index改成固定两路径比较的 `ordinal_for`，仅用普通if/return返回0、1或未绑定-1；不使用Python2.5才加入的条件表达式。测试把paths换成明确拒绝index属性的LegacyTuple，直接运行完整guest逻辑并取得原成功记录，证明工具不再依赖tuple.index。原32条need谓词摘要仍完全不变。

已逐项检查guest语法/API：无with、条件表达式、结合except/finally的try、except-as、集合字面量、集合/字典推导、格式化字符串、注解、nonlocal或现代异常链语法；只保留sys/内建posix导入，普通列表推导、元组切片/解包、旧式except及百分号格式化。字符串方法限startswith/endswith/find/rfind/strip/split/rsplit/splitlines/join，列表append、字典keys，文件read/close/fileno及既有posix API；sorted和str.rsplit按Python2.4下界选择。这个静态审查和mock不等同于运行真实Python2.4，更不证明guest实际版本；若实际更旧或缺某项API，保持拒绝并报告固定类别。

新增第五个guest_diagnostic字段 `exception_kind`，只允许none、AssertionError、AttributeError、NameError、TypeError、OSError、IOError、ValueError、other。none专用于显式need拒绝；异常按固定内建类判断，只有不匹配者为other，不读取或输出异常名称字符串、正文、参数或traceback。Python2的IOError/OSError在测试中分别模拟，不用当前Python3的别名关系冒充旧行为。publication阶段也不再把诊断用的库kind变量覆写为指纹tuple，确保异常诊断字段仍是固定枚举。

按root追加要求，同一次guest运行在RESULT后输出固定T264_VERSION标记，仅携带 `sys.version_info[:3]` 的major/minor/micro。remote和host严格要求恰三个0..255整数（bool也拒绝）；成功及确认正常退出的明确guest失败保存为guest_python_version。没有sys.version字符串、路径、编译信息或额外console。模拟版本2.3.4且sorted缺失的guest失败贯通测试同时保留三整数及NameError，说明后续可区分版本缺口与显式身份拒绝，**该版本仅测试fixture，非实际guest观察**。

本次33 tests PASS，包括旧tuple无index的成功路径、guest全部8类异常到remote/host贯通、显式拒绝与异常区分、未知异常类型/额外字段拒绝、版本元数据成功/明确失败保留、越界/缺项/字符串/bool版本拒绝、独立序列化适配器，以及真实Bash只重组文本验证。当前guest7521B、编码7735B、162条setup，最长命令146B；共享8秒setup及所有既有预算不变，不能用02耗时保证下一版时限。

本次仍只改原三文件，未提交、联网、实服操作或修改01/02原报告。实际guest版本、01失败原因、目标数学库身份仍待root另行审查冻结后有限读取；不提前宣称已证明。
