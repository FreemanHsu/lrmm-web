# T570：任务1存档的有限只读核对范围

T570 agent只读复核；root保全两个固定来源到ignored `var/milestone-archives/t570`并逐字核SHA。没有SQL、网络、游戏、服务修改或全库检查。指纹见`docs/evidence/t570-quest-save-scope.json`。既有`tools/starter_reward_save_model.py:37`只处理隐藏switch，不可当公开任务日志。

|用途|表/选定列|角色键|
|---|---|---|
|43/42任务日志|gamedata.u_QuestLog: id_idx,hero_order,quest_index,quest_state,start_time,end_time,end_count|id_idx+hero_order，业务键quest_index|
|Lua GetSwitchCount/AddSwitchCount|gamedata.u_hero_quest: id_idx,hero_order,switch_number,success_count,success_time|id_idx+hero_order，业务键switch_number|

两表没有角色serial。先用当前自有角色u_hero唯一serial/name核uid+slot，再读限定任务1和开关7/8/1000；不需要账号表。serial用十进制字符串保真，禁止JS Number。LIMIT多留一行探测重复，不静默截断；NULL保留，不视作0。

## 固定原服务端依据

原镜像`/Users/jun/Documents/lrmm/server-test/run/root-read.raw`精确成员`/root/mm2/server/zs1/ZoneServer`，SHA5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb。现有`tools/research_core_save.py`的`Ext3Snapshot(Path(image)).file(member)`可只读提取，结束关闭`fs.handle`；无需执行其完整九文件研究模式。依据`docs/research/core-save-and-rates.md:139`。辅助asm原生成命令未知，保全的文本SHA不当可重建承诺；可从固定ELF按以下地址重新反汇编核语义。

- U_Quest_Log_Load@08060070 / SQL08129188：select quest_index,quest_state,UNIX_TIMESTAMP(start_time),UNIX_TIMESTAMP(end_time),end_count from u_QuestLog where id_idx=%u AND hero_order=%d。
- U_Hero_Quest_Load@08060110 / SQL0812921c：select switch_number,success_count,UNIX_TIMESTAMP(success_time) from u_hero_quest where id_idx=%u AND hero_order=%d。
- U_Quest_Log_Handle@0805fec0..08060060→InitQuestLog@08072e00。U_DB_QUEST_LOG::SetDBSaveData@08056630 / MakeUQuestLogQuery@0806a100：+0 quest_index:u16、+2 state:u8、+4 start_time:u32、+8 end_time:u32、+12 end_count:u16；+3是对齐空隙。
- U_DB_QUEST::SetDBSaveData@08056610 / MakeUQuestQuery@0806a160：+0 switch_number:u16、+2 success_count:u16、+4 success_time:u32。这些是x86小端内存结构，不是MYD物理行格式；SQL存独立列，无任务blob。
- GetSwitchCount@08077840→CQuest::getSwitchCount@08071ed0：缺失返回0。AddSwitchCount@08077680→CQuest::addSwitchCount@08072730：非零做u16加法，缺失/零设增量并AddReplaceList；该路径不调用time、不更新success_time。
- StartQuest@08072c70新建state1、start time、end_count0；EndQuest@08072ba0仅已有state1→2、end time、end_count≤64999时+1。
- SaveGameDB@08082dc0的08082fe8..0808317d分别遍历两个变更列表，按uid/slot/业务键先DELETE后INSERT。42/43/A7都不是DB提交ACK，不声称两表原子保存。
- MakeQuestLogPacket@0809d2e0 / SendQuestLogRefreshPacket@08072020：43=count:u16LE后每项quest:u16LE/state:u8；42单项同布局，无时间/完成次数/隐藏switch。

原两份frm字段序与表完全对应，均有MyISAM标记，指纹见证据。历史`t250-starter-reward-save-04.json`元数据：u_hero_quest id_idx int unsigned NOT NULL、hero_order tinyint unsigned NOT NULL、switch_number smallint unsigned NOT NULL、success_count smallint unsigned NULL。这是历史，不冒充本次现查；u_QuestLog与时间列需要限定information_schema.COLUMNS现核。

## 最小查询形状（未执行）

身份必须唯一且为当前自有slot2；所有占位由固定白名单工具内部绑定，不能接用户任意SQL。

```sql
SELECT id_idx,hero_order,CAST(serial AS CHAR),
 COALESCE(BINARY name=BINARY :self_name,0) AS name_matches
FROM gamedata.u_hero
WHERE serial=:self_serial AND BINARY name=BINARY :self_name LIMIT 2;

SELECT quest_index,quest_state,UNIX_TIMESTAMP(start_time),
 UNIX_TIMESTAMP(end_time),end_count
FROM gamedata.u_QuestLog
WHERE id_idx=:self_uid AND hero_order=:self_slot AND quest_index=1 LIMIT 2;

SELECT switch_number,success_count,UNIX_TIMESTAMP(success_time)
FROM gamedata.u_hero_quest
WHERE id_idx=:self_uid AND hero_order=:self_slot
 AND switch_number IN (7,8,1000) ORDER BY switch_number LIMIT 4;
```

元数据查询仅BINARY schema=gamedata与上两表的上述12个选定列，读取TABLE_NAME/COLUMN_NAME/ORDINAL_POSITION/DATA_TYPE/COLUMN_TYPE/IS_NULLABLE，LIMIT13检测额外记录。日期/时区/零时间的UNIX_TIMESTAMP结果以本轮返回为准，不将NULL转换为0。

领取正常保存后：唯一log1 state1、首次end_count0；有SQL前态才能声称switch1000+1，无前态只报告实际值，不能由空43推断隐藏switch0。缺珠拒绝后日志和三个开关保持。完成后：state2、首次end_count1、switch7/8各+1、1000不变、start保持/end更新；原Lua不扣珠、不加金币。恢复的新43核日志，新NPC菜单核隐藏分支，不补旧收据ACK。不需要重查无关账户/存档或扩大整个时间系统调查。
