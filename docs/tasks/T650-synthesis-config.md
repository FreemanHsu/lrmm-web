# T650：有限合成配置只读 SQL 驱动

基线55c0646，分支codex/t650-synthesis-config。只新增本工具、专项unit与本文；不改共享模块或CURRENT。root独占实服/API/SQL/Chrome/进程/配置/凭据/缓存。本任务只离线实现，未读取凭据或运行SQL；unit的metadata、offline和console均为明确合成夹具。

## 最小范围与两步执行

`tools/check_synthesis_configuration.py`复用T610数字/NULL帧、单console、逐条主机许可、正常退出和未知退出保守机制。不改通用框架、不接受自由SQL、资源或角色参数。每个模式单次console、零重试。

1. `--mode schema-only`：三条SELECT，精确定位information_schema内名为s_mix/s_monster的两个BASE TABLE；必须各唯一且同一schema。随后仅读s_mix ordinal1..6、s_monster ordinal1/3/4/29的名称/类型/unsigned/nullable；最后重复表身份。默认不假定S_Data；多个schema有同名表、view、未知类型、缺失/重复/越界ordinal均fail closed。明确区分整数与char/varchar/tinytext/text/mediumtext/longtext；metadata允许nullable0/1并完整保留。
2. root审查成功报告后，显式`--mode candidates --schema-report <报告> --schema-report-sha256 <SHA>`。报告必须同一完整source commit/源码digest、同一offline270文件、actual_sql=true/synthetic_events=false、正常退出且非provisional。重新从原metadata数字行构建profile，不信任报告内任意SQL或预计算profile。五条SELECT：先重验tables/columns与profile精确相等，再七资源数字列、相关配方，最后重复tables。元数据失败不派发数据查询。

schema/column名称通过16个四字节ASCII数字块输出（均不超过u32），仅接纳64字节内安全标识符；拒绝符号/注入和不完整编码。选择列由原加载器已证ordinal解释：s_mix为type/main/main_mixnum/sub/sub_mixnum/result；s_monster为resource/race/baselevel/forbid。不输出物种名称、全行、账号、用户角色SQL或秘密。

七候选固定197/208/247/256/278/327/341，必须恰好七行且唯一，LIMIT8探测重复/溢出。相关s_mix只查这些候选的有向type2资源→资源、type1主race→副资源、type0主race→副race，包含反向时原样分别保留。结果六字段、ORDER BY全部六列、LIMIT1001；1001行拒绝整个候选结果，不截成1000条成功，空结果如实保留。重复配方保留，不推断同类型内加载优先级。所有选定数值先作严格十进制投影：原列（整数先转CHAR）必须长度1..10、无ASCII数字外字符且不超过4294967295，再CAST UNSIGNED，否则输出NULL；不trim、不接受符号/空格/小数/指数/数字后缀，允许10字节内前导零。使用固定别名派生表，所有资源/race/type谓词只比较已规范化数字；坏标识字段不因隐式转换混入，相关行其余字段NULL会导致整步拒绝，保留原NULL数字帧。整数仍额外核实测位宽和符号范围；门槛是mixnum，不改称level。forbid原值保留，不替代服务端C1裁决。既有console帧字节上限不放宽，过大响应可能早于1000行安全拒绝。

该查询用于选择后续真实可操作组合，不能证明异性核心掉落、配方可自然获得、运行时加载、成功率或合成成功。当前六宠全sex0不会因配置查询改变。无随机操作、金币/宠物修改或保存声明；未查结果宠物基础级别，若具体结果成为执行阻碍再限量补查。各SELECT不是原子快照，表末次身份核对也不代表全配置并发锁。

## root输入与调用

固定offline270/retry1、last_close269三角色complete、readyfalse/connectedfalse且world/pending/character_selection空；完整离线文件SHA绑定，执行前/每次派发前/最后均重读输入、源码和ready registry270。lease须owner=root/status=active/character1707120702/slot2/serial字符串7716523971272904706/source_commit/offline_epoch270/offline_retry1/offline_state_sha256/gateway_stoppedtrue、mode与schema_report_sha256（schema模式为null）、account_ref=`configured test account (not emitted)`，purpose含T650、非空expected_end。lease与gateway_stopped是声明，root另核无活跃网关和独占，工具不自行检查或操作进程。

先集成并冻结完整HEAD和源码digest；两个模式均需显式：

```text
python3 -B tools/check_synthesis_configuration.py --print-source-digest
python3 -B tools/check_synthesis_configuration.py
  --mode schema-only
  --preflight-only --read-only --exclusive-root-lease --gateway-stopped
  --source-commit <完整当前HEAD> --source-digest <本工具digest>
  --offline-state <正常offline270> --offline-state-sha256 <sha> --offline-epoch 270
  --root-lease <本模式独占lease> --root-lease-sha256 <sha>
  --setup-doc <root指定路径> --output <新var/t650-*/report.json>
```

root确认后仅将`--preflight-only`替换为`--execute-fixed-queries`。候选模式另带metadata报告及SHA，lease也绑定该报告SHA；两个模式需新输出，不覆盖失败记录。元数据到候选不自动重开console；失败不自动换路径重跑。help/digest/preflight无网络、无registry读取、无凭据内容读取、不创建输出。

每条SQL、SHA、派发计数与有限原数字行写入报告；dispatch先持久记录再放行。actual_sql表示真实执行模式，是否实际派发须结合queries_dispatched/status；失败报告保持provisional。全部完整帧、正常logout、最终源码/输入/registry不变才configuration_observed。unknown exit、源码漂移和不完整帧都要求root处理，原失败证据不改判。

## 离线验证与清理

执行专项命令：`python3 -B -W error -m unittest discover -s tests/unit -p test_synthesis_configuration.py -v`。覆盖两模式单console/精确派发、schema身份/ordinal/标识符/NULL类型、候选基数/范围、三个有向配方类型、阈值语义与重复/空结果、1000/1001哨兵、metadata失配禁止数据、未知退出、最终漂移、offline/lease/metadata报告绑定、preflight无凭据/registry/网络/输出及导入源码闭包。首轮12项0.045秒全部通过；最终复审将导入闭包检查放入独立离线解释器，避免整套测试已载入无关模块时误报。最终12项0.178秒全部通过，无skip；help/digest与diff空白检查通过。未运行任何真实preflight/SQL。

交付后停止；root在里程碑验收集成后核完整补丁等价或实际集成记录、无活跃使用/未保存成果，归档必要证据和bundle后清理任务worktree与临时分支。本任务无独有var产物；保留活跃/待验任务、main和主集成分支，不改历史或推送。


## metadata01后的有限修订

root反馈真实metadata01在第二SELECT后正常退出、原报告failed且保留：S_Data两表唯一，十列旧dtype0/unsigned0/nullable1；s_mix列名mode/mainnum/maingrade/subnum/subgrade/result，s_monster列名type/race/start_base_level/mix_restrict。旧整数且非NULL的schema假设不适用。本增量只扩明确文本类型标签和严格数字投影；dtype0仍未知并拒绝，不把旧观察擅自改成varchar。新冻结源码必须重新metadata→候选，原failed报告不能作为成功profile。unit加入上述实际列名/ordinal/nullable形状（精确文本类型仍为合成假设）、NULL数据拒绝、严格数字语义及坏字符串不能通过谓词。SQLite纯内存适配器只验证生成SELECT的数值语义，不冒称MySQL实测；子agent没有新增SQL/实服操作。

本次增量14项专项0.186秒全部通过，无skip；生成候选配方SQL4952字节，沿原分片命令与时限，不放宽transport限制；diff空白检查通过。
