# T338 — 固定数学探针 guest 运行器（准备交付）

2026-12-07，root 分派基线45c3033，独占 worktree/分支 `codex/t338-math-probe-runner`。仅新增运行器、14项有限单测和本文；未修改公共代码、原工具、缓存、CURRENT或CONTRACTS。已读CURRENT/CONTRACTS、T274/T277及现有console、离线GET和凭据helper源码。**本agent没有实际console/HTTP/SSH、原ELF执行、凭据读取、SQL、服务进程访问或游戏操作。** 交付后由root单一操作权审查冻结再执行，不是新的执行授权。root实际01及本次离线诊断另见文末，不覆盖旧证据。

## 固定来源与入口

依赖先集成T335提交 `f08c275d04861deb1d128d7a472b9edc7727adc0`。只接受仓库固定 `tests/fixtures/t335-revive-math-probe/profile.json`，完整文件SHA256 `25f156e637547dd52ad4370bd77f20453ae67287b9fb5313f34dbed9691c21ec`。读取JSON之前核SHA；不执行builder或clang，不接受manifest/ELF/命令/guest路径/服务PID输入。

固定ELF163840B、SHA256 `5b68569692aad9598499ceacd0c74f3bf6df10673ff8e6faae8640fcfc3a5f9e`。guest固定 `/lib/libm-2.5.so` 206372B、SHA256 `e56441932057c122b093d6a110a41960bcad19a4c77801c775b8c34f2d576db3`；来自同一原库的613B kernel、4B thunk、64B常量加已冻结header/stub。没有整个库上传、动态loader、完整wrapper或libgcc执行。probe自身只write/exit。

CLI必须显式提供 `--exclusive-root-lease --execute-fixed-probe`、`--gateway-pid`、完整40hex `--loaded-source-commit`/`--source-commit`、`--source-digest`、`--expected-offline-epoch`、`--expected-close-epoch`、`--expected-retry`、既有私有凭据文档 `--setup-doc` 和新仓库var内JSON `--output`。无历史PID/commit/epoch/retry默认值；retry是累计值，允许root显式声明1，不能强制旧0。PID及loaded commit只是root声明，不伪称进程读取证明。digest模式纯离线、不得混合运行参数，拒绝重复/缩写/未知选项。

前后只读GET固定 `127.0.0.1:18800/api/state`，禁代理/重定向、有界4MiB，核原始 `world` 存在且null，再核standalone/offline、connected/ready false、精确epoch/retry、close=epoch−1、complete及有序login/manager/zone。console失败仍尝试最终GET；源文件在前后采样及凭据装载后核稳定。没有重新启动网关、重做旧实验或读取journal。

## guest顺序与副作用

1. 同现成功login→Password→owned shell协议；已有shell直接拒绝，不接管、不发送exit。能力检查仅python/sha256sum。源码repr分片，每条输入含换行≤192B、每片独立序号marker和完整prompt，setup共享25秒。实际固定guest源码约6.6KB；尚未证明真实console吞吐。
2. Python2.4兼容源码父进程只导入sys、posix、time、struct；自有child另外导入标准resource。沿用 `python -S`，不生成模块。标准C扩展不强求builtin。先lstat固定libm为精确普通文件，sha256sum与前后stat一致。
3. host安全随机128bit nonce仅用于 `/tmp/lrmm-t338-<32hex>`，最终报告的 `guest_directory` 保留本次准确路径，便于root在清理未知时确认所有权；不增加路径输入。guest独占mkdir0700，umask0077；只在此目录独占创建probe/output0600；写固定ELF后核完整SHA、再将probe chmod0700。根据固定manifest读库切片构建，没有任意可执行输入。构建后再次核libm同一stat/hash。
4. fork得到唯一自有child PID，child导入resource并设置soft/hard `RLIMIT_CORE=(0,0)`、`RLIMIT_CPU=(20,20)`、`RLIMIT_FSIZE=(13631488,13631488)`，文件限制单位明确为字节，不经shell。然后stdout/stderr只指向自有output，直接 `os.execve(DIRECTORY+'/probe',[DIRECTORY+'/probe'],{'LC_ALL':'C'})`。resource缺失退出125，限制/exec准备失败退出126；父进程报告对应 `child_resource_unavailable` / `probe_not_executed`，不冒充探针已执行。父进程每20ms waitpid(WNOHANG)，time.time与posix.times elapsed任一达到30秒时只kill/wait此尚未reap的自有child PID。没有attach、/proc、服务内存、服务停止/修改、DB或网络probe。
5. child正常退出后有界读取output≤13MiB，要求精确12582976B与64B头。sha256sum完整结果，struct逐条扫描786432条，精确核CW/level顺序、有限非负int64范围、原FISTP位与记录binary32整数截断一致。解析独立20秒wall，每4096条检查；它不是超越数学正确舍入证明。本机合成测试只是parser/控制流验证，**不是guest耗时保证**；console probe总预算80秒、SSH135秒、外层180秒。
6. 另按每level比较12种模式的base_u32，统计65536等级一致/不一致数量、首分歧level与其12个base_u32。仅回传摘要、36条16/35/38目标记录、首分歧12值，完整12MiB输出不传console。顺序为PC24/53/64各RC nearest/down/up/zero，报告含12CW。
7. finally只unlink自己目录固定probe/output并rmdir；不递归删除、不碰其他路径、不重用碰撞目录。保留child退出状态、guest失败阶段、创建/reap/timeout/cleanup/probe完成事实。只有完整DONE+自有prompt才正常exit并确认login；已有shell或未知prompt不盲exit。失败不会自动重试/恢复。

## 事实保留与结果边界

mini逐阶段向SSH stdout输出脱敏checkpoint JSON，包含stage/登录确认/派发/退出确认，不返回原console、异常文本、命令或密码。SSH超时保留已收checkpoint；未确认值为null而不是伪造false。正常final可以明确已有shell拒绝、已登录但未logout、guest清理失败。无效结果记录不抹去已确认logout。原始失败stage与最终logout stage分开保留。凭据沿旧helper只在内存提取，仅系统用户/密码经SSH stdin传输，DB凭据不传，不入argv/stdout/report，finally清空字典。

报告绑定自身/单测/任务、固定profile/builder及helper源SHA，guest源码SHA（含本次nonce）、ELF/libm/output SHA、显式gateway/source声明和前后离线快照。成功称 `probe_observed`：同一console guest中的自有独立进程、固定原kernel、模拟正常wrapper的f32存储重载和原server截断。完整记录校验发生在guest，36样本在host重验。没有观察ZoneServer当前GOT/PLT、执行线程CW、进程页、税率或实际收费；`runtime_got_observed=false`、`service_thread_cw_observed=false`、`exact_target_fee_verified=false`。全域base_u32模式一致也不等于税后报价或消费授权。

若transport丢失，guest可能继续执行有限工作，cleanup/logout有可能未知；工具不会把失败泛化为没登录，也不以本报告自动启动第二次console。root另行决定后续，不能用合成parser样本充实机数学结果。

## 有限验证

`python3 -B -m unittest discover -s tests/unit -p test_revive_math_probe_runner.py -v`：14项通过，最新1.559秒。内存OS替代文件、fork/wait/kill和sha；全域数据为合成记录，包括0/1、4、1.5和4294967808，用于整数截断及u32比较oracle，不是原函数的等级结果。覆盖完整SHA/结构/36目标/全域一致性、末条损坏、child异常退出与cleanup失败分离、Python2.4语法子集、显式retry/null世界、SSH partial checkpoint、坏结果不抹掉logout、凭据不入argv/DB不传、失败最终离线采样、已有shell拒绝、192B输入/正常退出、dispatch断线不盲exit、CLI缺声明零I/O。有限子进程测试实际走mock fork=0分支，核三项限制→dup2→固定绝对路径exec顺序，以及resource缺失时只退出125、无exec；所有调用均内存mock，没有本机resource限制或真实子进程。新增诊断测试区分长度错误、头错误、struct错误和解析超时；超时/末条损坏都保留36已核样本而明确full_domain_verified=false。没有重复旧工具测试或全环境审计。

初交付只读T335 worktree冻结profile验证SHA，构造guest源码为ASCII并compile语法检查；未写或运行ELF。`git diff --check`通过。初交付没有真实guest结果；随后root实际01的观察及限制见下节，本agent不据此重跑。

root执行前审查修正：初交付69c8c24的shell `ulimit -f 13312` 存在512/1024块单位歧义，可能只允许6.5MiB，本修复明确废止该实现和13MiB旧推断；改为上述child专用resource字节限制与直接exec，并记录nonce目录。保留69c8c24历史，使用独立后续修复提交，不将旧准备当执行证据。

## root实际01失败后的最小诊断与目标前置

仅离线读取主库 `var/t338-revive-math-probe-01.json` 与已提交runner。root已原样归档01，SHA256 `631a4778e40caf1089be308cc58e188dd0506596f484ef876c3609c8811f4a98`。实际06:56:57.212548–06:57:23.847659UTC共26.635111秒；child正常waitstatus0、无wall超时，guest_stage=output，cleanup/logout确认，前后offline32/retry1/close31完整不变。它证明一次原固定ELF正常退出，**没有留下长度、header、输出SHA或任何数学样本，不能补造数值结论**。

旧output阶段混合read、长度/header、sha256、struct.unpack、CW/level/整数关系以及20秒解析期限，旧报告不足以唯一确定失败检查。26.6秒总耗时使20秒解析期限成为优先候选，尚未证实；child正常exit0与已修正的13MiB限制不支持文件限额中断假设。离线重核冻结profile：输出64+12×65536×16=12582976B，小于13631488B；生成的HEADER为64B原字节，ASCII源码使用Python2普通字符串及\\x转义，无unicode前缀或\\u转义，与profile逐字相等。尚无真实Python2.4解释器重放，不能排除其struct等运行问题。

补丁不改ELF/profile、CPU/wall/文件/传输预算、不重连、不执行。新增一行白名单 `T338_DIAG`：具体check、异常类别（无异常文本）、观察文件长度、header匹配、已验全域条数、解析毫秒、已计算的完整输出SHA、目标已验条数。区分output_stat/read/size/header/hash、target_unpack/order/value/integer/library_after、record_setup/unpack/order/value/integer、parse_deadline及最终库复核；未观察值明确unknown。成功记录增加诊断一致性核验，不把缺字段当成功。

长度/header/完整SHA通过后，先独立验证16/35/38各12CW共36条并复核固定libm。只有这36条全部通过才标targets_complete；随后执行原全域扫描。若全域解析超时或失败，保留36行、`targets_verified=true`、`full_domain_verified=false`、目标库前后匹配及具体失败诊断；总体仍failed，不标probe_observed，不发布全域模式一致性结论。目标不完整时不输出半份样本。原全域缺口保留，不能以此迫使重跑或阻塞当前三等级的已证结果使用。

全域循环从module作用域移入函数，绑定unpack/truncate/控制字到局部变量，避免786432次扫描中的重复global字典查找；整数条件、顺序、u32比较及每4096条检查20秒期限保持。没有每记录时钟调用，也没有延长上限。合成oracle覆盖非整数binary32与超过u32的整数，证明输出与目标/模式统计关系等价；它不是guest性能或原数学值证据。14项测试通过，等待root审查后决定固定02；本agent未执行。
