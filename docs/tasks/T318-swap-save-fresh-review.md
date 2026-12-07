# T318 — 交换后 SQL driver fresh 证据适配独立审查

2026-12-07，root 分派主库 `ccb2f2c21d13cdfa33b93c6b254b965837dad84b` 上未提交的 T310 driver；审查期间 root 另提交实际 T308-02 归档及 T317，最终当前源码冻结仍由 root 提交后负责。**本次有限审查未发现阻断 fresh 证据接续或固定 SQL 观察控制流的缺陷。** 这不是实际交换后 SQL 观察、当前执行许可或完整持久化验收。

只写本文及 `var/t318/`。已读 CURRENT、宠物/关闭/奖励相关 CONTRACTS、T300/T302/T309/T310/T311/T314/T316，完整 T310 driver、T308 fresh/失败桥接、fresh observer、直接复用历史 Git、T300 raw GET、T262 console、SQL schema/count/row validators 与 T309/T299 纯模型。没有修改代码、测试、公共文档、历史证据或 Git；没有 HTTP、SSH、SQL、console、浏览器、进程管理、凭据、配置、运行 journal 或共享 cache 写入。生成静态资源仅只读核 SHA。不新增默认 unit 或重复测试文件。

## 历史归档与来源检查

`var/t318/offline_review.py` 使用 socket、HTTP opener、credential、offline GET 和 console 失败哨兵；真实子进程只允许 `git ls-tree/show`。`offline-review-01.log` 退出0，实际执行1291次只读 Git 命令。七个固定证据 SHA 与 root 提供及 driver pins 全同，包括成功报告 `2b4f27217198bd70da49a48ce7820a6bb0624fa95c5a45bd5b74ac5b3f1a6def`、fresh boot `933755c5afcaf8db65c767aef55da6a4c1935c4d8fc8e6d0b2a926e39e582249`；完整结果在 `var/t318/review-evidence.json`。

实际重核 T300 133、T292 113、T296 116、T304 123、失败 T308 126、T312 两份各1个历史 tracked blobs，保留各自 commit/source envelope。另核成功 T308-02 的129 tracked blobs及 fresh observer 的历史 blob。相同不可变结果只在首次实际 Git 核验成功后于本次进程缓存，未用测试构造映射冒充历史来源。未入 Git 的169项历史生成资源仍要求当前静态字节严格一致，没有因 fresh 或旧源码不同而跳过。

T304/T300 loaded 分别核旧 `f002a6ab63fdd096348f9d1b01b50c610f0ff525` 的完整64 gateway inventory；T308-02/fresh boot 核新 `ccb2f2c21d13cdfa33b93c6b254b965837dad84b` 的完整64 gateway inventory，并与当前源一致。54个实际静态 body 摘要按各报告历史 source 核对，成功 T308 的对应当前字节另核；旧 tracked 工具/HTML 不错误要求等于今天工作树。源码对比仍不能证明运行进程内存，进程归属和 loaded 来源保留 root 独立声明边界。

当前完整来源读取320项；在新 driver 未入 Git 时调用实际冻结检查得到预期 `Untracked source refused`。完整 `validate_evidence` 语义通过时，**唯一人工替身是 prospective current commit 的当前冻结映射**。历史报告、历史 blobs、loaded inventories、生成资源、静态 body 和公开资产全部实际核验；不得将此结果写成当前完整 Git 冻结已经通过。root 提交最终 driver/test/task 后须以真实新 commit 重新运行全门禁，不保留该替身。

## Fresh 及失败桥接检查

原 T308-01 仍为 login-only failed；T312 原 cancel 仍为 failed-validator；独立零 POST closure 仍为 offline25/retry3/close24，完整有序 roles login+manager。复用固定 SHA 和原语义门禁，并额外核 T304 after、protected slot0 全行摘要、首次失败前 journal hash 和 swap→failed→cancel→closure 时间链；成功报告的完整历史映射必须包含全部旧历史与失败/关闭来源。

fresh boot 实际为 offline26/retry0、close=null、Zone0、空世界/选择/意图/包计数和原 creation watermark。完整 raw state 经原 fresh preflight 重算，摘要与成功报告首步一致；journal 仅接受四个摘要字段，严格整数 watermark26、固定 tombstone 和原 operation SHA，journal SHA 必须等于 T308-02 开始值。closure≤fresh boot≤T308开始；不错误要求重启后的 journal envelope SHA 等于 T304 退出 SHA，也不伪造 close25 或把累计 retry3 改写为0。

成功路径要求精确一次 login/select/logout 三 POST、body/响应及实际 events，完整 protected lobby 身份，online27/retry0/Zone1、context.last_close=null；最终 offline28/retry0/close27 complete、有序 login/manager/zone。六只完整120B及全部非宠公开值保持 T304 after，仅允许三个既有会话字段归一。原 receipt/operation 保持；不构造当前私有 owner/barrier 或用旧 journal snapshot 充当当前公开资产。

独立内存负例17项全部拒绝：fresh伪旧close、boot旧close、watermark bool、错误operation、缺raw world、retry3、零计数Zone键、投影bool/int替换、负年龄和1800秒外、最终retry1/retrybool/epoch漂移/close角色乱序，以及同时改source start/end/digest/tracked map的自洽伪历史、旧未入Git生成资源变化、新loaded inventory缺项。1800秒恰边界通过。未把改造结构写入历史归档或生产pins。

## 固定 SQL 控制流检查

T310直接复用同一 `QUERY_PLAN/QUERIES/run_console/total_deadline` 对象。固定九 SELECT 顺序为tables、schemas、counts_before、五表data、counts_after；先 schema/count 再 data，不扩表/列。每次dispatch之前消耗查询预算，异常不重试；首尾各一次及每查询前后合计20次离线采样，每次前后来源核对、固定证据/freshness核对和严格 raw world=null/完整close/retry0。首组门禁先于凭据提取。

48字符分片、192字节shell命令、8秒准备/READY/SET、15秒query、50秒SSH、2MiB输出和180秒总deadline沿用原实现。未知已有shell零SQL、不盲exit；仅自有确认查询终态正常退出。失败后样本失败不会抹去已保留诊断；凭据finally清空；没有部分comparison发布或自动重登、交换、补偿入口。

模型仍只允许两个实际SQL内部serial的order19↔3变化，其余选定值与公开资产严格比较。输出恒 `partial_field_observation`；347个实际selected列值和20个传输marker/name单元不混称。T310自身合成SQL/transport覆盖由root复跑，本审查没有另造数据库观察。

## 明确边界与最终交付

归档正向门禁采用 `finished_utc+1秒` 的离线参考时钟；这只检验历史当时语义，不表示报告在当前墙钟仍新鲜。真实每次采样仍必须1800秒内，过期只拒绝；本审查不授权自动重登以刷新时间。未运行真实 SQL、完整默认回归或任何游戏动作。

开始/结束审查的driver SHA均为 `d7521cf1398de84b2b965e1ece20e212a8c0aaed483d5858096214239244993e`。已收到T310最终停写消息并重新核对三文件SHA，driver与独立审查开始/结束时相同。最终测试SHA为 `d40182057035bab0286432c7d2531882c375bf8aa44ab16cc4df1fe28fbabaae`，T310任务SHA为 `f0f2c473ef39f42b2004dbdf405e1c39f205a74681494e6e477de53a7315831f`；T310最终31项/5.599秒日志已只读核验，新增实际fresh boot负例和main模拟流程也已静态审查。本任务不把他方测试日志冒称独立复跑。当前无阻断结论以固定报告及源码为界；root仍须独立完成最终提交、真实当前冻结和操作权/时效检查，不能将本离线审查升级为原子存档、未选字段、永久wire身份或崩溃耐久证明。
