# T461 固定只读仓库 NPC 配置观察

隔离基线 `5ad0d00`；分支 `codex/t461-storage-configuration`。仅交付本工具、专属测试及本文，待 root 验收。子任务没有读取凭据、SSH、SQL、API、账号、网关或进程，也未执行仓库操作。

唯一 SQL 为：

```sql
SELECT idx,type,birth_zone_idx,birth_zone_x,birth_zone_y FROM S_Data.s_npc WHERE type=3 AND birth_zone_idx IN (57,111,112,130) ORDER BY birth_zone_idx,idx LIMIT 65;
```

字段复用 `check_npc_configuration.py` 已有五公开数字列，仓库 type3 与候选地图由 T459/T460 提供。仅接受 0–64 行；第 65 行显式拒绝超界，不截断。全行严格五整数，唯一 u16 idx、固定 type3、固定地图集合、u8 坐标、严格地图/idx 排序。NULL、负数、布尔、字符串、错误长度及重复均拒绝；零行只表示本次配置观察为空，不证明仓库服务不可用。

安全传输沿 T442 使用 `check_starter_reward_save.REMOTE`：已有 console shell 拒绝接管，一次登录、一次固定 SELECT、完整 logout；无重试。凭据经原 helper 只在内存及 SSH stdin 传入，不放 argv；DB 密码使用关闭回显的 read/export，查询后 unset，沿原正常 exit 清理。异常不盲发 exit、不复用他人 shell，未知 logout 要由 root 后续处理。成功 stdout 只接受精确结构；错误诊断仅原 helper 枚举和数字白名单，不保存原 console/stdout/stderr 或 exception 文本。

唯一局部 transport 调整是精确替换原数字行过滤器：保留所有含 tab 的行及单列数字/NULL行，将非数字转成 None 供完整校验拒绝，避免 NULL 行被过滤后冒充合法零行。登录、命令分片/引用、限时、字节上限、凭据和退出逻辑不改；原片段不再唯一匹配时 import 直接拒绝。

`--help`、import、`--print-source-digest` 仅本地。源清单覆盖本工具、测试、本文、两份参考工具及实际导入链；执行前及凭据加载前后/最终核源字节与完整 40 位 HEAD commit 一致且全部跟踪。digest 不运行 Git/网络/读取凭据。真实执行仅 root 持当前单一操作权时使用：

```sh
python3 -B tools/check_storage_configuration.py --print-source-digest
python3 -B tools/check_storage_configuration.py --exclusive-root-lease --allow-read-only \
  --source-commit <完整当前HEAD> --source-digest <审阅后摘要> \
  --setup-doc <既有私有安装文档> --output var/t461-storage-configuration-01.json
```

操作权是明确 attestation，报告 `lock_acquired=false`，不伪装系统锁。无需启动 gateway 取得 offline state，不调用 API、不登录游戏、不读取进程或账号/存档表。新输出限制沿原 helper：本树 var 下未存在的 JSON、拒绝路径 symlink，排他创建。报告保存 source/hash、固定 SQL/hash、数字行及范围限制，不复制配置凭据路径。

离线验证命令：`python3 -B -m unittest discover -s tests/unit -p test_storage_configuration.py -v`。覆盖实际固定 SQL、真实替换 parser、NULL/负数/长度/重复/排序/u8/u16/零行/65行，传输失败与无秘密诊断、help/digest 不联网、源跟踪/HEAD/字节门禁、凭据字典清理和排他报告。首轮 12 项通过；补充实际完整 remote 程序的合成 socket 检查后，最终 13 项通过（包括零行、NULL 保留、一次查询及 logout）。无真实网络或数据库访问。

边界：此查询只观察数据库配置，不证明服务运行内存、当前 kind5 索引、服务可用性、仓库打开/存取/费用/恢复或保存通过。没有实服结果，不能预填 NPC 行。原传输模糊故障清理/退出保持未知，不进行自动补偿。

每个里程碑仍由 root 核对停写、验收集成与补丁等价，归档必要材料后清理任务 worktree/临时分支；当前待验收保留。本任务必要复现代码/测试/说明全部跟踪，无仅存 var 的交付材料，无权修改 main 或对外推送。
