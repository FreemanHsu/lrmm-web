# T596：任务1提交后选定存档检查

基线5e9d6b6。仅四个独占文件；root唯一实际操作权。此提交只实现离线工具和合成测试，未操作实服/SQL/API/Chrome/进程/凭据/registry/cache/config。T591实际三珠齐全仍任务1=1；未来提交报告/epoch/源提交均须root明确提供，不猜值。复用T558原Lua、T570/T572字段与查询、T590完整公共快照校验及已验单console。没有新增生产接口，没有改旧工具main或共享console。

## 输入与比较边界

真实报告必须passed（partial/failed拒绝）、actual_game_server=true、synthetic_events=false、root_action_required=false，ended_offline/normal_close_verified/source_hashes_stable/protected_assets_verified均true。唯一before_normal_close.state必须为完整当前online快照、固定slot2/name1707120702/type0、quests={'1':2}，公共资产完整且无未决操作；terminal正常offline、epoch与重试严格绑定。rootproof必须绑定report_sha256/terminal_sha256/source_commit，save_inspection_authorized、complete_final_public_snapshot_verified、no_unresolved_economic_result、quest1_completion_confirmed四true。root须先核真实42/A7/唯一提交收据与恢复状态，proof不替代原始证据。

live_source_commit绑定实际报告；source_commit绑定本工具当前完整HEAD与全import closure。所有输入原字节SHA、lease及最终门禁均复核。工具不重开游戏或重发提交。预检只读明确输入和源文件，不读凭据内容/registry，不联网/建输出。

T572历史证据SHA fb6aa1adb1a025948d2bc358011a476d2ae0dcb436cb87770b480da2c1d54fd3：state1/start1796684025/end0/count0、switch1000 count1/time0、7/8缺行。本次固定要求唯一task1/state2/end_count1/start保持历史值，end_time为实际非NULL、非零且晚于该start；7/8/1000各存在count1。switch success_time只保留实际整数或NULL，绝不猜新行时间0。EndQuest已有state1→2及首次count+1，原Lua只7/8各AddSwitchCount1，1000只领取时+1；这条AddSwitchCount路径不更新success_time。

结果明确historical_baseline_comparison，不称本次即时delta。新43不是旧提交ACK；五个独立SELECT不是双表原子保存、save barrier或崩溃耐久。只核任务1与开关7/8/1000，不读背包、宠、仓、其它任务。公共资产只是输入证据，不声称本轮SQL核过。

## root调用

集成后重新获取当前完整HEAD和digest（不能用子任务commit替代集成HEAD）：

```sh
python3 -B tools/check_quest_completion_save.py --print-source-digest
python3 -B tools/check_quest_completion_save.py \
  --source-commit "$T596_HEAD" --source-digest "$T596_DIGEST" \
  --live-source-commit "$T596_LIVE_HEAD" \
  --live-report "$T596_REPORT" --live-report-sha256 "$T596_REPORT_SHA" \
  --offline-state "$T596_OFFLINE" --offline-state-sha256 "$T596_OFFLINE_SHA" \
  --offline-epoch "$T596_OFFLINE_EPOCH" \
  --root-verification "$T596_PROOF" --root-verification-sha256 "$T596_PROOF_SHA" \
  --root-lease "$T596_LEASE" --root-lease-sha256 "$T596_LEASE_SHA" \
  --setup-doc "$T596_SETUP_DOC" --output var/t596-quest-save-01.json \
  --read-only --exclusive-root-lease --gateway-stopped --preflight-only
```

实际只将最后一项替换为--execute-fixed-queries。root先确认游戏/网关停止与独占、registry已正常ready到本次offline epoch；lease是root声明不是进程锁。lease必需owner=root/status=active/character=1707120702/slot=2/serial字符串7716523971272904706，source_commit/live_source_commit/offline_epoch/offline_retry，以及offline_state_sha256/live_report_sha256/root_verification_sha256均绑定本次输入；gateway_stopped=true、account_ref="configured test account (not emitted)"、purpose含T596、expected_end非空。

一新console、五SELECT、零重试。每条派发前持久保留计数并重验源/输入/registry；每帧完整数字/字面NULL校验后才继续。只有正常退出、全部完整帧及结束后的源/输入门禁通过才inspection_complete。失败/未知退出保留provisional与root_action_required，不能仅换输出路径自动重跑。输出只允许新建var/t596-*，无覆盖；源指纹包含实际Python导入闭包、本任务测试/文档与固定历史证据。

## 专项验证与整理

```sh
python3 -B -W error -m unittest discover -s tests/unit -p test_quest_completion_save.py -v
```

8项专项全部通过（0.459秒首次；最终修订复验见提交验收记录），无skip：合成成功及NULL/零时间分离，日志/计数/历史start拒绝，真实报告flags/未决拒绝，proof/lease/terminal绑定，每步失败停止派发与未知退出，最终源/首次输入漂移，固定SQL/schema/身份/数字帧/完整import closure，预检无凭据/registry/网络/输出。fixture只借T591公开状态形状合成task2与报告flags，明确不是实测提交；SQL/console全合成。

没有独有var产物。完成提交后停工待root验收；里程碑验收集成后核完整补丁等价、归档必要实际证据再清理树和临时分支。保留主集成分支/main及活跃未验成果，不外推、不重写历史。

## 完整固定SQL（按派发顺序）

```sql
SELECT id_idx,hero_order,CAST(serial AS CHAR),COALESCE(BINARY name=BINARY '1707120702',0) FROM gamedata.u_hero WHERE serial=7716523971272904706 AND BINARY name=BINARY '1707120702' LIMIT 2;

SELECT CASE WHEN BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME='id_idx' THEN 101 WHEN BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME='hero_order' THEN 102 WHEN BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME='quest_index' THEN 103 WHEN BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME='quest_state' THEN 104 WHEN BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME='start_time' THEN 105 WHEN BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME='end_time' THEN 106 WHEN BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME='end_count' THEN 107 WHEN BINARY TABLE_NAME='u_hero_quest' AND BINARY COLUMN_NAME='id_idx' THEN 201 WHEN BINARY TABLE_NAME='u_hero_quest' AND BINARY COLUMN_NAME='hero_order' THEN 202 WHEN BINARY TABLE_NAME='u_hero_quest' AND BINARY COLUMN_NAME='switch_number' THEN 203 WHEN BINARY TABLE_NAME='u_hero_quest' AND BINARY COLUMN_NAME='success_count' THEN 204 WHEN BINARY TABLE_NAME='u_hero_quest' AND BINARY COLUMN_NAME='success_time' THEN 205 END,ORDINAL_POSITION,CASE DATA_TYPE WHEN 'tinyint' THEN 1 WHEN 'smallint' THEN 2 WHEN 'mediumint' THEN 3 WHEN 'int' THEN 4 WHEN 'bigint' THEN 5 WHEN 'datetime' THEN 6 WHEN 'timestamp' THEN 7 ELSE 0 END,(COLUMN_TYPE LIKE '%unsigned%'),(IS_NULLABLE='YES') FROM information_schema.COLUMNS WHERE (BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME IN ('id_idx','hero_order','quest_index','quest_state','start_time','end_time','end_count')) OR (BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='u_hero_quest' AND BINARY COLUMN_NAME IN ('id_idx','hero_order','switch_number','success_count','success_time')) LIMIT 13;

SELECT quest_index,quest_state,UNIX_TIMESTAMP(start_time),UNIX_TIMESTAMP(end_time),end_count FROM gamedata.u_QuestLog WHERE id_idx=(SELECT id_idx FROM gamedata.u_hero WHERE serial=7716523971272904706 AND BINARY name=BINARY '1707120702' AND hero_order=2 LIMIT 2) AND hero_order=2 AND quest_index=1 LIMIT 2;

SELECT switch_number,success_count,UNIX_TIMESTAMP(success_time) FROM gamedata.u_hero_quest WHERE id_idx=(SELECT id_idx FROM gamedata.u_hero WHERE serial=7716523971272904706 AND BINARY name=BINARY '1707120702' AND hero_order=2 LIMIT 2) AND hero_order=2 AND switch_number IN (7,8,1000) ORDER BY switch_number LIMIT 4;

SELECT id_idx,hero_order,CAST(serial AS CHAR),COALESCE(BINARY name=BINARY '1707120702',0) FROM gamedata.u_hero WHERE serial=7716523971272904706 AND BINARY name=BINARY '1707120702' LIMIT 2;
```

## root实际选定SQL验收
集成c43b7dd，实际游戏来源0b31d26/T592，offline195。actual01一次console/5固定SELECT正常退出、零重试/写入；root核32源Git字节、查询SHA、完整12schema字段与数字帧及前后同身份[1,2,7716523971272904706,1]。日志[1,2,1796684025,1796690807,1]：任务2状态值指任务1已完成，并非quest2；隐藏7/8/1000各count1/time0。记录evidence/t596-quest-save-01.json与t596-root-verification.json。历史T572为对照，不称即时前后delta/双表原子保存/崩溃耐久；本轮无背包宠物SQL。8专项root0.667s通过，未重复全默认。lease已释放、网关仍停、角色offline195。里程碑清理见t592-t596-worktree-cleanup.json；原7258af与c43b7dd完整binary patch相等，clean/无独有var/ignored，完整bundle已核后清树/分支/附件。
