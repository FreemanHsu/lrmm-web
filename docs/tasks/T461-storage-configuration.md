# T461 固定只读仓库 NPC 配置观察

隔离基线 `5ad0d00`；分支 `codex/t461-storage-configuration`。仅交付本工具、专属测试及本文，待 root 验收。子任务没有读取凭据、SSH、SQL、API、账号、网关或进程，也未执行仓库操作。

唯一 SQL 为：

```sql
SELECT idx,type,birth_zone_idx,birth_zone_x,birth_zone_y FROM S_Data.s_npc WHERE type=3 AND birth_zone_idx IN (57,111,112,130) ORDER BY birth_zone_idx,idx LIMIT 65;
```

字段复用 `check_npc_configuration.py` 已有五公开数字列，仓库 type3 与候选地图由 T459/T460 提供。仅接受 0–64 行；第 65 行显式拒绝超界，不截断。全行严格五整数，唯一 u16 idx、固定 type3、固定地图集合、u8 坐标、保留返回顺序并本地数字规范排序（root后续修正）。NULL、负数、布尔、字符串、错误长度及重复均拒绝；零行只表示本次配置观察为空，不证明仓库服务不可用。

安全传输沿 T442 使用 `check_starter_reward_save.REMOTE`：已有 console shell 拒绝接管，一次登录、一次固定 SELECT、完整 logout；无重试。凭据经原 helper 只在内存及 SSH stdin 传入，不放 argv；DB 密码使用关闭回显的 read/export，查询后 unset，沿原正常 exit 清理。异常不盲发 exit、不复用他人 shell，未知 logout 要由 root 后续处理。成功 stdout 只接受精确结构；错误诊断仅原 helper 枚举和数字白名单，不保存原 console/stdout/stderr 或 exception 文本。

原首次实现仅替换数字行过滤器以保留 NULL；真实01失败后，root 授权本次有限修复。现在同一查询命令先打印独立 `LRMM_ROWS_BEGIN`，原 `LRMM_QUERY_DONE` 保持；整条命令160字节（上限192），仍只一次 SELECT/login。仅唯一完整 begin 与 done 之间的数据块可解析，缺失/重复/错序拒绝；缺 done 或 done 后有 begin 时既有等待边界不能完成，按原超时关闭自身 transport，不盲发 exit。块内每个非空行都保留并严格检查五列，NULL/非数字转 None 后拒绝，不过滤成零行。echo/prompt 在块外，不作为配置行。

仅精确合法 success envelope（read_only=true、console_logged_out=true、固定 keys、合法 frame 枚举）通过后才解析配置。配置或已完成传输的分帧失败使用独立 ConfigurationFailure：保留已确认 login/logout，诊断只含固定 stage/reason、row_count、1起算首失败行号与列数，不输出原字符串、原数字值或异常正文。JSON/envelope 无效仍保持 transport/invalid_reply 与退出未知；不能仅看到一个 logout 字段就信任其来源。源安全替换片段不再唯一匹配时 import 直接拒绝。

`--help`、import、`--print-source-digest` 仅本地。源清单覆盖本工具、测试、本文、两份参考工具及实际导入链；执行前及凭据加载前后/最终核源字节与完整 40 位 HEAD commit 一致且全部跟踪。digest 不运行 Git/网络/读取凭据。真实执行仅 root 持当前单一操作权时使用：

```sh
python3 -B tools/check_storage_configuration.py --print-source-digest
python3 -B tools/check_storage_configuration.py --exclusive-root-lease --allow-read-only \
  --source-commit <完整当前HEAD> --source-digest <审阅后摘要> \
  --setup-doc <既有私有安装文档> --output var/t461-storage-configuration-01.json
```

操作权是明确 attestation，报告 `lock_acquired=false`，不伪装系统锁。无需启动 gateway 取得 offline state，不调用 API、不登录游戏、不读取进程或账号/存档表。新输出限制沿原 helper：本树 var 下未存在的 JSON、拒绝路径 symlink，排他创建。报告保存 source/hash、固定 SQL/hash、数字行及范围限制，不复制配置凭据路径。

离线验证命令：`python3 -B -m unittest discover -s tests/unit -p test_storage_configuration.py -v`。覆盖实际固定 SQL、真实替换 parser、NULL/负数/长度/重复/排序/u8/u16/零行/65行，传输失败与无秘密诊断、help/digest 不联网、源跟踪/HEAD/字节门禁、凭据字典清理和排他报告。首次实现13项通过；本次保留原覆盖并扩展为15项离线测试，覆盖实际完整 REMOTE 的 tab 回显、正常/NULL/空/65行、重复标记及缺/错序完成标记超时；纯 parser另核缺/重复/错序标记。配置失败明确诊断和已知 logout 保留通过。无真实网络或数据库访问。

第一次真实执行由 root 在主库 source `29b6a7f12e44ad170eb299294f37aecab2d9a247` 于 2026-12-07 14:48:19–22 UTC 完成，`var/t461-storage-configuration-01.json` 保持 failed/transport/invalid_reply，SHA256 `850fd841397f91db119385a265459e544e52bc6334f20db3438394e783fad01b`。原回复未保留，不能确定是回显、配置边界或其它原因，不能追溯将原报告改成成功或已退出。

root 随后以严格绑定上述 SHA 的独立只读 prompt 检查取得 `var/t461-console-inspection-01.json`：prompt=login、console_logged_out=true、received_bytes=92，仅发 newline，无凭据、SQL、login 或 exit。这确认检查当时 console 已退出；不补造第一次执行的具体回复/配置。本子任务只离线读取上述两份报告、修改分派三文件与测试，未做任何网络重试。后续新的固定查询由 root 验收集成后独立编号执行。

边界：此查询只观察数据库配置，不证明服务运行内存、当前 kind5 索引、服务可用性、仓库打开/存取/费用/恢复或保存通过。没有实服结果，不能预填 NPC 行。原传输模糊故障清理/退出保持未知，不进行自动补偿。

每个里程碑仍由 root 核对停写、验收集成与补丁等价，归档必要材料后清理任务 worktree/临时分支；当前待验收保留。本任务必要复现代码/测试/说明全部跟踪，无仅存 var 的交付材料，无权修改 main 或对外推送。

## root第二次真实观察与已知排序假设复用

source dfecc7e 的02明确失败configuration_rows/row_order，2行、第2行、5列，console已确认正常退出；未接受配置，report SHA6b283aed09eba94f8136a733704645b0e979f3eec57e82957a08fc841519f56d。不能据此回推01根因。复用T220已记录的同一s_npc排序陷阱：既有schema只知列名，SQL ORDER BY未证为数字类型；初始任务要求强制numeric顺序是错误假设。root保留完全相同SQL和唯一性/域/长度/NULL/65行限制，保存observed_rows原序，rows仅本地按(map,idx)规范排序。新增词法式1/118/16、反序、跨序重复检查，不改服务器或SQL，也不宣称实服列类型已知。
