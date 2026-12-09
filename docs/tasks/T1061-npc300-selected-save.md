# T1061 · NPC300任务165/167所选存档观察（待root验收）

基线554cc102。固定四SELECT：完整owner1/slot2/type0/name1707120702/serial7716523971272904706身份前核、仅u_QuestLog七列metadata、165/167五字段、同身份后核。实际列名quest_index/quest_state/start_time/end_time/end_count；时间沿T610已审UNIX_TIMESTAMP，保留NULL/0/原数值，不预测时间或end_count。缺行独立present=false；任何schema合法u8状态可观察。网页ask >=200限制仅来自既有纯模型，绝非数据库或原生规则。

复用T610 inspect_save与verify_source_commit原code object，在本模块globals绑定，未改原模块；T1046短时lease与输入门保留。一个受控console、四SELECT、每条前及最终源/SHA/lease/registry复核、派发前先落报告、原严格NULL帧、正常退出、零重试。未知退出保持provisional。实际运行只属于root；调用inspect_save也必须先完成CLI同等前件。离线help/digest/preflight不读凭据内容、不访问registry、不联网、不建报告。

## root精确输入

沿T1046顶层JSON字段，tool改为T1061-root-input；mode=before/after，actual_game_server=true，synthetic_events=false，character精确完整固定五字段，source_commit为实际源码，terminal_state与独立offline文件（含bridge_ms）核同。before不带guidance_actions或before_report_sha256；proof.guidance_not_yet_attempted=true。

after含before_report_sha256/execution_report_sha256/time_source_sha256及guidance_actions有序数组（1..2项）。原流程报告和时间映射原件由root保留及核验，工具核SHA与proof；这些SHA不能替代root核原包来源、完整流与独占区间。

每项精确业务内容：

- body是原HTTP七字段epoch/request_id/npc_key/expected_resource/revision/action/expected；resource300，action为check_passage或ask_guidance，expected完整quests/gold/inventory。npc_key为本次5:0..63，不能填300。
- receipt必须严格等于完整GuidanceIntent.public()加宿主epoch/npc_key/revision/write_started:true，分别绑定body；只额外允许可选prior_session:false，缺字段、额外字段或不同值都拒绝。body.revision必须1..2^53-1。
- packets是有序数组，每项恰为{original_index,received_ms,replay_sequence,body_hex}；原解密42或A7小写hex，单包最多1000B、共最多16包、original_index为原capture行索引且严格递增，received_ms为原采集值且非递减；replay_sequence恰为receipt.write_sequence+1..N，只供纯模型归一化重放，不冒充原采集不存在的真实RX序号。root须按完整原流/请求窗口证明原包归属。要求一个本NPC原A7及每个所需任务各一条42；重复包超出本次有限输入范围，不当原协议禁止。不能从正文或模板重造包。
- epoch与body/receipt一致；character完整固定身份，map="113"，http_attempts=1，a6_send_count_delta=1。
- write_observed_utc/result_observed_utc为根审映射的显式UTC，before观察结束 < write ≤ result ≤ fresh offline检查；before.offline_epoch < epoch < after.offline_epoch。时间不是服务器保存ACK。

第一项必为check_passage，pass合法止步；no_pass可只有一项，或接唯一ask_guidance。两项需同epoch/NPC、不同ID、原包水位与UTC有序、前后完整quests连续及gold/inventory核同。完整42/A7由现GuidanceIntent重放，既有165=1咨询和零目标pass均合法。原失败/未完整收据仍须保留；after此有限输入门拒绝不完整业务结果，不重试业务或SQL。

proof沿T1046共用report_sha256/terminal_sha256/source_commit/mode/offline_checked_utc和五true旗标。after再绑定三个上述SHA、guidance_request_ids有序数组，并要求before_report_actual_verified/unique_guidance_actions_verified/original_result_verified/interval_exclusive_verified/time_mapping_verified均true。

lease沿T1046，purpose含T1061，source_commit冻结工具HEAD、live_source_commit实际源码，全部输入SHA/epoch/retry/mode/固定身份、gateway_stopped=true、account_ref="configured test account (not emitted)"、expected_end非空；issued≤checked≤now<expires，窗口≤900秒，proof检查UTC精确匹配。after另绑before_report_sha256。仅root在fresh离线、无连接且自有网关正常停止后制作这些声明。

## 使用与边界

沿check_tree_handoff_save CLI参数，将工具换为tools/check_npc300_guidance_save.py，--mode before/after，输出只能全新var/t1061/*.json。after加--before-report及SHA。先运行--help、--print-source-digest、带全部冻结输入的--preflight-only；实际仅root明确使用--execute-fixed-queries。不能更换输出名自动重试；失败保留原件。

后像输出逐字段差异及数据库前/后与原公共任务前/后表的相容性，false相容性也保留观察。selected_observation_valid表示所选四帧有效；public_tasks_match在before为null，在after严格等于database_after_matches_visible_result。旧runner尾部的true完成标记仅放在adapter私有副本，所有checkpoint落盘及最终结果均投影真实匹配结果，包括失败路径，不改旧runner。独立SELECT不证明VM即时前态、原函数返回、保存屏障、原子存档、崩溃耐久或完整角色保存；persistence_verified等始终false。没有推测end_count增量或时间更新规则。

仅新增合同四文件与独占var。未运行实际console、SQL、HTTP、SSH、凭据读取或进程操作；不改游戏、数据库或公共记录。

## 来源与离线验证

T817三件归档现场SHA分别7fed2cb0489a892a40750abb753dbc08caec9cab853f7c8520cb470b70bb5da7、2942bb9234057eccf872e1747030b6981f471451b9e6be955df2a6955257c679、2475b820a7239d4673ee4caaa6491f4e9477486caf78b7982f65cc282b53f11a，核同T1053。原身份/schema另对照docs/evidence/t610-quest2-save-01.json已脱敏完整帧；专项主要合成fixture使用其原七列schema，另单独测试nullable变体。未把历史SQL身份替代实际前后查询。

专项10项覆盖所有u8边界、缺行/NULL/0、原两分支与进行中/重启、网页200限制、完整42/A7次序/原包与派生序号区别、身份/schema/旧报告/短lease、逐帧停止与未知退出/零重试/秘密过滤、source闭包、help/digest/合成preflight零敏感访问。初轮unit-01的fixture背包误用数组及缺gameplay等源码闭包失败已保留；修后unit-02通过，不将原失败称通过。后续原schemafixture调整与复用runner同进程回归见独占var/t1061-checks最终日志。

最终同进程回归T1061/T1046/T610/T626共46项，2.592秒全部通过、无skip，见var/t1061-checks/combined-03.log。独立help/digest退出0；两模式合成preflight由专项阻断凭据/registry/console/writer后验证通过，未运行实际preflight。最终Git源码冻结核对和SHA清单在同目录，交付仅待root验收。

复现有限同进程回归：主库.venv/bin/python -B -W error，以unittest加载test_npc300_guidance_save、test_tree_handoff_save、test_quest2_acceptance_save、test_quest2_completion_save；tests/unit需在sys.path。没有为新树缺私有配置或缓存创建替代物，也不将缺失当产品回归。

## 根验后追加修复

原662449ef保留。根验/private/tmp/t1061-review/probe-01.json证实旧after接受缺宿主字段、write_started=false、错npc_key/revision、额外save_verified及body revision0；这些确为门禁缺口，补严格完整宿主收据等值和revision下界。另修公共public_tasks_match恒true误导：模型给真实after匹配，before为null，selected_observation_valid独立表示观察有效；适配器私有副本只为旧runner尾门保留true，每次落盘与返回都恢复真实语义。不改任何共用执行器或u8界限。新增定向单测覆盖全部拒绝例、revision正边界、可选prior_session:false、after不相容的每次checkpoint和unknown-exit结果。原失败probe与先前日志均保留。

追加修复定向12项通过，受影响T1061/T1046/T610/T626同进程48项、2.599秒全部通过、无skip（var/t1061-checks/unit-04.log、combined-05.log）。before全部checkpoint的null语义及after不相容/unknown-exit的false语义均已覆盖。root-probe-01.json保留原接受错误案例；旧日志及旧SHA清单不覆盖，新冻结源码与产物清单另编号。

## 正常停机额外一次logout的显式证明

root实际before-01在首个本地sample失败，console_started=0、SELECT=0，原报告保留。原API734完整close733；root正常SIGINT后main.finally再次await bridge.logout()，沿原实现合法advance_owned_epoch到735。不能伪造API735、回写registry或去掉守卫。该事实由root原停机记录核验；本子任务未运行实服或读取原journal正文。

可选proof.gateway_shutdown必须恰有以下字段（缺席继续旧严格equal路径，显式null不接受）：

- kind="normal_offline_logout_plus_one"；normal_shutdown_verified=true，由root核原正常停机、没有新增游戏连接及独占。
- api_offline_epoch/api_offline_retry/api_offline_sha256分别严格匹配原API epoch/retry和独立offline文件SHA。原terminal_state及lease.offline_epoch均保持原API值，绝不把journal末phase冒充完整新API快照。
- journal_path="var/standalone-events.ndjson"，journal_sha256为完整原文件SHA，journal_bytes为完整原字节数1..1GiB。
- last_event恰为原末行六字段{id,type,bridge_ms,epoch,phase,retry}：type=phase，phase=offline，id正安全整数；epoch=原API+1，retry相同，bridge_ms有限且不早于原API.bridge_ms。
- registry_path="var/starter-reward-characters/registry.json"，registry_sha256为完整原registry SHA，registry_epoch=原API+1且小于2^53。

read_inputs/preflight只做精确结构绑定，仍不读registry或journal。实际sample才流式读取固定日志，每块1MiB、整件最多1GiB，完整SHA/字节数及读取前后文件身份/修改时间一致；仅留最多1MiB末行，末行必须完整换行、严格JSON且精确等于last_event，不解析或输出历史正文。registry沿旧_validate_registry、大小/非符号链接/完整SHA规则且必须ready和精确+1。所有首次、每条派发前及最终sample均重核，不复用缓存；任何日志或registry漂移立即停止，仍零重试。

工具为本次executor构造独立globals字典与ShutdownSafe代理，只覆盖persistent_epoch，其余调用透传原safe；不修改共享safe或任何旧工具globals。没有证明时使用原executor绑定及严格equal。source inventory加原gateway/standalone.py、gateway/bridge.py冻结本地正常logout/phase日志的依据。epoch+2、错retry/phase、错误末行、缺证明、日志/registry漂移、符号链接和无完整换行均拒绝；不能推广为接受任意代次差值。

本次新增停机证明定向15项通过（unit-06.log）；加入多块流式读取/禁止Path.read_bytes整件读取检查后，T1061/T1046/T610/T626同进程51项、2.640秒全部通过，无skip（combined-07.log）。原实际before-01仍由root保留，未改写/重跑；本子任务仅合成文件与假console fixture检查。第三提交后的源码与SHA清单另以03编号，不覆盖前两次记录。
