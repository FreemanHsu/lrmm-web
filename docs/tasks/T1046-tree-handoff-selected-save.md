# T1046 · 神树交接前后固定所选存档观察

基线 `727d0a41`，独立树 `codex/t1046-handoff-selected-save`。仅本任务四文件；root唯一实服/凭据/SQL/进程操作者。子任务没有网络、HTTP、SSH、SQL、凭据、registry或实际preflight访问，没有改主库、共享缓存、网关或服务。本文是待root审查的适配合同，不是实服证据。

## 固定范围与复用

五条固定SELECT按顺序：identity_before（owner1/slot2/name1707120702/type0/serial7716523971272904706）、现有quest_schema、公开task1/2日志、隐藏switch9/10/61/1001、identity_after。身份两次查询实际返回核同，不使用历史身份值代替查询。没有bag、宠物、仓库、经验、其它角色或写SQL；schema沿T572/T610已审12列metadata，没有新增探查。

T610 `inspect_save`、`verify_source_commit` 原code object以FunctionType绑定本模块globals；只替换固定plan/model和本次read_inputs，不修改T610/T626 globals。REMOTE沿同一runner，以本任务五条plan及原strict字面NULL帧构建。每条SELECT派发前重核已提交源码、各输入SHA、fresh lease和原registry；先落报告再发CONTINUE。每条有派发/接受帧两次握手，五SELECT不是十条SQL。全部完整帧、最终身份、正常console退出及最后复核后才inspection_complete。unknown exit保持provisional/root_action_required，零重试，不能换输出文件自动再执行。

原gateway_stopped门完整保留：root须在其自有网关空闲、正常关闭且fresh独占证明后执行；之后是否启动由root管理。本工具不检查PID或停止任何进程，lease/停机字段是root声明而非进程锁。`inspect_save(result,args,sources,expected,checkpoint)`供root复用时也必须先完成与main相同参数、源码/输入、fresh停机独占及新输出检查，先落盘running报告并使用原total_deadline；直接函数调用不是绕过这些前件的许可。建议仅用CLI。

## 观察语义

before只观察有效当前存档，不要求10缺行/0，也不强制9/61/1001满足原Lua分支；数据库值不是VM当前状态。公开task1/2均state2只是本批范围门。日志实际start/end/end_count保留，不套用T626旧时间；NULL与0不同，允许schema可空字段为NULL。隐藏行缺失为present=false/count=null/time=null，与已存0行、已存NULL行分别表示。

after必须重新做全部五条查询，并读取SHA绑定的真实before原报告，重放其完整帧、schema、身份和比较投影。后像绑定唯一实际handoff的六字段body、原始公共receipt、原A7及根审的执行/时间来源。复用TreeHandoffIntent重建原reply_observed/unexpected_reply收据；原A7缺失仅可为unconfirmed/observed=null，不造成功证据。恢复后的prior_session不能冒充原收据。缺失、矛盾或未绑定材料拒绝after输入；未知但合法结果仍可观察，不能补发A6找成功。

输出所选日志/隐藏字段逐字段差异；10的缺行→1、0→1、已有值+1和65535→0分别保留。`switch10_expected_if_single_addw`、`switch10_single_addw_compatible`、`switch10_modular_delta`仅是这两份数据库观察与16位运算的相容性；NULL count无可算增量，缺行不伪装数值0。成功收据不参与制造SQL值。即使相容且独占时间已根审，也不证明SQL前像等于VM前态、脚本写函数返回true（Lua未检查bool）、无延后旧写或本次写是唯一因果来源。时间字段不当作交接时间；原addw不更新已有time，数据库UNIX_TIMESTAMP还受其日期语义影响。

`database_before_image_available`只表明有两份已绑定数据库观察；`immediate_before_state_available=false`防止误称VM即时前像。hidden_delta_verified/hidden_write_verified/persistence_verified始终false；hidden_count=null。正常UI隐藏三字段仍null/false/false；本工具不修改UI/日志。独立SELECT无事务原子性、保存屏障、崩溃耐久或完整资产保存结论。公开43不是旧ACK。

## root输入字段

所有JSON路径通过旧strict JSON/no-symlink/大小/SHA读取；serial为字符串，布尔与整数严格区分。以下是字段合同，不是可执行成功fixture。root先从本次原证据生成有来源的投影及proof；不得把本文或单测当实际输入。

`--live-report`指root本次窄投影JSON（允许携带其它本次原证据字段）：

- 共用：`tool="T1046-root-input"`，`mode="before"|"after"`，`actual_game_server=true`，`synthetic_events=false`，`source_commit`为实际游戏源码40位SHA；`character={owner:1,slot:2,type:0,name:"1707120702",serial:"7716523971272904706"}`；`terminal_state`与独立offline JSON精确相同，包括bridge_ms。
- before：handoff和before_report_sha256缺席或null，不伪造未来动作。
- after：`before_report_sha256`，`execution_report_sha256`（原实际执行报告字节），`time_source_sha256`（root实际UTC/原事件时钟映射证据字节）；原报告和时间来源必须保留，由root核原始内容，本工具仅核其SHA与proof一致。`handoff`如下。
- `handoff.character`为上述完整固定身份，`map="017"`，`http_attempts=1`，`a6_send_count_delta=1`；`body`恰为真实六字段epoch/request_id/npc_key/expected_resource/revision/baseline_digest，UUID规范，resource251、当前5:0..63。
- `handoff.receipt`为原实际公共operation，含TreeHandoffIntent全部public字段（可带宿主扩展字段），不得prior_session=true。`raw_a7_hex`为本次原解密A7小写hex，最多1000B；无原A7只可null及unconfirmed。不得用T1035合成向量或模板补包。
- `handoff.write_observed_utc`和`result_observed_utc`为根审时间来源中的实际UTC时点；不是按旧bridge_ms猜出的墙钟。必须before报告结束UTC < write ≤ result ≤本次offline_checked_utc；before.offline_epoch < body.epoch < after.offline_epoch。root负责所映射包水位、连接、时间来源及全区间独占。

`--offline-state`必须原validate_offline通过：standalone/offline/ready=false/connected=false，world/pending/character_selection=null，严格epoch/retry，transport含完整前一epoch login/manager/zone close、zone_connections0、handoffs[]；bridge_ms有限非负。不能拿历史CURRENT中的离线编号当fresh输入。

`--root-verification`：

- 共用`report_sha256`、`terminal_sha256`、`source_commit`、`mode`、`offline_checked_utc`精确绑定投影/独立offline/实际源码/模式/lease检查时刻。
- `save_inspection_authorized`、`fresh_offline_verified`、`exclusive_owner_verified`、`gateway_stopped_verified`、`actual_inputs_verified`均true。
- before额外`handoff_not_yet_attempted=true`。
- after额外`before_report_sha256`、`execution_report_sha256`、`time_source_sha256`、`handoff_request_id`精确匹配；`before_report_actual_verified`、`unique_handoff_verified`、`original_result_verified`、`interval_exclusive_verified`、`time_mapping_verified`均true。只填旗标不能替代root对原证据的实际核验。

`--root-lease`共用字段：owner=root/status=active/character=1707120702/slot=2/serial字符串；source_commit=本工具冻结HEAD、live_source_commit=实际游戏源码；offline_epoch、offline_retry、mode；offline_state_sha256/live_report_sha256/root_verification_sha256；gateway_stopped=true；account_ref="configured test account (not emitted)"；purpose含T1046；expected_end非空。after另有before_report_sha256。新增issued_utc/offline_checked_utc/expires_utc均显式UTC，issued ≤ checked ≤当前时刻 < expires，issued→expires最多900秒。proof检查时刻相同；每条派发与最终复核再次验证，过期立即停，不自动续租。

## root命令

root完成集成审查、冻结HEAD/实际输入后，可先离线运行：

```sh
python3 -B tools/check_tree_handoff_save.py --help
python3 -B tools/check_tree_handoff_save.py --print-source-digest
python3 -B tools/check_tree_handoff_save.py \
  --mode before --source-commit "$T1046_HEAD" --source-digest "$T1046_DIGEST" \
  --live-source-commit "$T1046_LIVE_HEAD" \
  --live-report "$T1046_INPUT" --live-report-sha256 "$T1046_INPUT_SHA" \
  --offline-state "$T1046_OFFLINE" --offline-state-sha256 "$T1046_OFFLINE_SHA" \
  --offline-epoch "$T1046_OFFLINE_EPOCH" \
  --root-verification "$T1046_PROOF" --root-verification-sha256 "$T1046_PROOF_SHA" \
  --root-lease "$T1046_LEASE" --root-lease-sha256 "$T1046_LEASE_SHA" \
  --setup-doc "$T1046_SETUP" --output var/t1046/before-01.json \
  --read-only --exclusive-root-lease --gateway-stopped --preflight-only
```

help/digest/preflight不读凭据内容、不联网、不访问registry、不建输出。实际仅root显式把preflight-only换为execute-fixed-queries。after替换所有本次输入、offline epoch及lease，`--mode after`、新输出`var/t1046/after-01.json`，并加`--before-report var/t1046/before-01.json --before-report-sha256 "$T1046_BEFORE_SHA"`。输出必须全新var/t1046/*.json；实际失败原件保留，未知不得自动重试。

## 有限验证与交付

专项11项synthetic检查通过：五条顺序与派发前checkpoint、缺行/0/已有值/65535 wrap/NULL、strict身份/schema/重复/行数、每步失败停止、unknown exit/末尾输入及源码漂移、root/source/SHA/lease/时间绑定、原A7/收据/唯一请求、旧T610/T626 module globals隔离、导入源码inventory、help/digest/合成preflight零敏感副作用。合成fixture仅存在单测内，不是实际preflight或实服证据。同进程再运行T1046/T610/T626共36项，2.427秒全部通过，无skip；不重复默认全套回归。

```sh
python3 -B -W error -m unittest discover -s tests/unit -p test_tree_handoff_save.py -v
```

仅提交四文件，待root审查；不集成、不清理、不停止进程、不派子agent。没有实服结果、SQL保存结论或对原持续目标完成的声称。
