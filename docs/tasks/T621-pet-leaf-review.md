# T621 · T618 宠物自然357驱动有限独立复核

复核结论：固定 `e0a0ecb` **有一个确定的执行阻断，不应直接实跑**。它不否定已验生产规则；问题是 T616→T618 驱动交接混淆历史正常关闭与全新网关状态。已立即告知 root，root 已另派原 T618 修正。本文只评价该固定版本，不替代 root 对修正版、真实输入、加载源码和实服原包的最终核验。没有取得真实357，合成反例绝非成功采集证据。

## 范围与操作边界

- 只读 `/Users/jun/.codex/worktrees/t618/lrmm-web` 的 `e0a0ecb`（任务自身 `5d063f5/e0a0ecb`，依赖 merge `81e9d7f` 含 `596dc22`）。检查 T618 driver/unit/task 及其实际继承的 T613 helper、直接相邻生产 UI/宠物投影接口。
- 另读 T616 最新任务树 `3ddab20` 的任务与 driver 交接字段、T615 消费接口，以及主树 CURRENT/CONTRACTS 相关约束。未扩大到整个项目或重新研究原版字节。
- 无网络、API、浏览器、配置、服务进程或共享缓存操作；未执行 driver main/preflight/实跑，也未重跑整个回归。只做一次 `python3 -B` 的纯函数合成反例，socket 与 subprocess 均 mock。只新增本文，不提交 Git。

## 阻断 B1：正常关闭 terminal 被当成 fresh gateway

具体链路（行号属于固定被审版本）：

1. T616 `tests/browser/test_pet_combat_preparation_live.py:418–435,462–486` 必须经过一次 resync，随后正常关闭；其 `offline_state` 保留真实 retry（至少1）及非空 `transport.last_close`，`close_identity` 绑定实际 attempt/public/retry。
2. T618 `tests/browser/test_pet_leaf_collection_live.py:275–276,298–305` 正确核该旧 terminal，却又直接把它设为执行起点的 `args.offline_state`；`before_epoch` 必须等于该 terminal epoch，lease 的 offline SHA 也必须绑定它。
3. T618 `:468` 调 `q.offline(s,before_epoch)`；继承 T613 `tests/browser/test_natural_leaf_live.py:698` 的 LOGIN guard 还会重复同一调用。T613 `:65–76` 的默认参数要求 `retry=0` 且 `last_close=None`，与真实 T616 正常关闭互斥。
4. T613 Run 初始化 `:420` 把 retry 固定为0，guard `:697` 也要求当前 retry 等于该值；不能只删除 normal 中一次检查来解决。保留同一 gateway 的旧关闭或重启 fresh gateway，必须选定并贯通 source/input/lease/guard/auth 边界。

离线反例可复现（工作目录为被审 T618 树；不运行 main）：加载 `tests/unit/test_pet_leaf_collection_live_driver.py` 得到 `f`，调用 `r,t,p,a=f.prepared_input()`；将 `r['steps'][0]['state']['retry']`、`r['close_identity']['retry']`、`t['retry']` 都置1。mock `f.d.q.subprocess.check_output` 为 `'{"status":"ok","path":[{"x":50,"y":50}]}'`，mock `socket.socket` 为抛错。`f.d.preparation_reference(r,t,p,**a)` 接受；随后 `f.d.q.offline(t,t['epoch'])` 抛 `Exact offline state required`。仅对传入 offline 的副本将 retry 置0，再抛 `Fresh gateway must not inherit previous connection close`。实际执行输出完全符合以上两项。

原23专项为何漏过：`prepared_input()` 的 terminal 是 retry0，但仍有 last_close；normal 流程测试 `:283–303` 把 `q.offline` 和入口/UI操作 mock 掉，未从正常 LOGIN guard 走真实交接形状。这不是生产服务失败，不能通过修改真实历史 terminal 来让测试通过。

root 已决定的修复方向：保持 preparation terminal 的真实旧关闭；新增独立 fresh offline-state/SHA，同 epoch、retry0、last_close=None，lease 绑定 fresh，preflight/normal/guard 使用一致起点。本文没有检查或验收后续实现。

## 其它有限核对结果

| 项目 | 固定版本检查结果与边界 |
| --- | --- |
| 仅 actor0/current generation | T618 `expected_post:201–202` 从当前 active0 生成 actor0+generation，完整准备布局只含 active0 与 pocket1..5；`fight:416–423` 正常取消主人、选中宠物并点击攻击。生产 `web/gameplay-ui.js:111–125` 正常回调按当前宠物生成同 body，并在发送前后核目标 entry 与宠物 generation。T618 `inspect:354` 拒绝任何非0攻击事件，Budget只允许唯一攻击。未发现残留 actor3 请求路径。 |
| 双成员移动 | T618 `walk:375–409` 正常 `live.move([ownerTarget,petTarget])`；生产 `web/live-connection.js:203–220` 按 slots/current motion generation 构建 actors。guard 核规划前后完整 latest/collision 未变。owner75 由原 `movement` 核，pet76 单独核 generation、target、request_id、received_ms、motion_revision 与118计数；宠物不要求不存在的 owner position flags。NAV只提供规划/时间估计，不冒充75/76。 |
| T613 仅主人假设 | `assets` 仅在私有核算副本中投影 owner-only latest，并将已绑定 pet damage 映射给旧角色成长核算器；原 SSE/report 不改。`combat_paths` 加入实际 pet native双起点路径；`saved_path(owner_only(s))` 只检查主人最终路径。召回后只剩 owner，再复用单成员 pickup/walk/recovery，符合其前置条件。未再发现确定的仅主人假设阻断。 |
| 动态 T616输入 | `preparation_reference:266–286` 要求真实成功/source_verified/根审SHA+commit、唯一完整 before_normal_close、全六宠布局、无357、任务2=1、健康角色、精确 terminal与close。不是读取旧PIN当当前前像。`preflight:289–305` 动态SHA与源码摘要绑定已在，但 B1 使真实执行起点不成立。 |
| 成长与完整 PetView | `pet_ledger:155–165` 以 entry事件floor/初始roster revision 为基线，逐个当前 owner_pets 核连续 revision、严格递增实际sequence及opcode/time元数据；`apply_pet_event:92–152` 只开放对应完整投影变换，保留 generation/origin，非目标宠保持全等。B6/B8 decimal-u64、level/stats和provenance路径与 T619接口匹配；成长要求前置宠物正伤害/死亡。元数据并非原body，仍需root核真实原包；传入 `wire` 未被消费，不能声称已独立核原packet内容。 |
| 召回与六口袋 | `recall:443–463` 正常UI选择active0，完整 expected_source/current receipt、唯一8C/53/8E/67计数及SSE；ledger要求53移除→8E转换→完整67，并调用生产 `_record_matches`。最终必须六pocket无active；未证召回走partial/cleanup，绝不重复经济操作。转换字段豁免沿既有生产模型，不把旧origin当成长后的完整当前记录。 |
| 自然357与拾取双证 | 宠物正伤害、唯一目标死亡、新70在2秒/2格且无其它死亡/竞争伤害，仍只是观察关联，没有协议owner标签。恢复后重新匹配当前70/new generation并清旧选择。继承 `receipt:254–270` 要求精确当前confirmed收据、完整库存唯一增量、本人87、85/SSE及唯一81；随机未出leaf保留partial，未实际取得357。 |
| 未知结果、恢复、关闭 | Budget在转发前消耗，未知不重发；召回失败不继续pickup/resync。唯一恢复发生于pickup前，fresh68不补旧收据；`close_normal` 核当前own identity与完整close，cleanup遇换owner/retry/epoch不接管，已消费logout不重发。自动宠物经济恢复若改变owner边界仍交root，不冒称已关闭。上述是代码边界核对，未运行真实恢复/关闭。 |

## T615 交接与测试证据限度

T618 成功输出的 `terminal_state`、`before_normal_close`、`close_identity`、完整六口袋/任务2=1、`source_hashes_stable`、`protected_assets_verified` 和 pickup结构可供后续消费；**T615被读任务树** `tests/browser/test_quest2_return_submit_live.py:297` 仍仅接受 `tool=='T613'`，但root已确认主树 `abec934` 已集成接受 `('T613','T618')` 的适配，原任务树保留交付历史，**不是当前未处理阻断**。本次未独立复核该主树补丁。实际执行输入仍必须来自未来真实、根审通过的357采集，不能仅凭六口袋形状相容称返程链已验收。

23专项中成长/召回真实生产纯模型重放有价值，双75/76缺包反例也覆盖重要边界；但 normal 两支大量 mock entry/inspect/recall/recovery/close，`fight` mock click，`walk` mock page.evaluate/导航，未覆盖实际正常UI回调→guard→真实交接全路径。此次只补充了B1的有限counterexample，没有重跑或升级原23项证据等级。后续修正只需针对新的独立fresh输入及正常LOGIN guard补必要回归，复用原可靠证据；不要重启既有区域研究或全项目审核。

本文是可归档的唯一新增产物，无私有var材料。修正与真实里程碑最终验收由root负责；任务树/临时分支清理仍按已授权里程碑规则执行，当前有限复核未删除任何资源。
