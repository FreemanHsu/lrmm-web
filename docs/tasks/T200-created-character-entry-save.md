# T200 · 新角色首次入图后只读存档核验

2026-12-07；分派基线由 root 指定为 `92b0b11`，随后 root 在 `d5ba01e` 归档 T193（运行代码未变）。仅新增本任务 tool、unit 和本任务单，未运行 Git。**工具准备交付、待 root 验收；没有进行 HTTP、SQL、console、SSH、登录、浏览器、进程、配置读取或构建。** 只读既有公开证据、源码及下述精确已知原服务端成员；未读 system.dat 或扫描秘密。

## 固定输入和当前边界

- T193 归档 `docs/evidence/t193-created-character-entry-live-01/report.json`，字节 SHA256 `9b815deda1b8f59b938add894b1e7c2d19a87e8dac573589f683e23bffc8fc9a`。真实/非合成/passed、固定新 slot1/name1707120701/type0/level1；初始和退出前公开快照相同：map130、cell(134,157)、gold0、完整空宠/物品/技能、skill_point0。正常退出的 offline6/retry0、last_close epoch5 complete login+manager+zone 是本工具唯一允许身份。不会将任务或公会误称为已观察空集合。
- T190 第二轮归档 `docs/evidence/t190-created-character-save-02.json`，字节 SHA256 `1ea91ea557f34a2adf37c54a3f8ff2e391c3db74e296d242eb3494e0749e7cc4`。此前固定 uid1/slot1 的 hero1、其余五表0，serial `7716319698333339649`。复用 T190 的 T186/T167/静态创建依据门禁；不读取生产 journal。
- 必须严格符合 T193 中的固定 T190 引用，T193 source 起止相同，所有当前 gateway 文件、三个 SQL tools/helper 及 T193 入口源码仍与该次实际报告相同。新增 T200 本身、unit、任务单、两份报告及 T190 指纹集合共同纳入本轮 source digest；每查询前后复核。当前磁盘指纹不代替 root 对已加载进程的核实。
- 不允许传入其它角色、任意 SQL、表、字段、报告路径或期待资产值。任何不同会话 epoch 都须另行审核，不放宽固定 offline 门禁。

## 坐标和金币列的精确依据

T098 已确认 `/private/tmp/lrmm-growth.eTFN7n/ZoneServer` 的固定 ELF。此次只读这个精确路径，重算整个文件 SHA256 为 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`，与 T098 相同；没有搜索其它文件或读数据库用户记录。

|固定 NUL 终止 SQL|不含 NUL 的字符串 SHA256|与本任务有关的原始片段|
|---|---|---|
|file `0xe1ea8`，hero load|`a8a5c9a42d09391a1ce1dd42eb8eb36b198b6b3f3164a97a778fbca772b3e025`|`hero_type, now_zone_idx,now_zone_x,now_zone_y,init_pos_layer,revive_zone_idx,baselevel,gold`；末尾 `from u_hero WHERE id_idx=%u AND hero_order=%d`|
|file `0xe2830`，hero save|`9679c0ce1031cab6eca1dc0c50adbaccb2d7d6f26f42e6b0d6f6a3e5c8ad449e`|`update u_hero set revive_zone_idx=%d,init_pos_layer=%d,now_zone_idx=%d,now_zone_x=%d,now_zone_y=%d,baselevel=%d,gold=%u`；末尾 `where id_idx=%u and hero_order=%d`|

只将这些字符串用作字段名和位置/金币语义依据，**不会执行其中的 UPDATE**，也不从静态字符串假设当前 schema。`init_pos_layer` 仍不是坐标。坐标限定非负16位，金币限定非负32位；本次严格要求已观测小值134/157/0，不能据此宣称支持所有存档范围。实际运行前必须逐列通过 live metadata 门禁，列缺失或类型不支持即停止。

## 七次短 SELECT

1. T190/T167 原六表 BASE TABLE 元数据，LIMIT7，恰六个表。
2. 原十二个 owner 列元数据，LIMIT13，名称/整数类型/ordinal 必须完整唯一。
3. hero 的十九个所需列元数据，LIMIT20：T190 原十五数字列，加 `now_zone_x,now_zone_y,gold`，以及只用于相等比对的 `name`。每列恰一次，所有数字列须整数，name须 char/varchar/binary/varbinary。不返回默认值、注释、账号或用户字符串。
4. 原三 count 的第一组 UNION ALL：hero/guild/item；固定 owner=1、slot=1，hero须1。
5. 原三 count 的第二组 UNION ALL：pet/quest/skill；精确唯一 marker 1904/1905/1906。
6. 固定 marker2000、name相等flag及十八个数字字段；固定 `WHERE id_idx=1 AND hero_order=1 LIMIT 2`。恰一行、每项是真整数、完整宽度及固定值验证。严格要求 serial/uid/slot/type/head/level/四创建属性/skill_point，以及地图130、x134、y157、gold0；layer/revive/speed仅观察。item/pet/skill计数须0，匹配 T193 完整空快照；guild/quest计数可非零，仅观察。
7. 再次固定 hero count须1，最终 offline/source复核后才能发布任何 hero/count/schema。

沿用 T195 的两组三 count，保留7次控制台会话和16个 HTTP 状态样本；没有退回11次循环，没有额外 SQL/睡眠/重试/恢复。所有 SQL 是单条 SELECT，每条只含一个终止分号，引用后 SQL 参数均小于1000字节；最长仍是未改的 owner 元数据686字节（shlex.quote 后864字节）。该长度不含 helper 的 shell 包装或账户参数，不能冒充完整串口命令长度。查询报表只记录 SHA，不保存 SQL 原文或 console。

## 执行与失败约束

`--print-source-digest` 是纯离线独立模式，不可混入执行参数。root 审查后如单独登记 SQL 操作权，入口必须同时提供：

```text
--exclusive-root-lease --loaded-source-attested --read-only
--setup-doc <既有私有文档>
--source-digest <本次审查的摘要> --source-commit <冻结提交>
--output var/<全新报告>.json
```

没有注册或获取锁；上述声明不代替 root 实际确认。配置凭据只经既有 helper 载入内存、stdin传输，最终 clear，绝不报告路径、内容、原异常或原始console。每次 SQL 前后读取固定无代理/无重定向 `GET http://127.0.0.1:18800/api/state`，严格要求与固定 offline6/retry0/close5 身份相同；每query要求 `logout_existing=True`，返回 `read_only` 和 `console_logged_out` 必须严格 true。失败不继续下一query，未确认退出就不能保留上次的退出证明。

复用 T190 总180秒deadline、helper原超时及全新 var JSON/拒绝符号链接/拒绝覆盖限制。任何字段不符、console异常、末次状态或source漂移都不发布局部hero/count/schema，`entry_fields_match` 和 `empty_assets_match` 保持false。所有外部异常只报告固定类别及可识别白名单stage，不附原文。成功状态唯一 `stored_entry_observed`。

## 离线验证

```sh
python3 -B -m unittest discover -s tests/unit -p test_created_character_entry_save.py
```

实际 **31项通过**，HTTP、凭据加载及 console 全部mock。覆盖固定归档hash与T193语义/源绑定、七条查询精确作用域和长度、三个metadata门禁、全部固定字段包括serial/map/cell/gold、NULL/行宽/范围/布尔、三count精确marker、任务/公会非零仅观察、item/pet/skill非零失败、每query read-only/logout/异常不重试、16个offline样本逐处身份变化、首尾及每query源漂移、末次失败不泄露局部结果、凭据clear、独立digest/执行opt-in、新输出/符号链接、main成功和脱敏失败输出。helper兼容性只执行从REMOTE AST提取的纯数字解析表达式，不运行REMOTE。

成功也只证明该时刻存储值与固定首次入图快照一致；七条查询非原子事务，不证明崩溃恢复、其它角色、后续重登、所有奖励逻辑或任务内容。此交付不是实服SQL验收。不得据失败重发首次创建/首次入图、删除角色、改journal、补偿写库或重启服务。

root主审：完整读取执行入口、七查询/前后离线和源码检查、schema/数字值/失败脱敏/console退出与凭据清理逻辑；重新运行31项离线mock通过。只绑定T193后端和SQLhelper，当前纯NPC命名空间展示修复另纳入本次源摘要，不因纯网页改动重复首次入图。待冻结后root独占实读。

## root实际查询01
98181f2/source digest94bd6ed0c81501f836eacfc774c00845a5362ce5f9d73d683517a902c3287f73；2026-12-06T22:56:09–23Z，stored_entry_observed。同serial/创建字段、map130/(134,157)、gold0、init_pos_layer0、revive130/speed4/skill_point0；hero1其它五表0。全部console正常退出、前后offline6/retry0/fullclose5三连接不变。root复算source并归档evidence/t200-created-character-entry-save-01.json，操作权释放。此后T205修改gateway，旧固定工具正确拒绝重跑。默认检查中的正向历史证据unit原先错误依赖当前gateway必须永远相同，改为模拟归档runtime；另加入新gateway文件必须拒绝断言，不放宽生产门禁。首次默认失败保留var/t205-integrated-default-01.log，修复后1434Python+全部配置JS通过，另T209新增10项root通过。
