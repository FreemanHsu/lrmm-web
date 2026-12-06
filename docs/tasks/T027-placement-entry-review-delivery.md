# T027 有限独立复核交付

日期：2026-12-06。基线 `1a3c727b8b6520becd77a2d943f6bf9a4777b1ad` 加共享工作树。只读审查、离线复现；本任务只写本交付。两项确认的 P1 均已及时报告，由主 agent 修复，随后独立复验关闭。当前指定范围没有剩余已确认问题；不代表整体客户端或实服验收完成。

## 审查范围

已读 `docs/CURRENT.md`、`docs/CONTRACTS.md`、任务文件和 `npc-approach-block.md`、`core-entry-barrier.md`、`npc-text-format.md` 三份研究；检查 `gateway/standalone.py`、`navigation_blocks.py`、`pet_snapshot.py`、`entry.py`、`npc.py` 及必要的既有 client/dialogs 调用；检查 `web/navigation.js`、`world-player.js`、`npc-ui.js`、`live-connection.js`、相关 UI/测试差异。

## P1：新增阻挡时在途预测无法接受小距离纠正 — 已关闭

修复前：从 `(133,87)` 规划到 `(132,88)` 并执行一 tick 后，加入 NPC 中心 `(133,89)` 的阻挡。权威消息将 cell/target 均纠正到原点，但 `plan()` 仍从已经阻挡的在途 segment 目的地寻路，失败时保留旧 route/target。运行 100 tick 后角色到达不可走的 `(132,88)`，以后任何 `findNative` 均因起点阻挡而失败。既有测试仅覆盖未开始的边。

主 agent 修改 `Simulation.applyUpdate`：若当前预测 cell 或 segment 已被阻挡，而消息中的权威 cell 可走，即使偏差不超过八格也清理旧预测并从权威位置重建；普通偏差规则保留。新增回归通过。独立额外覆盖主人/宠物 × 纠正在边完成前/后四组合，均回到权威原点且可重新规划到自由格 `(132,87)`。

## P1：66 之前的孤立 68 污染 seen 并提前发送 69 — 已关闭

修复前：新桥接实例先收到 `68 00 00`，当时无 world，仅将 opcode 加入 seen。随后收到有效66及4a/46/44/ce、没有当前入图67/68且管理服出战列表为空，会产生 `ready=True`、`pets_snapshot_complete=False`、发送 `69` 的错误组合。这是基线 seen 行为遗留在新屏障集成中的缺口。

主 agent 在66开始时设置 `seen={0x66}`，并使全局就绪额外依赖 `pet_snapshot.complete`。新增集成回归通过。独立以孤立68，以及孤立68/4a/46/44/ce两种前缀重放：当前66后缺68均保持未就绪且零发送；补当前合法空68才完整并恰好发送一次69。

## 离线验证

- `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_npc*.py'`：35项通过。
- 同命令分别运行 `test_pet_snapshot.py`、`test_pet_entry_session.py`：12项、4项通过。
- `node tests/js/test_npc_blocks.js`、`test_npc_ui.js`、`test_live_connection.js`：全部通过。
- 以上两项缺陷均用独立内存脚本先复现，再复验修复；没有修改测试文件。

静态及现有测试确认：NPC九格mask7覆盖三个通道，重复/重叠保持幂等，静态flags不污染，可见性移除不撤销放置阻挡，新入图重建占位；严格GB18030有效性逐项保留，合法文本仅作纯文本换行投影，非法编码字面回退，原项ID/原始字符串及权限检查保留；67完整record/槽范围校验、合法68后完成与全局ready分离。

最终复验核心文件 SHA256：

| 文件 | SHA256 |
|---|---|
| gateway/standalone.py | `da308a0f643b7011c3cbad8462aa11a0eb9ee3a80e38c0bae8896c78a3642125` |
| web/navigation.js | `c9449344ffca4a3ec03312a57787143d8fc44cc0cc12597f8753f9c05468706a` |
| gateway/navigation_blocks.py | `7150539d23802ffe238430e46bc23331be24bec67eee79d323ee4914d628d9b6` |
| gateway/pet_snapshot.py | `52729815508c0db783c58859d7996a1fff9d9817c708832f356681ef04e1c6aa` |
| gateway/entry.py | `a23bbea812b0f528c6090fa79b66349795ecd2a20b25fd79dffb3a3a92d7ff49` |
| gateway/npc.py | `a78a94dfd1ccc5fece3f6e3f14320f383ff60205f3072e56106bc394d95d6e32` |
| web/world-player.js | `57e1a1f6b97db68066d2eed1e26b60d73988d491b3c0aa3e65a1357d7b460d6a` |
| web/npc-ui.js | `3a89903b6732ecf9f554d8b2d26c378af75fe3a73cc0e8f0087f23927f0e0102` |
| web/live-connection.js | `ac47782060ac9c319b6a63fc735aecbde50c81fa7995797d9b3fae5a17bbcccc` |

未进行网络、游戏、控制台、服务/进程操作、缓存生成、提交或浏览器验证。没有重做机器码来源认证；证据依据限定为指定研究与现有归档。未扩展到未知NPC搬迁/重载生命周期、完整宠物操作或全客户端审计；完整测试套件及实服验收由主 agent 负责。
