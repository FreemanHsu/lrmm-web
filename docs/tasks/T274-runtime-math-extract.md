# T274 — 固定运行数学库字节获取工具（待 root 审查）

2026-12-07。root 分派基线 `b2560a1`；仅新增 `tools/extract_runtime_math_libraries.py`、`tests/unit/test_runtime_math_extract.py` 和本文。未提交，未执行 HTTP、SSH、console、SQL、进程查询/控制、运行 journal、秘密/配置读取、原镜像读取、实际库读取或库执行。测试临时目录只在 `var/t274-math-extract-work/`，内容均为合成测试字节且测试后删除。工具准备不是本 agent 的实服执行授权；交付后停写，由 root 审查、冻结与独占执行。

已读 CURRENT、CONTRACTS、T258、T264、T271 及 T264 工具/单测。原工具和报告均未改。工具复用原 host helper、校验器与源指纹，并在新文件中保留可逐行审查的 guest/console 主体。测试用 AST 核对 identity、stamp、fingerprint、read、digits、hexnum、safe、exception_kind 八个函数与 T264 一致。

## 固定来源及读取许可范围

只认可本地公开归档 `docs/evidence/t264-runtime-math-identity-04.json`，完整 SHA256 必须为 `8365f9edb9b49dcf213cb8c5eba38e21a072162312bdadf1be36dae5c7e98334`。本任务已本地复算一致；这是 root 实际04的历史报告，不是新的实服观察。归档记录 Python 2.4.3、正常自有 console 退出、两个 cwd 角色均映射以下同一组文件：

| kind | 固定 guest 文件 | 字节数 | SHA256 |
|---|---|---:|---|
| libm | `/lib/libm-2.5.so` | 206372 | `e56441932057c122b093d6a110a41960bcad19a4c77801c775b8c34f2d576db3` |
| libgcc_s | `/lib/libgcc_s-4.1.2-20070626.so.1` | 45064 | `49c890d780e19824f4f59a8bc13827bd9692a01aeb2a6abfab1b86c841e635b4` |

未来运行仍有限枚举 `/proc`，动态绑定 `/root/mm2/server/zones-a`、`/root/mm2/server/zones-b`，每角色恰一个候选。历史4894/4895不写入程序，不作为未来 PID。仍识别 T264 两个白名单 exe 候选，因此不能忽略 zs2 候选；本次进一步要求每个候选实际 exe 必须与04一样为 `/root/mm2/server/zs1/ZoneServer`，完整 SHA 为 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`。未知/重复/deleted cwd、换 exe 或重启 starttime 不一致即拒绝。

maps 仍只在 guest 内存读取解析，不返回 raw maps、地址段或其他映射；libm/libgcc_s 每种只允许一个固定路径，**在对映射库路径调用 stat 或 fingerprint 之前就核固定路径**。保留映射 dev/inode 对应实际普通文件、ELF32 小端/i386/ET_DYN、size、完整 SHA、stat/fstat 的 dev/inode/size/mtime/ctime 一致性。没有目录搜索、任意路径/PID/程序/SQL选项或回退来源。

## 同一自有 console 内的顺序

1. 复用 T264 成功的 login → Password → 自有 shell、python/sha256sum capability 检查。初始已有 shell 拒绝，不接管、不发送 exit。
2. 固定源码使用单行 `repr`，最多48编码字符一片；每条 shell 输入（含换行）不超过192B。每片必须收到独立递增 `T264_SETUP` marker 和完整 prompt；共享8秒 setup，不以命令回显当确认。bootstrap 以空 builtins eval 只解码内部固定字面量，然后 `python -S` 执行。
3. 完成原两轮身份检查：两个角色第一轮全部完成后，再逐角色复核 exe/cwd/starttime/hash、maps、库 fingerprint。两库必须精确匹配04固定 path/size/SHA，两角色引用相同文件 identity。
4. 两轮全部通过后，仅对两份固定库**各一次** `read(size+1)` 取得 payload；读取前后 stat/fstat 相等、长度精确等于固定 size。头部读取和 `sha256sum` 指纹读取是身份验证，不冒称总磁盘读取仅一次。没有 guest 临时文件、库下载命令或额外导入；只导入 sys 与内建 posix，依旧不写 pyc。
5. 两份 payload 均在内存取得后，再完整执行一轮原最终检查，逐角色重新核 exe/cwd/starttime/hash、maps、文件 fingerprint；任何变化均不输出进程记录或 payload。此后才生成成功记录与 hex 行。
6. 输出两个角色原 T264 元数据、`T264_IDENTITY_STABLE`、固定顺序 libm/libgcc_s 的 `T274_HEX kind index hex`，最后 `T274_EXTRACT_STABLE`。非末段512B，末段分别36B/8B；共493段，总251436原字节、502872 hex字符。每库索引从0连续递增，无法重复、跳段、换序、换库或夹带额外行。
7. 只有看到完整 DONE + 自有 shell 才发送一次正常 exit，并必须确认 login 才返回任何成功 payload。明确 guest 失败也在已确认 shell 下正常退出；未知 prompt、超时、错误 marker、断线、退出未确认均只关闭本次 socket，不盲 exit、重试或接管后续 shell。

guest/remote/host 沿原枚举诊断，仅新增 `library_payload` stage 和 `payload_read` check；异常仍只输出白名单异常类别，不输出原异常、路径、命令、凭据或 traceback。失败不能夹带部分 payload。

## 有界传输及外层门禁

8秒 setup、普通 prompt/BEGIN 最多8秒保持；固定扩大的是这次约503KB hex payload 的 **probe/transfer 总期限100秒、SSH总期限135秒**，并保留既有 **180秒全局 deadline、2MiB累计 console 接收上限**。没有可调 CLI timeout、自动加时或自动重试。100秒是供 root 审查的有限大块传输预算，尚未在真实 console 验证；T264 元数据15秒/SSH50秒不能直接当作这次 payload 的吞吐依据。当前 guest 约9.8KB、编码约10.1KB、211条 setup；8秒内能否完成仍须真实执行证明，不能拿旧成功耗时担保。

CLI 必填 `--exclusive-root-lease --read-only --gateway-pid 54500 --loaded-source-commit 3041bb8fa927e84d8a9a4b8fd8fdd681b5a4ab6a`，以及当前工具 `--source-commit`、`--source-digest`、`--expected-offline-epoch`、`--expected-close-epoch`、既有私有凭据文档 `--setup-doc` 与新输出目录 `--output`。source commit 是 root 对当前工具版本的声明，loaded commit 是 root 对仍运行网关的声明，digest 单独绑定实际源字节；没有把 Git 字节称为进程加载自证，也没有获得跨进程锁。

两 epoch 无默认值，严格正整数且 close=offline−1；前后两次 GET 精确匹配显式传入的完整离线投影：standalone/offline、connected/ready false、retry0、complete close 与有序 login/manager/zone。8/7仅测试fixture/04历史值，未来不能自动沿用。沿用 helper 不输出 world，本工具也不冒称独立验证 world=null；root 应在新的独占执行前另核当前事实。console失败仍执行最终 GET，失败或源漂移均不得发布库。

16项 source fingerprints 绑定新三文件、固定04归档、原 T264工具/单测/报告、T271报告、T211工具/报告/归档、T258/T261报告以及三份既有认证/只读 helper。每个采样前后和最终发布前检查漂移；digest模式离线且不能混合运行参数。重复、缩写、未知CLI参数均拒绝。凭据沿既有 helper 只在内存装载；仅系统用户/密码送 SSH stdin，不入 argv，DB账号/密码不发送；finally 清空凭据字典。

## host 验证及发布

remote先按固定行数、字符、库顺序、索引和精确段长限制回传；host再检查同样规则，原角色/ELF元数据、两份完整 SHA256、固定长度和 payload前52B与两角色ELF头逐字相等。任何 payload损坏、重复、缺段、错序、错库、ELF64或元数据不符均拒绝。

输出必须为仓库 `var` 的**直接新子目录** `t274-[a-z0-9-]+`，拒绝任何已有目录/文件、符号链接、`..` 或任意外部路径。通过全部核验后，先独占创建0700目录，在自有 `.pending` 子目录以独占写入方式写两库和脱敏 report并 fsync，然后一次 rename为 `artifacts`；使用者只认 `artifacts/report.json` 的 `libraries_archived`。不覆盖/合并已有输出。写入或 fsync失败删除本次自有 stage，绝不发布半份库；失败只尝试在新的输出目录写脱敏 `report.json`，不包含库、hex、原始console或部分角色结果。进程崩溃可能留下未发布 `.pending`，这不是完成标记，也不自动恢复/重用。

成功 profile 只为 `fixed_runtime_math_bytes_for_offline_disassembly`；即使成功归档仍保持 `exact_target_fee_verified=false`、`fpu_state_known=false`、`library_functions_verified=false`。反复身份采样不是原子快照，不能排除观察间短暂变化、进程页修改、符号插入/PLT解析、线程浮点状态，不能证明 powf实际返回精度或最终收费；本工具完全不执行两库、不调用其中函数、不发送游戏请求/9F、不授权消费。

## 离线验证

`python3 -B -m unittest discover -s tests/unit -p 'test_runtime_math*.py' -v`：65 tests PASS，含新增24项及原41项（1.280秒）。新增 tests 使用合成的251436B ELF头/填充字节和独立计算的测试 SHA，不需要/不读取实际库。guest所有文件/posix/popen、socket、SSH、HTTP、凭据均mock；只在假内存 `/proc` 执行guest源码，绝不碰本机 `/proc` 或网络。既有41项中的真实 Bash 仅重组源码字面量，没有执行guest程序。

覆盖正常两轮+payload+复核顺序、每库一次整读、动态PID/cwd角色、04精确exe、错路径/size/hash、payload短/长/fstat变化、读取后maps/cwd/starttime/库变化；host损坏/重复/缺段/错序/错库/额外字段/ELF64；已有shell拒绝、错marker/回显、一次正常退出、退出未知不重试、2MiB超限、独立序列化适配器依赖、DB秘密不入SSH/argv、源漂移与前后offline变化；CLI无默认epoch/重复参数/冻结身份门禁、成功整包发布、各失败只有脱敏报告、已有路径/符号链接/任意路径/写入失败不发布部分库。

尚无真实执行、传输吞吐、字节归档或数学精度结论。root须先审查本交付、当前独占和离线身份，再冻结新的提交与digest并决定一次执行；未知结果不自动再次运行。
