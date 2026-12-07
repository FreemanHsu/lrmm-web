# T228 — 固定奖励配置只读探测工具

2026-12-07；分派基线5280b0e，依赖T225最终版已由root冻结为54154c3（本任务不运行Git）。本任务独占 `tools/check_starter_manifest.py`、`tests/unit/test_starter_manifest_probe.py` 与本文；未改公共代码。已读CURRENT/CONTRACTS、T220工具与测试、安全helper、T225报告/归档工具及T201数量语义。只做本地实现、mock验证与离线摘要；未执行HTTP、SSH、console、SQL、游戏、进程或配置操作，未读取安装凭据。实际只读操作权仍仅root。

## 固定读取与安全门禁

工具供root后续单独取得操作权、冻结源码后执行。固定自有网关PID42453、loaded c4aaff5；严格standalone/offline5/retry0/connectedfalse/readyfalse，last_close epoch4 complete=true，roles精确login/manager/zone。PID/loaded/exclusive-root-lease是root声明，不是工具取得锁或证明进程身份。

五次独立console，各自必须明确回到login提示：

1. 固定 `/proc/4894/exe`、`/proc/4895/exe`、`/root/mm2/server/zs1/ZoneServer` 三份SHA256，全部要求 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`；不发现/替换PID。
2. 固定 `S_Data.s_item` 全列元数据：ordinal/name/DATA_TYPE/null/key，严格50列历史顺序。
3. 固定 `S_Data.s_monster` 同样元数据，严格31列历史顺序。
4. 两表schema均通过后，精确11物品×5列。
5. 精确4宠物配置×7列。

精确SQL只有 `fixed_queries()` 的四条字面量，CLI及remote payload均不收SQL、表名、ID、任意命令或路径参数：

```sql
SELECT ORDINAL_POSITION,COLUMN_NAME,DATA_TYPE,IS_NULLABLE,COLUMN_KEY FROM INFORMATION_SCHEMA.COLUMNS WHERE BINARY TABLE_SCHEMA='S_Data' AND BINARY TABLE_NAME='s_item' ORDER BY ORDINAL_POSITION;
SELECT ORDINAL_POSITION,COLUMN_NAME,DATA_TYPE,IS_NULLABLE,COLUMN_KEY FROM INFORMATION_SCHEMA.COLUMNS WHERE BINARY TABLE_SCHEMA='S_Data' AND BINARY TABLE_NAME='s_monster' ORDER BY ORDINAL_POSITION;
SELECT idx,type,maxCnt,duration,duration_type FROM S_Data.s_item WHERE idx IN (5904,5905,5906,5907,5908,5909,5910,8115,8326,8423,8593) ORDER BY idx;
SELECT type,start_base_level,restrict_type,sp,sexratio,duration,duration_type FROM S_Data.s_monster WHERE type IN (208,278,327,341) ORDER BY type;
```

元数据不包含默认值、完整DDL或别表。DATA_TYPE照实保存，不预填整数类型，不把varchar/text/nullable列本身当不兼容。固定50/31列常量在运行前通过T225 archive-only复核：item来自T091归档，monster来自research_core_save.py的AST常量；不读取外部frm/ELF/asm。未知列、缺列、多列、改序均停止；不能因显式SELECT成功绕过加载器列序核对。

成功路径有12次offline样本和27次源码检查。直接与传递安全helper、工具/测试/报告、T225工具与报告、两个schema归档、T201语义和T211部署公开证据共12份源码/证据纳入摘要。总deadline复用T190的180秒；单SSH上限50秒，每阶段有界，累计console输入上限65536B，每次只接精确行数/列数。既有安全helper提供固定本机GET/no-proxy/no-redirect、输出新建非符号链接var JSON、离线验证、凭据内存提取；没有调用旧通用任意SQL console路径。

finite adapter沿T220边界：凭据只进SSH stdin/内存及bash `read -s`，mysql密码仅单命令环境，完成清shell密码变量；不进入argv、日志或报告。只有已确认shell prompt才发exit；异常时最多有界读取shell再退出，未知prompt绝不盲发exit。logout未确认、超时或断开只报告失败，不重试、不自动恢复。硬超时不能保证远端已退出，失败报告保留console_logged_out=false，需root独立处理。

## 数据校验与输出约定

成功报告顶层 `items` 是11个严格字段 `{idx,type,maxCnt,duration,duration_type}`；`monsters` 是4个严格字段 `{type,start_base_level,restrict_type,sp,sexratio,duration,duration_type}`。所有值只接受1–10位ASCII十进制数字字符串，不接受NULL、正负号、空白、尾缀、float/bool、指数、非ASCII数字。前导零保留于raw_decimal_rows，按十进制解析；u8/u16范围严格拒绝截断。宠物ID另受原2048表范围约束，最终两表ID集合必须精确、无重复。

SQL ORDER BY不作数字顺序依据：先解析/核范围/唯一性/完整集合，再本地按数字ID排序。`raw_decimal_rows`保留每个已接受单元格原文本，并按同一数字ID顺序归档。元数据则必须ordinal1..50/31和列名顺序完全对应，不以字典顺序替代。

`configuration_sha256`基于规范JSON `{items:[...],monsters:[...]}`；`configuration_derivation`是另有摘要的配置派生说明，不冒充下一纯模型的expected_manifest或整体profile验证：

- 12次正物品调用逐项保留5908/5909的重复次数。maxCnt=0时容量支持数量1；0<maxCnt<请求量时0；足够时请求量。汇总只称capacity_supported_totals，不称实际获赠；type60特殊合并、运行有效行及各次成功仍需观察。
- 8423/-999只记录完整空前态下预期仍0，不伪造扣除ACK或实际效果。
- 六宠调用资源208×3、341、327、278逐次保留。sp按0x02/04/08/10/20展开候选1..5，不随机选择、不赋候选业务名；零候选明确 `empty_sp_candidates` 失败，不恢复reset默认候选。
- 当前等级初始参数B与最大等级参数B+25（restrict_type bit0x10则B）只作加载/生成输入说明，不是随机区间、实际Refresh结果或完整67记录。B+25>65535明确 `level_parameter_overflow` 失败；即使restrict将覆盖，也保守停审，不截断/夹值。该保守工具边界不冒称原服务器拒绝。

全部成功采样和最终源指纹通过才发布配置；失败不保存部分schema/目标行/manifest/映像结论，也清理最终发布边界被deadline打断的部分字段。失败仅静态error、固定inspection_stage/console_failure_stage以及固定校验reason；不带原异常、原console或秘密。`loaded_configuration_verified`、`full_claim_verified`、`random_outcomes_verified`、`service_enabled` 始终false。

## 离线验证与待验范围

运行 `python3 -B -m unittest discover -s tests/unit -p test_starter_manifest_probe.py -v`：26 tests PASS。HTTP/offline、credentials和SSH/console全mock；adapter协议通过内存FakeSocket覆盖真实解析函数。覆盖固定读取顺序、每个offline/source gate、schema列序及非numeric DDL、逐字段格式/u8/u16/NULL、精确ID集合/重复、本地排序/原数据不变、容量分支和重复调用、sp零候选/候选集合、等级溢出、未知prompt不exit、失败后确认shell才退出、logout失败丢弃行、总字节上限/阶段超时、CLI门禁/摘要/新建输出限制、原异常脱敏及最终发布被超时打断后的字段清理。测试用数值全是合成数据，不是当前目标配置。

另运行 `--print-source-digest` 仅离线摘要模式；最终摘要在交付消息中给出（本文纳入自身摘要，避免自引用摘要）。未运行真实探针，不知当前DDL与15目标行，不宣称当前数据库支持全部请求或已经生成六宠。

root审查后可用以下命令形式，示例本任务不执行：

```sh
python3 -B tools/check_starter_manifest.py --print-source-digest
python3 -B tools/check_starter_manifest.py \
  --exclusive-root-lease --read-only --gateway-pid 42453 \
  --loaded-source-commit c4aaff5 --source-commit <冻结工具提交> \
  --source-digest <重新审核的源码摘要> \
  --setup-doc <既有安装文档绝对路径> --output var/t228-starter-manifest-01.json
```

CLI不允许省略opt-in、重复选项、混合digest模式、选项缩写或任意query。SQL与文件摘要只证明读到的配置，不证明运行内存/地图路由/Lua VM、真实奖励、随机属性、部分失败、存档耐久、传送或复活点顺序；这些仍由后续纯模型和root真实后置验收分别负责。
