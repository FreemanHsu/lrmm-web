# T271 — 运行库探针按已验证 cwd 角色绑定

2026-12-07；root 分派基线 `59b855e`。仅修改 `tools/check_runtime_math_identity.py`、对应单测与本文。未提交；未执行 HTTP、SSH、console、SQL、进程查询/控制、配置/secret/journal/cache 读取或库执行。T264 历史任务和失败报告保持原样。

## 已有事实与修复范围

root 转交 T264 实际03：正常 console 退出，guest Python 2.4.3，`identity_rejected`；诊断 `discovery/process_discovery/target_ordinal=0/library_kind=none/exception_kind=none`。结合该冻结版控制流，定位到 `need(exe not in targets)`：至少两个精确候选共享 zs1/ZoneServer 路径，不能按一个文件对应一个进程绑定，也不能选首个 PID。03未取得数学库身份；01泛化失败不能倒填相同原因。上述实服信息由 root 提供，本任务未独立联网复验。

T211 `EXPECTED_ROOTS` 和 `validate_deployment` 固定两项 cwd/script，完整125文件清单分别绑定一个 PID；`validate_fingerprints` 只验证这些 PID 的 exe 字节 SHA 和 zs1 磁盘 SHA，并未证明分别使用 zs1/zs2 路径。本地读取 T211 归档，按 UTF-8 原路径字节计算 SHA256，结果为：

| cwd 角色 | cwd/script SHA256 | T211 历史 PID |
| --- | --- | --- |
| `/root/mm2/server/zones-a` | `b93c8d1d397960489b10b8c3a216e407daf7247206fc366a3f268a98a4103929` | 4894 |
| `/root/mm2/server/zones-b` | `aadaf80f13ff624ae5415749ed9b30a12d8070af362ee991f8d7e25e25f1b664` | 4895 |

两项逐字匹配 `docs/evidence/t211-starter-npc-deployment-01.json` 的 `script_root_sha256`，且同 PID 映像均为 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`。不复用历史 PID，不将 script root 文本 hash 称作当前目录内容 hash。本次不新增脚本/目录读取。

## 绑定与读取边界

仍只有限枚举 `/proc` 数字 PID 并读 exe 链接。仅 exe 精确命中原两路径 `/root/mm2/server/zs1/ZoneServer` 或 `/root/mm2/server/zs2/ZoneServer` 后，新增读取该 PID 的 `/proc/PID/cwd` 链接。每个 cwd 必须精确命中上述两个角色，且每角色仅一个 PID；未知、缺失、deleted 或重复 cwd 一律拒绝。两个角色允许共享任一白名单 exe 路径；所有候选仍须完整固定 exe SHA、ELF32 i386 ET_EXEC 校验。额外白名单 exe 候选不能忽略或任选其一。

进程身份元组为实际 exe 路径、stat starttime、cwd；发现候选与初始身份必须一致，每次原先的身份稳定检查都包含 cwd。固定顺序 zones-a、zones-b 发布，不依赖 `/proc` 枚举顺序或 PID 大小。成功记录新增 cwd；host 严格核 cwd 顺序、唯一 PID、实际 exe 路径白名单及 SHA，JSON 中逐项发布 `role`、`cwd`、`exe_path`、`exe_sha256`、PID 和 starttime。失败仍不发布部分结果；诊断 ordinal 0/1 现对应 zones-a/zones-b。

所有映射与库文件校验保持：libm/libgcc_s 唯一路径、safe path、maps dev/inode 对应实际文件、普通文件/大小/ELF头、完整 SHA、stat/fstat 元数据，以及两个进程第一轮全部结束后才第二轮复核。`read/digits/hexnum/safe/stamp/fingerprint/library_kind/mappings` 八个函数 AST 与基线相同，固定摘要 `e9357ef07de686d84ab0486bd36d04c9c07e540da18a0fc34a0e25602d89b221`；原32谓词总摘要因明确授权的绑定条件变化已不适用，未声称原全部谓词不变。

仍不读 cmdline/environ/config，不遍历新目录，不执行/下载库，无重试、恢复、游戏动作或消费。guest 源7789B、编码8011B、167条 setup（较前版增加5条）；完整命令最大146B，仍小于192B。共享8秒 setup、15秒 probe、50秒 SSH、180秒总期限和2MiB console限额均未变；未据历史耗时保证新版本能在时限内完成。Python2.4 guest 继续仅 sys/内建posix，不引入 tuple.index 或新语法；本地mock覆盖旧tuple行为，但不是实际2.4解释器执行。

## 显式 root 离线身份声明

新增必填 `--expected-offline-epoch` 与 `--expected-close-epoch`，只接受规范正十进制整数、小于2^32，close 必须等于 offline−1。工具不猜当前值，不从 GET 自动跟随变动；每次原有前后采样都精确匹配传入身份。仍固定 standalone/offline、connected=false、ready=false、retry=0，完整 close 和恰 `login,manager,zone` 单 Zone 顺序。world=null 仍由 root 在实际运行前另核，本工具原 `require_offline` 投影没有声称验证 world。

报告 `offline_identity_root_attested` 保存该固定身份，明确为 root 声明；PID/loaded commit/独占租约声明以及非持锁边界不变。新 CLI 不含默认 epoch；测试中的6/5和8/7只是 fixtures，不表示本任务观察到新状态。root 后续必须以实际新事实审查冻结摘要，并显式提供两参数，才可考虑一次有限取证。

`source_fingerprints` 保留原9项，加入本任务、T211工具和T211任务共12项，T211证据原已在清单；每次原有 source drift 检查覆盖它们，不放宽其余来源匹配。

## 离线验证与限制

验证命令：`python3 -B -m unittest discover -s tests/unit -p test_runtime_math_identity.py -v`。测试包括共享exe/不同cwd成功、反向PID角色顺序、重复/未知/缺失/deleted cwd、每个身份边界换cwd拒绝、exe先变未知时不继续读cwd、exe初始/二次hash变拒绝、host错序/重复/未知角色拒绝、严格CLI epoch与固定采样拒绝漂移、T211本地hash绑定，以及原maps/文件/传输/脱敏/单会话退出全部回归。最终41 tests PASS（0.297秒）；`git diff --check`通过。交付摘要由交付消息给出。

单测所有 guest I/O、HTTP、SSH、console 和凭据均 mock；已有真实本机 Bash 测试只重组固定源码字面量，不执行探针。本任务未新增实服证据；实际数学库身份、FPU状态、精确收费仍未证，`exact_target_fee_verified=false`、`fpu_state_known=false`、`library_bytes_archived=false` 保持。
