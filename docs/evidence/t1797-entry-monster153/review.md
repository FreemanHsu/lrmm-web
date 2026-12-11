# T1797 · 023入口普通153有限审查

**153普通攻击无新增协议资源门槛，可按主代理已授权的fresh153目标进行有限练级；但它的原普通掉落不包含357/5917，不能把197的清理闭环套到153。** 基线 `22546c3b95321d43e4fa5b93491af143606b80af`。本轮只有离线原镜像/代码/冻结state读取及本目录写入，未改产品、缓存、共享文档或提交，未作HTTP、SQL、浏览器、服务或进程操作。

## 原配置的精确范围

沿旧T1797同一只读ext快照方法，读取 `/Users/jun/Documents/lrmm/server-test/run/root-read.raw` 内已SHA固定的8个相关MYD/FRM成员；不是当前数据库查询，也不是MyISAM活动行全面枚举。最终脚本只按下列固定payload偏移复验：

|原成员及范围|已核事实|
|---|---|
|s_mob.MYD [19024,19158)|idx47，zone23/layer2，monster_type153「喇叭蜂」，move_type0/agressive0/sight_range5，mobitem_idx43|
|s_monster.MYD [9284,9335)，前12字段|153，race4，start_base_level9，speed_move3，speed_attack/hench_speed_attack1700，speed_skill/hench_speed_skill5000，core_rate原值810000|
|s_mobitem.MYD [3681,3760)，33字段|drop43，base_money0/bonus_money0；仅两个非零item槽见下表|
|s_item.MYD [22363,22482)，50字段|170「猎人-传送戒指」，price0/type0/maxCnt0/duration0/duration_type0/restrict_type0|

原全表SHA、字段名/完整字段、payload hex与SHA保存在 `audit.json`。**速度单位、HP/伤害公式、core_rate和percent的实际概率及当前部署值均没有由本审查证明。** 不根据名称推断170可用于回城/传送，也不扩核心153拾取、召唤或用药范围。

## 普通掉落与现有整理支持

|原drop43槽|原item / percent_raw / count|当前客户端支持和缺口|
|---|---|---|
|0|9999 / 45000 / 1|目录无此ID；特殊含义未证，不称金币，不据原配置造drop或安排特定拾取/出售|
|1|170 / 5000 / 1|普通kind0拾取无物品ID白名单；实际fresh70地面记录、85与本人87齐全才确认。完整源整件移空槽通用入口可用；暂无本轮实取证据|

170原maxCnt0，目录显示max_stack0，不作为普通可堆叠物。现手动拆合13项不含170；不能为了整理扩族。新普通记录的附加属性仍以实际85为准，不从70或原掉落表假定全0。

**出售不支持170**：当前可信profile仅5904..5910及独立核价5917；170原价0也没有正收益依据。**仓库不支持170**：当前物品政策只5904/8115。整件移空槽仅换位置，不释放占槽；没有本次证据支持170销毁/使用/无限清槽。

四个纯模型探针已通过：170新槽普通拾取要求85+本人87、170整件移空槽要求双槽观察、170不在手动拆合profile、170无可信sale profile。它们只证明通用客户端路径及范围，不是新实际掉落/交易/保存。

## 普通攻击与本轮最小范围

`gateway/standalone.py` `/api/attack` 与 `web/gameplay-ui.js:attack` 没有197或153专属白名单；resource是fresh目标身份比较字段，允许整数1..65535，实际攻击编码引用当前实体id。仍要求当前kind4/正确key与id0..1023、相同resource/entry_generation/对象、HP>0未死亡、当次epoch及共享锁。出战宠物使用当前slot/generation/存活记录，不以历史208身份替代。

主代理的lease只扩到197/153且总kill预算仍4；产品通用攻击范围不构成61/255授权。无需为153修改战斗代码、重用旧深处坐标或增加技能/MP消费机制。HP3704/MP3705、普通208各自资格与本补审无关，保持原范围。

冻结 `practice-entry04/state.json` SHA `28be16f12bdb43b29b9bbffa2c0bfd48fd0e203da79a92d526773c47d6a5eca4` 显示1019/023当前153为level9、HP44/44、status0，尚无地面drop。该冻结时点208在口袋，没有active208；主代理若随后正常出战，必须用其最新roster，不能把本冻结样本当新攻击前像。本文刻意不提供可重放entity key/代次/坐标请求。

可核项：正常页面fresh153普通战斗、有限击杀结果、自然出现且仍当前的普通drop拾取、所获170整件整理。未知项：本轮153具体掉落、当前drop43配置/概率、9999含义、170用途与持久保存、170可持续清槽。没有自然掉落则保留未取得，不为掉落无限刷；153入口练级与197掉落清槽验收应分别陈述。

到此停止扩查。报告及所读源/冻结原包指纹见 `pins.json`。
