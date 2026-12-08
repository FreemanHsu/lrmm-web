# T610：任务2领取后的选定只读存档核对

基线0ac921d，独立codex/t610-quest2-save。仅新增两个工具、本专项测试与本文；root独占实服、API、SQL、Chrome、进程、凭据和共享缓存。交付时T609真实成功报告尚不存在；此任务只离线实现，不能宣称任务2已领取或存档已验。T605为failed且零任务经济操作，绝不复用为成功证据。

按完整可玩功能推进：复用已验原脚本、T590资产查询和T596单console门禁，本任务只补领取/拒绝/恢复后必要日志与资产核对。不重启任务1旧验证，不扩区域研究、宠物SQL或泛化框架。原规则和资产保护不降低。

## 固定范围和证据门禁

一新console、八固定SELECT、零SQL写和零重试。角色固定owner1/slot2/name1707120702/type0/serial字符串7716523971272904706，身份前后均核；查询仅必要schema、任务1/2日志、switch8/9/10/1001、该角色完整u_item和u_hero.gold。无任意账号或SQL接口，不查宠、仓、经验或其它成长。

输入须为真实T609 `tool=T609/status=passed/actual_game_server=true/synthetic_events=false/root_action_required=false/errors=[]`；ended_offline、normal_close_verified、source_hashes_stable、protected_assets_verified、quest2_accepted、missing_leaf_rejected、post_accept_reentry_verified、cancel_zero_POST、same_session_refresh_zero_POST全部true。唯一before_normal_close是当前017 online/ready、单zone、固定角色且无未决操作；epoch为终态前一代、retry与终态相同。完整68及43为任务1=2、任务2=1，GP282476、13槽0..12、无装备和354/355/356/357。accept_receipt与accept.receipt及request_id一致；消费前完整16槽中13=356、14=354、15=355各1普通珠，消费后三槽消失，其他13槽全部字段与恢复后的最终像精确相同；consumed三记录任意到达顺序但不得重复或缺失。

root verification以report_sha256/terminal_sha256/source_commit绑定本次实际原字节，且save_inspection_authorized、complete_final_public_snapshot_verified、no_unresolved_economic_result、quest2_acceptance_confirmed四项true。root先核真实42/A7/三个85、缺叶拒绝、refresh/reentry及原输出；该证明不是新ACK。公开final与报告terminal另以SHA绑定，terminal仅bridge_ms允许不同的采样时刻，必须有限值；其它所有终态字段逐项相同。tool source_commit与live_source_commit分开，前者须当前完整HEAD且逐文件与Git字节相同。

任务1日志保留已知state2/count1/start1796684025与T596已验end1796690807；任务2要求state1/end_count0、实际非NULL正start_time。未完成end_time只允许原始NULL或0，并分别保存，不将NULL变成0或成功时间。switch8沿已验任务1要求count1；原任务2领取1001要求存在count1。switch9/10无即时前SQL，只保留存在/缺行、实际count和time；不会推断delta，也不以所有隐藏值都为1来猜通过。所有时间经原SQL UNIX_TIMESTAMP读取；literal NULL和零可区分，schema未知类型、异常值及不完整帧拒绝继续。

资产查询/校验复用T590已审核public.schema/validate_step：全部13槽item/count/option/option_level/duration/synergy/synergy_level和空装备逐项相同，u_hero身份与GP282476一致。SQL serial原样输出字符串，未推定公共物品永久编号；不查宠物永久编号。每条派发前核源码、参数输入、lease和registry，先记录dispatch计数；失败不自动发下一条或重开console。必须全部8帧完整、身份一致、正常logout及最终门禁通过才inspection_complete；未知退出/失败仍provisional并要求root处理。

八个独立SELECT不证明多表原子保存、事务快照、保存队列屏障或崩溃耐久。root lease和gateway_stopped是声明，不是进程锁。所选日志/背包/金币通过也不等于全部任务链或完整1707通过。

## root调用

集成后冻结工具当前完整HEAD并重算digest；真实T609成功报告、proof、正常terminal全部由root新鲜提供，不沿用T605或合成fixture。下列变量均由root从实际文件计算，不能猜epoch或hash。

```sh
python3 -B -W error -m unittest discover -s tests/unit -p test_quest2_acceptance_save.py -v
python3 -B tools/check_quest2_acceptance_save.py --help
python3 -B tools/check_quest2_acceptance_save.py --print-source-digest
python3 -B tools/check_quest2_acceptance_save.py \
  --source-commit "$T610_HEAD" --source-digest "$T610_DIGEST" \
  --live-source-commit "$T609_HEAD" \
  --live-report "$T609_REPORT" --live-report-sha256 "$T609_REPORT_SHA" \
  --offline-state "$T609_OFFLINE" --offline-state-sha256 "$T609_OFFLINE_SHA" \
  --offline-epoch "$T609_OFFLINE_EPOCH" \
  --root-verification "$T609_PROOF" --root-verification-sha256 "$T609_PROOF_SHA" \
  --root-lease "$T610_LEASE" --root-lease-sha256 "$T610_LEASE_SHA" \
  --setup-doc "$T610_SETUP_DOC" --output var/t610-quest2-save-01.json \
  --read-only --exclusive-root-lease --gateway-stopped --preflight-only
```

root确认游戏及网关停止、角色正常offline与registry ready、独占条件后，仅将最后一项替为`--execute-fixed-queries`。帮助/digest/preflight不联网，不读凭据内容或registry，不建输出。凭据只在旧审核console机制内存中使用，输出无凭据。输出仅允许新var/t610-*，不覆盖失败记录，失败后不得仅换输出自动重跑。

lease必需owner=root/status=active/character=1707120702/slot=2/serial字符串7716523971272904706/source_commit/live_source_commit/offline_epoch/offline_retry，以及offline_state_sha256/live_report_sha256/root_verification_sha256全部绑定本次输入；gateway_stopped=true/account_ref="configured test account (not emitted)"/purpose含T610/expected_end非空。

## 离线验证与里程碑整理

11项专项首轮0.897秒全部通过，无skip。覆盖全部13槽逐字段变化和完整性、金币/身份/schema、任务1/2日志、NULL/0/真实时间、隐藏开关观察边界、三消费收据6排列、源报告flags/未决/失败拒绝、proof/lease/terminal绑定、每条查询失败即停与未知退出、最终源码/输入漂移、实际导入闭包、数字/NULL帧及help/digest/preflight无凭据/registry/网络/输出。SQL/console/未来T609报告明确synthetic，仅借历史公开状态和已验schema形状；不是新实服证据。没有运行历史driver或全默认重验。

未验边界：实际T609成功输入、真实任务2日志时间/隐藏开关、完整13槽和金币的本次SQL值、实console退出及持久性均待root。子任务没有访问setupdoc、实服、配置、cache或registry，没有独有var成果。交付commit后停止；每里程碑由root确认停止使用、验收集成（cherry-pick核完整补丁等价或实际集成记录）、无独有未保存成果，先归档必要原证据/var/可复现材料及bundle，再清该任务worktree和临时分支。保留活跃/待验/未集成果、用户分支、主集成分支和main，不重写历史、不对外推送。

## 完整固定SQL（按派发顺序）

identity_before

```sql
SELECT id_idx,hero_order,CAST(serial AS CHAR),hero_type,COALESCE(BINARY name=BINARY '1707120702',0) FROM gamedata.u_hero WHERE id_idx=1 AND hero_order=2 LIMIT 2;
```

quest_schema

```sql
SELECT CASE WHEN BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME='id_idx' THEN 101 WHEN BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME='hero_order' THEN 102 WHEN BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME='quest_index' THEN 103 WHEN BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME='quest_state' THEN 104 WHEN BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME='start_time' THEN 105 WHEN BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME='end_time' THEN 106 WHEN BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME='end_count' THEN 107 WHEN BINARY TABLE_NAME='u_hero_quest' AND BINARY COLUMN_NAME='id_idx' THEN 201 WHEN BINARY TABLE_NAME='u_hero_quest' AND BINARY COLUMN_NAME='hero_order' THEN 202 WHEN BINARY TABLE_NAME='u_hero_quest' AND BINARY COLUMN_NAME='switch_number' THEN 203 WHEN BINARY TABLE_NAME='u_hero_quest' AND BINARY COLUMN_NAME='success_count' THEN 204 WHEN BINARY TABLE_NAME='u_hero_quest' AND BINARY COLUMN_NAME='success_time' THEN 205 END,ORDINAL_POSITION,CASE DATA_TYPE WHEN 'tinyint' THEN 1 WHEN 'smallint' THEN 2 WHEN 'mediumint' THEN 3 WHEN 'int' THEN 4 WHEN 'bigint' THEN 5 WHEN 'datetime' THEN 6 WHEN 'timestamp' THEN 7 ELSE 0 END,(COLUMN_TYPE LIKE '%unsigned%'),(IS_NULLABLE='YES') FROM information_schema.COLUMNS WHERE (BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME IN ('id_idx','hero_order','quest_index','quest_state','start_time','end_time','end_count')) OR (BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='u_hero_quest' AND BINARY COLUMN_NAME IN ('id_idx','hero_order','switch_number','success_count','success_time')) LIMIT 13;
```

quest_log

```sql
SELECT quest_index,quest_state,UNIX_TIMESTAMP(start_time),UNIX_TIMESTAMP(end_time),end_count FROM gamedata.u_QuestLog WHERE id_idx=1 AND hero_order=2 AND quest_index IN (1,2) ORDER BY quest_index LIMIT 3;
```

hidden_switches

```sql
SELECT switch_number,success_count,UNIX_TIMESTAMP(success_time) FROM gamedata.u_hero_quest WHERE id_idx=1 AND hero_order=2 AND switch_number IN (8,9,10,1001) ORDER BY switch_number LIMIT 5;
```

schema

```sql
SELECT CASE WHEN BINARY TABLE_NAME='u_hero' AND BINARY COLUMN_NAME='id_idx' THEN 101 WHEN BINARY TABLE_NAME='u_hero' AND BINARY COLUMN_NAME='hero_order' THEN 102 WHEN BINARY TABLE_NAME='u_hero' AND BINARY COLUMN_NAME='hero_type' THEN 103 WHEN BINARY TABLE_NAME='u_hero' AND BINARY COLUMN_NAME='serial' THEN 104 WHEN BINARY TABLE_NAME='u_hero' AND BINARY COLUMN_NAME='name' THEN 105 WHEN BINARY TABLE_NAME='u_hero' AND BINARY COLUMN_NAME='gold' THEN 106 WHEN BINARY TABLE_NAME='u_item' AND BINARY COLUMN_NAME='id_idx' THEN 201 WHEN BINARY TABLE_NAME='u_item' AND BINARY COLUMN_NAME='hero_order' THEN 202 WHEN BINARY TABLE_NAME='u_item' AND BINARY COLUMN_NAME='serial' THEN 203 WHEN BINARY TABLE_NAME='u_item' AND BINARY COLUMN_NAME='item_idx' THEN 204 WHEN BINARY TABLE_NAME='u_item' AND BINARY COLUMN_NAME='socket_type' THEN 205 WHEN BINARY TABLE_NAME='u_item' AND BINARY COLUMN_NAME='socket_num' THEN 206 WHEN BINARY TABLE_NAME='u_item' AND BINARY COLUMN_NAME='count' THEN 207 WHEN BINARY TABLE_NAME='u_item' AND BINARY COLUMN_NAME='opt' THEN 208 WHEN BINARY TABLE_NAME='u_item' AND BINARY COLUMN_NAME='opt_level' THEN 209 WHEN BINARY TABLE_NAME='u_item' AND BINARY COLUMN_NAME='duration' THEN 210 WHEN BINARY TABLE_NAME='u_item' AND BINARY COLUMN_NAME='synergy' THEN 211 WHEN BINARY TABLE_NAME='u_item' AND BINARY COLUMN_NAME='synergy_level' THEN 212 END,ORDINAL_POSITION,CASE DATA_TYPE WHEN 'tinyint' THEN 1 WHEN 'smallint' THEN 2 WHEN 'mediumint' THEN 3 WHEN 'int' THEN 4 WHEN 'bigint' THEN 5 WHEN 'datetime' THEN 6 WHEN 'timestamp' THEN 7 WHEN 'char' THEN 8 WHEN 'varchar' THEN 9 ELSE 0 END,(COLUMN_TYPE LIKE '%unsigned%'),(IS_NULLABLE='YES') FROM information_schema.COLUMNS WHERE (BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='u_hero' AND BINARY COLUMN_NAME IN ('id_idx','hero_order','hero_type','serial','name','gold')) OR (BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='u_item' AND BINARY COLUMN_NAME IN ('id_idx','hero_order','serial','item_idx','socket_type','socket_num','count','opt','opt_level','duration','synergy','synergy_level')) LIMIT 19;
```

hero

```sql
SELECT id_idx,hero_order,CAST(serial AS CHAR),hero_type,gold FROM gamedata.u_hero WHERE id_idx=1 AND hero_order=2 LIMIT 2;
```

bag

```sql
SELECT id_idx,hero_order,CAST(serial AS CHAR),item_idx,socket_type,socket_num,count,opt,opt_level,duration,synergy,synergy_level FROM gamedata.u_item WHERE id_idx=1 AND hero_order=2 ORDER BY socket_type,socket_num,serial LIMIT 81;
```

identity_after

```sql
SELECT id_idx,hero_order,CAST(serial AS CHAR),hero_type,COALESCE(BINARY name=BINARY '1707120702',0) FROM gamedata.u_hero WHERE id_idx=1 AND hero_order=2 LIMIT 2;
```

最终修订复验：按root复核固定任务1已验end1796690807；11专项0.899秒全部通过，无skip。diff空白检查通过。

## root实际存档核验
原937279b→bca1554集成，实际SQL冻结8a9aa6d；live0221ccd/T609actual02/offline204绑定。一次console/8固定SELECT正常退出、零重试/写入，root核29源码Git字节、query SHA及完整数字帧。任务1仍[1,2,1796684025,1796690807,1]，任务2[2,1,1796694080,0,0]；switch8与1001各count1/time0，9/10缺行（不当作数值0或即时delta）。身份前后[1,2,7716523971272904706,0,1]，heroGP282476，13完整背包槽所有字段一致，三珠不存在。evidence/t610-quest2-save-01.json与root-verification.json。lease已释放，offline204且无网关，未读宠物SQL、不称多表原子保存或崩溃耐久。
