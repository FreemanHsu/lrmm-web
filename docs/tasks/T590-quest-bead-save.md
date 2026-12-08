# T590 · 普通任务珠完整背包选定存档核对

基线584c813，子任务仅离线实现/测试。root唯一实服操作者。复用T554严格选定schema与普通物品解析、T548/T475单console运行器、T572严格数字/NULL帧；不调用任何旧main，不复制旧仓库/宠物检查。

固定5 SELECT，顺序为identity_before、两表18选定字段schema、hero金币、bag完整slot2、identity_after。owner1/hero_order2/type0/name1707120702/serial7716523971272904706不可配置。完整SQL见下方生成清单。查询任何socket_type的当前角色物品（LIMIT81），拒绝非空装备/未知域/重复地址/额外行；全部槽、数量、option/option_level/duration/synergy/synergy_level逐项与最新公开前像比较。item serial保留十进制字符串，可0/重复，不从新serial推导连续身份。

root明确提供当前已正常结束报告、完整offline终态、root proof、活动租约及各原字节SHA；live-source-commit绑定实际报告，source-commit绑定本次工具冻结HEAD及完整import closure。passed或partial都须actual_game_server、非synthetic、normal_close_verified、ended_offline、source_hashes_stable、protected_assets_verified且root_action_required=false；failed不接受。partial只支持正常终态的所选存档观察，不改其原报告状态。before_normal_close唯一且完整，角色/slot固定、任务1可为公开0/1/2或未出现的0，检查当前未决操作。全公开player与完整背包保留；新pickup需本人与物品双证及前后完整背包精确单槽数量变化。

proof必须包含report_sha256、terminal_sha256、source_commit（实际报告），以及root真实核验后填写的三个true：save_inspection_authorized、complete_final_public_snapshot_verified、no_unresolved_economic_result。这些是root核验声明，不替代实际逐项SQL比较。最终offline与报告terminal仅允许非负有限bridge_ms观察时间不同，其它字段严格相等。无epoch/金币/物品数量旧值pin；不引用失败报告当成功。

lease必须owner=root/status=active/character=1707120702/slot=2/serial字符串7716523971272904706；source_commit、live_source_commit、offline_epoch、offline_retry、offline_state_sha256、live_report_sha256、root_verification_sha256绑定本次输入；gateway_stopped=true；account_ref="configured test account (not emitted)"；purpose含T590；expected_end非空。root另核自有gateway停止、五端口释放及唯一操作权。工具在凭据前、每次dispatch前、console退出后重验源、输入及registry ready epoch/原字节，不读取凭据到报告；预留dispatch先写报告再放行，无重试。

```sh
python3 -B tools/check_quest_bead_save.py --help
python3 -B tools/check_quest_bead_save.py --print-source-digest
python3 -B tools/check_quest_bead_save.py --preflight-only \
  --read-only --exclusive-root-lease --gateway-stopped \
  --source-commit <本次工具HEAD> --source-digest <工具摘要> \
  --live-source-commit <实际报告source_commit> \
  --live-report <当前实际报告> --live-report-sha256 <SHA> \
  --offline-state <当前完整offline> --offline-state-sha256 <SHA> --offline-epoch <当前epoch> \
  --root-verification <root核验proof> --root-verification-sha256 <SHA> \
  --root-lease <本次租约> --root-lease-sha256 <SHA> \
  --setup-doc <现有凭据入口路径> --output var/t590-新编号/report.json
```

预检不读取凭据/registry、不联网、不建输出。正式运行仅root将--preflight-only替换为--execute-fixed-queries。任何异常停止并保留provisional，不能自动补发查询；最后源/输入检查和正常console退出同时通过才标selected_fields_observed。

所选边界：本次无level/free_points已证SQL列映射，经root收窄为gold；level/free/stats只保存公开前像，由正常新66重登核，不声称SQL已验。任务日志/隐藏switch、经验、宠物、仓库、完整成长、事务原子、队列屏障及崩溃耐久均未验证。新SQL结果不得扩大成全存档或完整三珠任务闭环结论。

验证：`python3 -B -m unittest discover -s tests/unit -p test_quest_bead_save.py`。T587真实公开report及T554真实metadata为离线fixture；新SQL数值/console帧/root proof授权字段为明确合成，不能当实跑证据。子任务无网络、凭据、registry、配置或进程操作。

里程碑清理：停工待root审查集成及真实验收；root核补丁等价、无独有未保存成果，先归档必要var/可复现证据，再清本工作树和临时分支；不改main或对外推送。

离线交付：13项专项通过（0.648s）；help、固定remote脚本离线编译与预检无副作用测试通过。没有执行任何新SQL/console。

固定查询完整清单（由QUERY_PLAN原字符串列出）：

identity_before

```sql
SELECT id_idx,hero_order,CAST(serial AS CHAR),hero_type,COALESCE(BINARY name=BINARY '1707120702',0) FROM gamedata.u_hero WHERE id_idx=1 AND hero_order=2 LIMIT 2;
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

## root集成与实际验收
36f0ff79→d9b0f32完整patch集成；root13专项0.648s通过，并用当前T591真实16槽前像离线通过。T593独立只读复核13专项通过，无本scope阻断；不扩成完整保存验证。

实际01冻结d9b0f32、live39f993d、offline191：一console/五固定SELECT完整帧，18选定元数据、身份前后[1,2,7716523971272904706,type0,name匹配]、u_hero GP282476、u_item全部16槽与每个数量/附加字段逐项一致；三珠356槽13/354槽14/355槽15各1，无装备。console正常logout，源27项稳定，registry/租约/输入无漂移，零SQL写入/零重试。root独立比较原数字帧、完整查询SHA、27个Git源字节与实际公开后像，见evidence/t590-bead-save-01.json和t590-root-verification.json。

lease已释放，角色仍offline191，未新登录/移动。等级/free/经验/任务hidden/宠仓/崩溃耐久仍非本SQL范围。T590及停止T578树/临时分支/附件在本采集保存里程碑已清：三个独有提交完整binary patch等价、零独有var/ignored，verified完整bundle在var/milestone-archives/t578-t590；main/root/活跃T592保留。
