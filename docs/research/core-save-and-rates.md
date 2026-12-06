# T029 · 核心保存与自然掉落验证准备

2026-12-06；任务基线 `681af67`。**有限静态研究完成，待主 agent 验收；未连接现服、数据库或控制台，未登录、攻击、拾取、操作进程或缓存。没有新随机核心样本，也没有 SQL 实测。** 只新增本报告、`tools/research_core_save.py`、`docs/tasks/T029-core-save-delivery.md`。

最有用的结论：本角色的持久宠物表是 **`gamedata.u_hench_1`**，并非无后缀 `u_hench`；分表规则是 `id_idx % 10`。本地原始配置中 372/373/374 的 `core_rate=0`，419 的 `core_rate=324`；200 级对这四种怪都进入等级差的 50% 档，**没有“角色 200 级必定零掉落”的硬门槛**。这些配置不能冒充当前部署值或运行内存值。

## A · 实际持久 schema、存档路径及最小 SELECT

静态 ext3 分区快照 `/Users/jun/Documents/lrmm/server-test/run/root-read.raw` 内存在 `/var/lib/mysql/gamedata/u_hench_0.frm` 至 `u_hench_9.frm`，以及各自 MyISAM 的 `.MYD/.MYI`。另有 `u_store_hench_0..9`；本任务不查询仓库宠物，也不把口袋 storage1 误叫仓库。没有挂载或写入镜像。

`u_hench_1.frm` 文件偏移 **10021** 起的连续 `FF` 分隔列名，与 ZoneServer 的加载 SQL 字符串 `VA 0x08129bfc / file 0xe1bfc` 交叉对应。实际列顺序共48列：

```text
id_idx, hero_order, serial, position, hench_order, monster_type, name,
sex, state, mixnum, baselevel, max_baselevel, exp, speed_move,
speed_attack, speed_skill, str, dex, aim, luck, ap, dp, hc, hd, hp,
mp, maxhp, maxmp, item0, item1, item2, growthtype, race_val,
ign_att_cnt, add_defense_cnt, enchant_grade, item_slot_total,
item_idx_0, item_serial_0, item_duration_0, item_idx_1, item_serial_1,
item_duration_1, item_idx_2, item_serial_2, item_duration_2,
duration, last_check_time
```

加载 SQL 的尾部为 `from u_hench_%d where id_idx=%u AND hero_order=%d AND position != %d %s`；`U_Hench_Load@08062d50` 在 `08062e3e` 传排除值2，`08062e52–77` 用乘法倒数计算 `id_idx % 10`。`MakeUHenchQuery@0806a330` 在 `0806a4f0–516` 同样按账户ID模10拼表名。因此当前自有 `id_idx=1, hero_order=0` 对应 `_1`，不能把网页实体ID或宠物resource当owner或分表后缀。

| 实际列 | 与当前协议/快照的关系 | 依据 |
|---|---|---|
| id_idx / hero_order | 自有账户、角色序号，目标1/0 | 加载、保存SQL共同使用 |
| serial | 单只宠物的持久序列号；不能以resource或raw_hash替代 | 保存用 `%llu`，`U_DB_HENCH::SetDBSaveData@08056810` 复制64位内部serial |
| position | 0出战、1口袋，与67 storage对应 | `SetUserSaveData` 的3槽分支 `08056dd3` 写0，20槽分支 `080570fc` 写1 |
| hench_order | 所在容器槽位，与67 slot对应 | `08056dd7–de1` / `08057100–107` 写循环下标 |
| monster_type | 资源/种类，对应67 resource | `08057113–11d` 复制内部核心+0xe，`MakeUHenchQuery@0806a63f–643` 输出 |
| name | 保存名字；比较应保留原编码字节 | 保存拷贝24字节名字；建议SELECT HEX(name)，避免客户端字符集误转 |

本轮没有完整解码 `.frm` 的 SQL 类型、nullable、索引/唯一约束；不能仅凭名称列表宣称DDL已完整恢复。若主 agent 未来需要当前 schema 验证，可先执行下列**纯元数据 SELECT**，不读凭据、不扫描用户表：

```sql
SELECT COLUMN_NAME,ORDINAL_POSITION,COLUMN_TYPE,IS_NULLABLE,COLUMN_KEY
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA='gamedata' AND TABLE_NAME='u_hench_1'
  AND COLUMN_NAME IN ('id_idx','hero_order','serial','position','hench_order','monster_type','name')
ORDER BY ORDINAL_POSITION;
```

最小资产身份核对查询，**本任务未执行**：

```sql
SELECT id_idx,hero_order,CAST(serial AS CHAR) AS serial_decimal,
       position,hench_order,monster_type,HEX(name) AS name_hex
FROM gamedata.u_hench_1
WHERE id_idx=1 AND hero_order=0
ORDER BY position,hench_order,serial;
```

不加 position 过滤是为了显露异常位置，而非把异常行隐藏；范围仍只限自有一个角色。不使用 `SELECT *`，不查询其它owner。serial输出十进制字符串以避免JavaScript超过53位丢精度；name_hex是既有自有宠物名字字节，记录应按现有脱敏规范处理。SQL仅比对身份与位置，不能证明全部成长、技能、装备、HP字段完全不变。

若主 agent 先沿用现有控制台工具的 `tabular_rows` 数值解析，最小布局核对可以用下面五列；它没有serial，因此只能核对数量/槽/resource，不能替代完整身份基线。现有 `rows` 固定四整数过滤器不适配：

```sql
SELECT id_idx,hero_order,position,hench_order,monster_type
FROM gamedata.u_hench_1
WHERE id_idx=1 AND hero_order=0
ORDER BY position,hench_order,serial;
```

已知历史六宠来自 `tests/fixtures/entry-packets.json`：`(position,hench_order,monster_type)` 应为 `(0,0,1318),(0,1,2035),(0,2,2034),(1,0,543),(1,1,543),(1,2,543)`。**这不是当前 DB 行，也不包含可供本轮确认的serial。** 三个543必须按独立serial/槽保留，不能按种类聚合。主 agent 后续应在正常下线并完成存档后保存六行身份基线；未来自然新核心成功、正常下线后再SELECT，要求六个原serial仍在原位置、只增加预期空口袋槽的新serial/resource，再重登入图用完整67记录核对。67不公开持久serial，所以只能通过受控前后差集关联，不能伪造67中存在serial。

服务端存档链已找到：`ZC_UnRegist@080e60e0` 的 `080e6200` 调 `AddTo_GameSaveList@08087250`；后者在 `08087278` 调 `U_SAVE_LIST_DATA::SetUserSaveData@080584e0`，再于 `08058596` 调 `U_DB_USER_DATA::SetUserSaveData@08056b70`，枚举出战3槽与口袋20槽。`DB_Save_MyGameData@08086ec0` 在 `08086f52` 调 `SaveGameDB@08082dc0`，后者先删除该owner/hero的分表记录，再逐条调用 `MakeUHenchQuery` 插入保存快照。**这是解释现存服务器行为，不是提供或授权删除操作。** 定期保存也经 `CGameDataSaveManager::SaveUserData@0805ac40 → AddTo_GameSaveList`。队列、异步完成与MyISAM说明不能把67到达或退出请求送出视为已落盘；本轮不声称固定几秒就保存完成。

已读 `tools/check_inventory_save.py`：它会读取原DOC凭据、SSH进入私有控制台，且普通物品结果解析假设四个十进制整数字段。**本任务未导入或运行它，也不能直接拿它验证七字段宠物结果。** 后续若获授权，应由主 agent 单独制定严格白名单查询和脱敏解析，不修改本任务范围外工具。

## B · 112地图配置、核心概率及200级条件

来源均为上述离线镜像内 `/var/lib/mysql/S_Data/`。`s_monster.frm` 偏移13657列名表，第0列type、第3列start_base_level、第11列core_rate；31列。`s_mob.frm` 偏移23051，61列；`s_zone.frm` 偏移13302，20列。工具永久保存完整列名段及下面有限行的原字节锚点。MYD采用本版本有限的长度前缀字段摘录，**不是通用MyISAM恢复器**；s_monster仅解码前12字段，不猜测后续nullable布局。

| s_monster.type | 本地名字 | start_base_level | core_rate | MYD行前缀偏移 | 200级差值/倍率 |
|---|---|---:|---:|---:|---|
| 372 | 蓝龙 | 120 | 0 | 29204 | 80 / 50% |
| 373 | 超级库玛 | 107 | 0 | 29304 | 93 / 50% |
| 374 | 超级呀呀鸟 | 101 | 0 | 29411 | 99 / 50% |
| 419 | 雪地狮 | 106 | 324 | 34132 | 94 / 50% |

本地 `s_zone idx112`（MYD偏移5390）`mob_able=1,min_mob=100,max_mob=140,mob_peruser=2,min_level=1,max_level=1000`。名字原字节为UTF-8“象牙海岸”；本报告不依赖名字选择行。`/root/mm2/server/zs1/myzone.cfg` 有独立 `112` 行。这里没有发现一个叫“核心掉落地图开关”的已证实字段，不能把 `mob_able`、`appear_rate` 直接解释为核心掉率。

本地四种目标刷怪记录：

| s_mob.idx | monster_type | zone_idx0 / birth_zone_layernum0 / appear_rate0 | 第二配置 | MYD偏移 |
|---:|---:|---|---|---:|
| 316 | 374 | 112 / 2 / 25 | 无112第二配置 | 53455 |
| 334 | 419 | 112 / 1 / 25 | 无112第二配置 | 53607 |
| 339 | 373 | 112 / 1 / 25 | 无112第二配置 | 53756 |
| 366 | 372 | 112 / 1 / 10 | zone_idx1=112，layer1=2，appear_rate1=10 | 54060 |

`s_mob` 是6组zone/layer/appear配置，查询不能只检查zone_idx0。其appear_rate是生成配置，不是核心掉率。s_mob373名字写“超级酷玛”，s_monster为“超级库玛”，以数值monster_type连接。

未来主 agent 可读取当前数据库的最小配置集合（**均未执行**）：

```sql
SELECT type,start_base_level,core_rate
FROM S_Data.s_monster
WHERE type IN (372,373,374,419) ORDER BY type;

SELECT idx,mob_able,min_mob,max_mob,mob_peruser,min_level,max_level
FROM S_Data.s_zone WHERE idx=112;

SELECT idx,monster_type,
       zone_idx0,birth_zone_layernum0,appear_rate0,
       zone_idx1,birth_zone_layernum1,appear_rate1,
       zone_idx2,birth_zone_layernum2,appear_rate2,
       zone_idx3,birth_zone_layernum3,appear_rate3,
       zone_idx4,birth_zone_layernum4,appear_rate4,
       zone_idx5,birth_zone_layernum5,appear_rate5
FROM S_Data.s_mob
WHERE monster_type IN (372,373,374,419)
  AND (zone_idx0=112 OR zone_idx1=112 OR zone_idx2=112
       OR zone_idx3=112 OR zone_idx4=112 OR zone_idx5=112)
ORDER BY idx;
```

SQL能确认数据库，不证明运行ZoneServer已经加载相同数据；本地myzone.cfg也不能证明当前启动目录配置。全局核心倍率 `float[0x0814cc30]` 和角色倍率字段 `u16[hero+0x1af64]` 是内存状态，本轮没有证实对应持久表列，**不编造SQL读取这两个值**。二进制存在运行时更新全局倍率的路径，因此不能仅凭数据库表给出现服最终掉率，也不建议通过管理命令或重载来“验证”。

## 静态掉落公式与零概率边界

`LoadSMonsterData@08081870`：`08081be3–1c00` 将第11列core_rate读为整数写 `S_MONSTER_DATA+0x34`；`08082271–27d` 将它复制到 `S_MOB_DATA+0x20`；`XMOB::Create@080c2fd0` 的 `080c303c–03f` 再复制到怪物 `+0x4b8`。`DropCore` 使用的是这份已经加载的值。

`XMOB::DropCore@080c5260` 的关键逻辑（正常非负、不过界倍率范围；不推广到溢出或非正常浮点值）：

1. `080c526c–273` 检查排序记录第一项的首个整数必须>0；之后它被乘以角色结构步长取角色指针。**它是贡献记录中的角色索引，不是“伤害数值>0”的直接比较**。无有效首项会返回0。谁被选为首贡献者及伤害排序全细节本轮不展开。
2. `080c5284–52c6` 取怪物core_rate，乘全局float倍率，向零截断为整数阈值。角色 `+0x1af64` 非0才乘 `value/100.0` 再截断；0在这里是**跳过倍率覆盖**，不是乘0（`080c52d5–d8 → 080c5355–5388`，常量 `0x08127bc0=0000c842` 即100.0）。角色倍率字段另以有符号16位加载，不能对任意超范围值建立正常倍率承诺。
3. `080c52da–52f8` 比较选中角色等级 `+0x8e` 与 `s_monster.start_base_level`，不是当前怪物随机显示等级。角色≤表等级或超出0..9级不减；差10..19→90%，20..29→80%，30..39→70%，40..49→60%，≥50→50%。整数乘除会向下截断。
4. `080c52fa–5315` 调 `Dice(1,10000000)`，判 `threshold > dice−1` 才进入生成。普通数值域内阈值0不可能成功；正阈值也不保证某次成功。通过随机判定之后 `MakeMeCore` 仍可失败，最终还须 `AddFieldCore`；没有“概率非零即可视为已掉落/已取得”。

因此：若现服加载的372/373/374仍为本地0，正常倍率与等级修正不能把它变为正值。419在**额外假设全局倍率1、角色倍率0或100、200级首贡献者**时阈值为162，对随机判定是 `162/10000000 = 0.00162%`；这是条件计算，**不是当前实测掉率**。200级本身不是0的理由；全局倍率0、很小倍率截断、极小基础值再被等级截断、无有效首贡献者、核心构造失败均可能导致无核心。未核验的队伍/归属/持续时间和运行时条件保持未知。

拾取与持久化仍遵循 [core-pickup.md](core-pickup.md) 与 [core-entry-barrier.md](core-entry-barrier.md)：自然kind1的70、唯一81、新口袋槽完整67、本角色87，以及正常下线/重登和持久化差集缺一不可。历史419地面快照只说明曾出现核心，不能取代本轮新样本；不移动、召回、合成或丢弃六只旧宠物来制造条件。

## 源指纹、归档与复验

下表镜像内路径均通过只读原始ext3解析读取。未对大镜像做无界全文扫描；按文件给SHA，原镜像路径本身不是内容指纹。带符号ZoneServer副本与镜像内文件SHA相同。辅助阅读 `/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm` SHA `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`，最终复验依赖ELF机器字节而非临时反汇编文件。

| 镜像内源路径 | SHA-256 |
|---|---|
| /var/lib/mysql/gamedata/u_hench_1.frm | `5e95f8176efac5087757f5a0b1a63be7de0c9896e00cbef5d369e3459f7f997b` |
| /var/lib/mysql/S_Data/s_monster.frm | `f260585d30d2ddaaf92c3bb94a01938cc3a7468cd61f76d5a9ad979e69391bbc` |
| /var/lib/mysql/S_Data/s_monster.MYD | `d278d11239c06fafddeb10469b41beb048de5d30be156f0d24272d91e8a7477e` |
| /var/lib/mysql/S_Data/s_mob.frm | `82b7d9c5f14d851803d69edb9e6b2bc5e4a0cab1451344929146fe1cdeb8809f` |
| /var/lib/mysql/S_Data/s_mob.MYD | `ad698a37ce0339d7a8b9fd0d493803702d91f958c3ca5881f7e90362c34d4e33` |
| /var/lib/mysql/S_Data/s_zone.frm | `717849678b3ef89e02b3de7c8885110faf3394aebc905a25aab755b6da1de1bd` |
| /var/lib/mysql/S_Data/s_zone.MYD | `f592e11c8f340ad2f2cc6f4d27117d884dba7344c7b80d055d6832ba3b639bb0` |
| /root/mm2/server/zs1/myzone.cfg | `62f2926fe8a3a991b434c7173eb03810a876ac35471887e873e4164383107101` |
| /root/mm2/server/zs1/ZoneServer | `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` |

工具内永久内嵌35个非秘密有限锚点：4个完整列名区域、4个monster前12列、4个mob完整61列、1个zone完整20列、myzone的112行、18段机器码/常量与3条宠物SQL格式字串。没有任何用户表数据、凭据、登录正文或控制台输出。归档规范JSON SHA `749e4677de1aac60b0160246eb8da97b7c91f6532518ed10e4efcf2f2e690b7b`。默认只检查这些归档及有限等级边界模型，**不是独立验证原始二进制，也不是实服测试**。

```sh
python3 -B tools/research_core_save.py
python3 -B tools/research_core_save.py \
  --root-image '/Users/jun/Documents/lrmm/server-test/run/root-read.raw' \
  --server '/private/tmp/lrmm-growth.eTFN7n/ZoneServer'
```

两种模式本轮均通过；full-source检查镜像内9个文件完整SHA与35个锚点，再核对外部server副本SHA。镜像参数只允许离线raw ext3分区快照；工具不支持运行中VM磁盘，不挂载、不写文件、不联网、不使用子进程、不自动找凭据。临时server副本消失时可提供同SHA的其它本地副本；默认模式仍可独立阅读永久归档。

交付边界：现服schema/配置未读，运行时倍率未知，六宠当前serial未知，新随机70→81→67→87及落盘/重登链未取得。不得以本报告宣布核心实服验收成功。
