# T287 · 有限宠物口袋整只移动与交换纯确认器

2026-12-07。root 分派基线 `11fd96f`；共享主树中仅写授权独占新文件。已读 README、ARCHITECTURE、CONTRACTS 宠物段、pet-summon-storage、T103/T206/T270/T278/T285，以及真实 lifecycle/view/recall/summon 与相邻测试；检查所在祖先与独占目录未找到适用 AGENTS。未操作 Git、实服、HTTP、SQL、console、进程、凭据、共享缓存或旧项目写入。

交付 `gateway/pet_pocket_move.py`、`tests/unit/test_pet_pocket_move.py`、`tools/research_pet_pocket_move.py`、`tests/fixtures/t287-pet-pocket-move/` 和本任务单。公共 lifecycle/session/web 无变化；root 后续独立负责 API/共享锁/UI，当前纯交付不表示入口已接入或实服可用。

## 已协调接口与支持域

`PetPocketMove(request_id, source_slot, target_slot, actual_lifecycle)` 捕获原源/目标完整 record、generation、epoch 和整个初始 lifecycle snapshot。payload 是只读 `bytes([0x83,1,source,target])`，没有 count。`public()` 深拷贝：

```text
{kind:'pet_pocket_move', request_id, source_slot, target_slot,
 source_generation, target_generation:null|int, epoch}
```

两个 slot 都是严格 int 0..19，禁止同槽；源必须存在，无任意 retired。双方若存在，必须是实际 PetLifecycle 中 provenance=packet、revision=0、stats_current=true 的完整 67 投影，origin/current 地址一致且 storage=1；variant 0/1、开放装备槽 0..3，不要求宠物 HP>0。交换无需空格，满 20 槽允许。A4/8E/BC/BD/6E 派生来源明确拒绝，不把旧 origin 当当前值；后续完整新 67 可重新建立支持的源。构造不修改资产、不生成假 67。

占用交换的两只宠物必须在 `record[2:92] + record[100:104] + record[108:110] + record[114:116]` 中至少有一个区别。**仅槽不同，或仅自身时效 record92..99 / 三装备duration104..107、110..113、116..119 不同的交换拒绝构造**，避免把失败枚举刷新当交换成功。装备时效更新所有来源没有完整闭合，因此同样不拿它作区分量；完整成功比较仍保留全部118B。resource、名字、raw_hash 和 generation 都不充当永久 serial；67 本身没有内部 serial。

`observe(body,before,after,epoch,sequence)` 只接受真实 PetLifecycle 前后版本，使用 supplied body 在 before 的独立浅副本上精确回放，须整个结果等于 after。非法新鲜输入 ValueError 且不累计；旧 epoch/sequence 在解析前忽略。每个生命周期变化必须观察，`pre != 上次完整post` 直接 conflict，即便中间占用/清空恢复到同样槽表。接收序号可跳过其他协议；允许已观察的不相关宠物事件穿插。

正常证据严格有序：

- 空目标：源 `91 source` → 目标完整 `67(storage1,target,旧源)`。
- 占用目标：源完整 `67(storage1,source,旧目标)` → 目标完整 `67(storage1,target,旧源)`。

每份新 67 的 **全部 118 个非地址字节**必须等于对应捕获的完整原 record[2:120]，包含原名字字节、variant、未知域、budget、stats、synergy、装备槽/item/三duration、宠物自身 duration/time。没有猜时间、允许误差、字段归一化或排除变化字节。新 generation/origin 完全由实际 lifecycle 的收到67生成，原预像仍保留。两槽顺序/内容/代际、任何相关 A4/8F 等变化或同字节新代替换冲突都锁存 conflict。单独 91、单独 67、源消失、同 resource、全量快照均不能 confirmed。

返回仅 None/confirmed/conflict；没有可归因的拒绝 ACK，因此不返回 rejected。`finish_unconfirmed()` 锁存断线/超时/写不明，没有重发、撤销、补偿、重登倒填或本地资产回滚。终态后迟到权威包仍可由上层照常归约，但不能覆盖旧意图结果。

## 原字节与控制流依据

四源为 T103 固定路径，完整 SHA 已复核：

|源|SHA256|
|---|---|
|原客户端 EXE|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|客户端既有反汇编|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
|原 ZoneServer ELF 副本|`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`|
|服务端既有反汇编|`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`|

路径由只读 `research_inventory.py` 固定为 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`、`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`、`/private/tmp/lrmm-growth.eTFN7n/ZoneServer` 及同目录 `ZoneServer.asm`。不读取当前运行服务或配置，不声称临时副本永远可用。

|地址范围或调用|本轮有限复核|
|---|---|
|C 0048b529..0048b53e|目标<20；source==target直接退出。|
|C 0048b5b4..0048b5fb、0048c915..0048c933|依次 AddByte(83)、AddByte(1)、源字节、目标字节，然后发送；没有物品数量。|
|Z 080dc57a..080dc5a4、080dc5f0..080dc61d|提取三个u8；type1只调用 MoveMyPocketHench(source,target)，type0才另读物品count。|
|Z 080a994c..080a997a|两槽≤19；越域静默返回。|
|Z 080a9994..080a9a56|源不存在走刷新枚举；存在后检查 hero+1aed7 和 hero+b8，两者非0也走枚举；没有variant1拒绝。|
|Z 080a9adf..080a9b23|空目标 memcpy完整0x4ac，清源occupied，更新目标slot。|
|Z 080a9d7e..080a9e09|非空目标经临时0x4ac三次memcpy整只交换，分别更新两slot。|
|Z 080a9b86..080a9bb4|先 SendRefreshPocketHench(source)，再 target。|
|Z 0809d4a0..0809d535|占用槽 MakeMyInfoPacket 完整67；空槽91加slot。|
|Z 080a9bb5..080a9d7d|失败分支检查active0/1/2并输出存在者，随后遍历20口袋输出存在者；不是必发固定23条，也没有失败枚举专属事务ID。|
|Z 080a9a74..080a9ab8、080a9e0a..080a9eaa|按 resource 表`resource*0x98+0x825d012`是否2处理移动前 CheckDurationToType，移动后 AddHenchDuration；不是record30 variant。|
|Z 08094710..080947e0|自身时效按类型/状态分支更新H+54、H+58；不是可直接复制旧time并认为永远不变的证据。|
|Z 08095609..080957bf|完整67序列化还可能重算record92..99；装备字段从当前结构序列化。|

上述14个窗口的原始hex、精确起止VA与窗口SHA保存在 machine-evidence.json。CheckDuration 两路径与序列化足以确认“时间可能变化”，但本任务未解析当前resource表，没有建立完整时效类型/服务器时钟映射，也未展开 AddHenchDuration 的全部系统作用。因此支持域是**严格不变的实际可见后态**，不承诺每只宠物移动都会得到可确认字节。时效或装备变化会使合法服务器操作也保守 conflict；这不是宣称服务器拒绝了动作。记录中0、0xffffffff也不据此推断永久或到期。

失败枚举可使同字节原67产生新generation。空目标正常首证91而失败枚举只刷新存在者；占用交换若可区分，失败枚举的原source不能匹配旧target。两点加有序双槽、原代锁定、完整回放与连续生命周期观察，防止本任务已知失败分支误确认。同字节/仅时效不同的双宠归因、跨上下文旧包、真正事务ID与永久身份仍不能由此恢复。

## 实际离线验证

```sh
python3 -B tools/research_pet_pocket_move.py --verify-sources
PYTHONPATH=tests/unit .venv/bin/python -B -m unittest test_pet_pocket_move test_pet_lifecycle test_pet_recall test_pet_summon test_open_pet_slots -q
```

最终结果：**四原源完整SHA与14个机器码窗口通过；定向及相邻114项通过，无skip**。T287新增24个unittest方法，内部含全部380有序不同槽对的移动与380交换、满包variant0/1×count0..3×HP0/100、全118非地址字节变异；其他覆盖：严格类型、空源/同槽/retired、derived与未知profile、两槽不可区分及仅自身/装备时效不同、从完整3+20基线重发的失败枚举、单证/乱序/重复、无关事件和seq跳号、隐藏生命周期周期、真实before/after精确回放、模型/包/metadata原子拒绝、终态锁存、断线/超时/迟到。测试字节全部明确合成，无游戏连接或请求执行。三Python文件内存compile及授权文件行尾空白检查通过；未执行Git。root审查后交付停写。

未验证真实83、实际正常/拒绝/中断响应、Windows原UI、server当前resource时效配置、保存/重登、源预像以外的永久身份。后续session须核完整entry、expected双方完整行、ready/角色状态/全部共享资产锁及epoch/client/world/zone/entry_generation/owner_context，写前再次核全snapshot；纯对象不负责传输身份。更宽支持派生投影或时效分支应另做依据，不删除严格比较来凑成功。

root有限验收：独立四源SHA/14机器窗口验证、24新测试通过。审查指出仅装备时效不同也不应作交换区分，agent已排除全部三组duration并补回归；正常确认仍118B全等。源current投影限制、失败枚举与连续生命周期回放已读实际代码，接受纯模块有限域，无实服83或保存证明。
