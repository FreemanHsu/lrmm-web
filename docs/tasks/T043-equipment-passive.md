# T043 装备与角色属性被动更新

2026-12-06；基线 `fe51664d122b35da3218701ea823dbc9c11d8f5f`，共享工作树含既有未提交 T037 codec、entry sex/record91 与图标改动。有限实现与离线验证完成，**仅待主 agent 验收，未提交**。

本任务只改 `gateway/standalone.py` 的 import、非认证 capture 白名单、on_packet 的装备和 BC 段，新增 `tests/unit/test_equipment_session.py` 与本文。未改 movement/proof/send/API、其它资产意图、entry、codec 或前端。已读 CURRENT、CONTRACTS、T035 研究、T037 和 T041。未联网、登录、操作角色/控制台/运行中 Probe、访问运行进程、重启或发出真实请求；主 agent 保持唯一实服操作权。

## 已实现的被动行为

- 8A/8B 先经 T037 `equipment_event` 完整严格解析，成功后才写状态。own 用裸 u16 actor 精确比较 player.entity_id，替换/删除相应 equipment 槽，同时更新同包 appearance；pocket、装备意图、属性均不由装备事件推导。
- 已存在的 `entities['3:<actor>']` 且 kind==3 才更新远端 `equipment_observed` 与 appearance。此表仅是局部观察，不表示15槽完整。保留现有 cell/target/deadline 等运动数据，不创建未知人物，不截 actor 高位或套 packed 身份公式。既有6D移除和6A/B/C替换自然清除旧观察。
- unknown actor 与 world=None 仅发 `equipment_ignored` 脱敏元数据 `{opcode,reason,received_ms}`；reason 为 unknown_actor/no_world，不附物品/原包。没有缓存等待未来同ID重现。允许捕获非认证8A/8B，未新增认证或请求 opcode。
- reason2、未知reason及重复8B都按权威删除处理，reason原样保留；不回袋、不构造85、不报告穿脱成功、不调用88/89。8A/8B不能满足68或pet完整屏障，也不能使ready为真。
- BC03 精确33B，完整解析14个u16 stats、free_points、budget、hp/max_hp之后一次更新player，再更新已有 latest[0].budget；发完整 player_stats 并保留既有 speed、两条 vitals 与 observe_item_hp 路径。同值BC也照收。BC缺kind或kind3的截断/尾部抛ValueError，沿既有run_session失败关闭恢复；其它kind仍保持未支持、未解释、未写状态。world=None不会建状态。

## 与主 agent 确认的事件接口

T041原文是设计建议，本轮双方消息确认实际字段使用 scope=remote 和 key（替代其 visible_player/entity_key）：

```text
equipment_delta = {
  type, id, epoch, bridge_ms, received_ms,
  scope: "own" | "remote", key: null | "3:<actor>",
  opcode, actor, slot, item: record12+slot | null, appearance, reason
}
player_stats = {
  type, id, epoch, bridge_ms, received_ms, actor_kind: 3,
  stats: [14*u16], free_points: u16, budget: u8, hp, max_hp
}
```

id/epoch/bridge_ms由既有emit生成；item和stats对事件深拷贝，后续世界修改不会污染已排队事件。8A reason=None；8B reason为原始u8。前端的白名单、精确epoch门禁、只读投影与自身外观重选由主 agent 集成，不属于本文件交付。

## BC03 双端布局复核

本轮只读本地原始 EXE/ELF 与反汇编，哈希与 T035 固定源一致。客户端跳转表 `00415024[0xbc]` =96，`00414e3c[96]` → `00414cc2` → `00403180`。kind3分支 `004031b6..004031e2` 顺序读取 struct(0x1c)、word写`00891a82`、byte传角色速度函数。服务端 `XHERO::SendRefreshSTS` 的 `0809de5d..0809dec6` 顺序 AddByte(BC)、AddByte(3)、AddStruct(0x1c)、AddWord(hero+0xb6)、AddByte(hero+0x1aed9)。故偏移来自双端读写链：stats=`[2:30]`、free_points=`[30:32]`、budget=`[32]`，不是从长度猜测。HP保留既有stats[10]/[12]，对应服务器hero+0x66/+0x6a。

本轮读取字节锚点：

```text
client 004031b6 (49B)
3c0375316a1c68541a89008bcfe898e504008bcfe811e504008bcf66a3821a8900e8e4e40400b97017890050e889540100
server 0809de5d (110B)
c7442404bc000000c70424c0092508e85fe90200c744240403000000c70424c0092508e84be9020089742404c74424081c000000c70424c0092508e813f502000fb783b6000000c70424c009250889442404e8acf502000fb683d9ae0100c70424c009250889442404e805e90200
```

未扩大为所有BC种类、全部装备业务或属性语义审计；没有新的真实BC/8A/8B网络样本。

## 装备被动离线集成验证

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests/unit -p test_equipment_session.py -v
```

最后一次 **15 tests / OK**。初始66来自 transition-entry-fixture，68来自 gameplay-fixture；所有8A/8B/BC、远端人物entry都明确为synthetic，测试以临时目录隔离日志和capture，无网络或凭据。覆盖own完整记录/appearance、局部remote/运动保持、unknown/错误kind/高位裸actor、删除后迟到及ID复用、reason2无85不回袋、reason255、重复、slot0/14、BC完整字段/同值/HP观察器/速度/事件深拷贝、已支持结构每个非空截断/尾部/slot15失败无半写、85/BC/8A两种顺序及单侧丢失、68覆盖、world=None、新epoch、真实run_session旧client回调保护、pre68增量不能完成入图、capture白名单。每个测试结束都断言send列表为空，尤其无88/89。

空正文仍由既有GameClient丢弃；本任务没有调整通用on_packet入口。原协议装备包不带epoch，因此只能依赖既有client/换代边界；不声称识别同socket上的未知旧世界包。

## 相关现有回归验证

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit .venv/bin/python -m unittest test_equipment test_equipment_session test_hp_session test_inventory_session test_pet_entry_session test_standalone -v
```

**53 tests / OK，9.262s**（当时新集成为14项；随后仅增一项world=None/pre68断言并重跑15项通过，生产代码未再变）。覆盖T037 codec及既有药水、背包、pet屏障、standalone会话/移动回归。`git diff --check`通过。没有把相关回归称为全套测试；未运行浏览器、前端或实服验收。

## 交付指纹与未验范围

```text
gateway/standalone.py e396cb950bb0b2c9b0c643b4a3ebdc20a0fb50b22e523d1eeb563fa6d91ac228
tests/unit/test_equipment_session.py 10ba8b8c2e019266c92e54186fe0f82cda59cada0857e8f00726b71db4c195c7
tests/fixtures/transition-entry-fixture.json 9b192ebc74e1170fdf9e6636de2db47b38c0617c94200c9655f16c80904ac919
tests/fixtures/gameplay-fixture.json 94d789eb788b79cbea5ba6de00cd8f3bc27fb8b8255f5babdd0403bb85c2217f
MixMaster.exe 666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a
ZoneServer 5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb
client-disassembly.txt baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e
ZoneServer.asm dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea
```

真实穿脱、真实时效移除、业务拒绝、持久化、完整远端人物外观及Windows画面对照仍待专门授权验证。本任务不开放穿脱按钮/API，不提供装备操作许可；历史11件重要装备未操作。源码被动支持不代表实服已部署或运行Probe加载了此改动。

## 主agent整合复核
已读审on_packet/codec全部差异及15集成用例，前端equipment_delta/player_stats严格epoch路由、own/remote投影、expiry不回袋、完整属性、avatar/effect重选已接入。主agent默认229Python+全部JS通过；T046离线Chrome从live.sync/live.event至真实liveEvent/UI/renderer的整条分支通过，API0/JS异常0，实际Image迟到不改图或状态文字；查看测试和报告并检查装备格截图。此为合成事件的浏览器集成，非真实SSE/EventSource网络采样，更不是穿脱/时效实服验收。
