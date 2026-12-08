# T683 · 普通即时 HP/MP 消耗机制扩展

状态：**纯 profile / 意图已实现，新增九项未实服验收；公共 API / UI 由 root 集成**。共同基线 `6a50e29`，隔离分支 `codex/t683-item-mechanisms`。本任务只读原资源/固定静态表，未连接网络、API、SQL、Chrome、进程或共享缓存。所有新增测试数据为 synthetic，不能当真实消费。

遵循 CURRENT / FEATURES 双队列：这批新增普通 MP 与 HP 同族玩家入口；已有 3704 正常、HP-only 恢复、数量和 SQL 证据复用，不重新把同构验证作为主线。新族配置、代表 MP 正常流程与必要恢复列入验收欠项。

## 支持的完整有限类别

类别边界为固定 1707 客户端目录内的 type2，服务端 `type2/maxCnt999`、`require_level/type/value=0`、`equip_type=0`、`duration_type=0`；整个效果表恰有一项 `effective_type1`、子属性 10 或 11、加值 1..65535；无死亡 bit4 / 公会 bit7；原客户端 delay=0。来源校验遍历全部 **517** 个 client type2 ID，满足该定义的 **10** 项如下。它不是所有普通药品或整个服务端数据库的全集，更不是所有 type2 都可用。

|ID|原客户端名称|角色属性|无符号加值|原 restrict_type|当前服证据|
|---|---|---|---|---|---|
|3704|HP补充药水|HP / 10|65535|262|既有实际配置、消费、恢复、保存|
|3705|MP补充药水|MP / 11|65535|262|本批仅固定原表与源码|
|8101|保养品箱子|HP / 10|350|262|本批仅固定原表与源码|
|8127|棒棒糖|HP / 10|600|1|本批仅固定原表与源码|
|8143|生命一般药水|HP / 10|1000|0|本批仅固定原表与源码|
|8144|精神魔法药水|MP / 11|1000|0|本批仅固定原表与源码|
|8205|巧克力|HP / 10|600|1|本批仅固定原表与源码|
|8344|HP补充药水|HP / 10|50000|14|本批仅固定原表与源码|
|8345|MP补充药水|MP / 11|50000|14|本批仅固定原表与源码|
|9391|猎人mm高级药水|HP / 10|5000|10|本批仅固定原表与源码|

8101 虽叫“箱子”，固定服务端实际只有 HP350 的单一属性效果，无随机开箱效果，不能依名称扩展任何其他箱子。9391 服务端名称为“猎人高级药水”；名称差别不改变已读 effect。8344/8345 是加50000，并非65535，UI不能凭“全部恢复”文案承诺补满。

517 项中56项有同类普通 HP/MP效果但原客户端 delay 非零，暂未支持，保留下一批按原同 ID 延迟门禁整体扩展。另355项不是单一 HP/MP 属性，95项不是恰一 item / effect 摘录，1项有不同要求/时效；拒绝原因保存在私有原始报告。不能把这些排除写成服务器不可用。比如77要求type3且restrict141，8939/8940服务端行与客户端同名活动药水编号不一致且duration2，不归入本类。

## 源码与数据证据

复用 `tools/research_hp_item.py` 的固定输入及四个白名单静态表；新 `tools/research_ordinary_consumables.py` 先核所有原 EXE/反汇编/SCT/表 SHA，再解析固定字节摘录。只读取 S_Data 的四个固定原文件，不读账户表，不访问运行配置。

- `ZoneServer`: `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`
- `s_item.MYD`: `73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348`
- `s_ItemEffectiveData.MYD`: `8346dd0a0ccc05160bcb0092ec24ca567a6c8f7be819f460bbbe61534981b11a`
- `item.sct`: `57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323`

完整十行原字节、固定偏移、全部排除理由、10段机器码/反汇编及SHA在 `var/t683/ordinary-consumables-source.json`。MYD摘录依固定输入的一字节长度串表示，工具不是任意 MyISAM 解析器；基线变化必须失败，不能静默猜偏移。

角色使用路径：`80bd6a3..80bd721`核要求与公会bit7；`80bd77f`核时效；`80bd908/90d`的type2/target3到`80bdfe6`，核角色要求及死亡bit4；`80be619`的equip0避开持续效果，`80be8cc..80be92f`取类别5为空；`80be9eb..80bea9b`仅处理已证类别1属性列表。各项 flags 不完全相同，保留原值；本角色使用路径查询的bit4/7均0，不能据此推广交易、丢弃、存储限制。

`80bea57/63`按属性索引读取当前u16与无符号effect；`LimitWord@80904f0`饱和到65535；`SetAsyncSTS@809c720`中HP10到`809c800`夹maxHP(+0x6a)，MP11到`809c7e0`夹maxMP(+0x6c)。因此静态预测为 `min(maximum,65535,current+amount)`。`809c769..809c7d4`统一排 `BD 03 stat value:u16`，之后既有`80bdbd0..80bdbf5`扣源1，由实际85更新源槽。满属性依然扣1；MP=0可使用；不假造HP/MP或即时扣库存。

所有十项使用相同 `84 slot 03`；不扩宠物、时效、复活、回城、随机或同时多属性规则。原客户端delay0仍需要后续tick清理，当前仅单pending，不允许自动连发。隐藏服务端状态可能静默拒绝，超时只是不明，不能当“未消耗”。

## 可集成接口与最小UI方案

`gateway/consumable_profiles.py`：

- `consumable_profile(item)` / `consumable_profiles()` 返回独立副本，未知/非严格整数ID不推断。静态属性、配置、原delay、效果及既有3704证据级别分开。
- `ordinary_consumable(record,slot)` 要求完整严格八整数源记录、slot0..79、count1..999、option/option_level/duration/synergy/synergy_level全0，返回profile或None。
- `consumption_state(profile,player)` 要求主人存活HP/maxHP已知；本次相关HP/MP及上限为完整u16，MP0/满值合法。返回before/maximum/expected_after，**只作预览**。

`gateway/consumables.py` 新增 `StatItemUse(request_id,source,item,*,player)` 与 `stat_use_request(slot)`；原 `HpItemUse/hp_use_request` 完全保留旧入口兼容。

- `public()` 的kind是`use_stat`，含request_id/source_slot/item/profile_id/stat/stat_index/state_before/observed，所有返回值拷贝。`observed={source,stat,value}`。
- `observe(pocket,slot=None,full=False)`只接受当前源85的精确减1/末件清槽；另一种支持药品也不能替代源；同值源85不构成减量证明。`full=True`永久unconfirmed，68不能补旧ACK。
- `observe_stat(pocket,actor,index,value)`只接受角色3与本profile的10/11，严格u16实际值。HP不能确认MP，宠物属性不能确认主人。确认语义是“已消耗1件，HP/MP已同步”，不证明并发自然回复与本操作的精确因果；实际值可以与静态预测不同，不更改权威状态。
- 两证先后皆可；冲突及`finish('unconfirmed'|'conflict')`锁定，不因迟到证据翻成confirmed。调用方负责epoch、同ID去重、全资产锁、完整前像、写guard/RXfloor及恢复，无自动重发。

root 最小公共接线：正常背包选中支持源→显示名字、恢复HP/MP的静态加值/上限、消耗1和满值仍消耗→同一“使用1件”按钮；从网关当前capability/profile投影判断，UI不再用`item===3704`或名称猜类别。请求沿严格`epoch/request_id/source_slot/expected`，新 `/api/inventory/use-stat` 固定角色3/数量1，不能由浏览器指定任意目标或效果。旧`use-hp`保留3704兼容。

写锁内重新核源及相关属性/前像，在真实write guard成功后才累计实际85和BD；BC/68完整恢复不能当旧操作ACK。所有现有经济互斥、当前角色与其他资产守卫继续使用。operation/history文案按stat选择HP/MP，取消未发送选择零请求，发送后未知只恢复，不再84。适用集合是否当次已核由root部署层决定，纯profile本身不代表当前库已核。

## 最小验收与后续依赖

本批已执行：

- 原资源研究1次通过，517行目录/10同机制；没有消耗任何真实物品。
- 20项profile及旧HP纯意图合成测试通过，0.003s。
- 13项新普通意图合成测试通过，0.003s，含十物品/两序/1、3、999数量、错误actor/stat、源变化、单证、全快照不补ACK、未知锁定。
- 10项既有HP session合成回归通过，6.096s。未跑不相关完整经济回归。

复用 `docs/evidence/t011-hp-item-server-data.json`、`t013-hp-live.json`、`t013-hp-recovery.json`、`t013-hp-sql.json` 以及 FEATURES 的T398/T407既有正常证据，未重做3704消耗。

root后续一次有界只读核整族即可，禁止每ID拆重复研究：

```sql
SELECT item_idx,effective_type,effective_sub_type,effective_value
FROM S_Data.s_ItemEffectiveData
WHERE item_idx IN (3704,3705,8101,8127,8143,8144,8205,8344,8345,9391)
ORDER BY item_idx,effective_type,effective_sub_type,effective_value;
SELECT idx,type,maxCnt,require_level,require_type,require_value,equip_type,duration_type,restrict_type
FROM S_Data.s_item
WHERE idx IN (3704,3705,8101,8127,8143,8144,8205,8344,8345,9391)
ORDER BY idx;
```

必须核每ID整个effect集合恰一项，不能只WHERE effect_type1漏掉其他副作用。查询结果差异只关闭差异项，不猜新表。查询不能证明内存加载值，也不等于实服验收。root有自然可用MP药时选一代表实际84/MP BD/源85及普通保存；单证恢复复用共同基础并酌验一个新相关切点。新MP的真实消费/拒绝/恢复未做，不标完整。

技能下一批按已证机制推进：复用当前技能学习/分点profile与自疗目标3的协议，先盘有配置和原入口证据的同族条件；目标不同、范围/冷却共享、MP消耗或随机效果不同必须分别核证，不因物品stat11已支持就推断新技能。不会展开整个技能系统或阻塞当前物品/多人交付。

## 私有产物与安全清理

私有产物限定本树 `var/t683/`，manifest列出SHA/大小。root里程碑验收后先归档source JSON、专项日志与manifest，再清理已集成任务树/临时分支；不能丢失唯一var证据。当前没有子进程/实服会话/cache待清理。公共CURRENT/FEATURES/CONTRACTS由root统一更新。
