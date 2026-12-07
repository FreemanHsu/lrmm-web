# T278 · 宠物收回 API 与共享宠物操作锁

2026-12-07。共同基线 `e26664090d44b4b712b97d55ca353f1e9b73b173`；独立 checkout `/Users/jun/.codex/worktrees/t278-pet-recall-api/lrmm-web`，分支 `codex/t278-pet-recall-api`。有限后端实现交付 root 验收；没有 UI 或实服操作，完成后停写。

已读 CURRENT、CONTRACTS 末尾 T270/T278、T270/T273/T275 任务单与纯 PetRecall、PetSummonSession、OwnerPetSession、Standalone 和相邻测试。沿用 root 已验的纯收回字段比较及 0..3 开放槽契约，没有修改纯模块、资源配置、公共状态文档或其他 agent 文件。

## 接口与实现

`POST /api/pets/recall` 严格只收 `epoch/request_id/active_slot/expected_source`；active 槽 0..2，expected_source 必须完整匹配当前公开扁平行，JSON 深比较区分 bool/int/float。拒绝客户端目的槽或 expected_target；目的地由 PetRecall 根据当前 lifecycle 选首空口袋。支持宠物 variant 0/1、开放装备槽严格整数 0..3，不按宠物 HP 拒绝；角色仍须存活，完整入图屏障、会话归属、source generation、active motion generation 及全部共锁仍必需。

新增 `PetRecallSession(PetSummonSession)`，Standalone 仅换 import/base 并加一路由。复用 `pet_summon_pending/requests/last`、同一 256 请求 ID 空间、原 request_lock、`world.pet_operation` 和 SSE；没有可并发的第二把宠物业务锁或单独请求字典。同 ID 相同完整请求返回深拷贝收据不重发，跨召唤/收回同 ID 或任意意图改变拒绝。收据为 pure.public 加 status，kind 为 pet_recall。

原召唤的有界 send/drain/超时/取消及终态处理提取为 `_send_pet_summon(operation, selection_guard)`，召唤继续使用原 selection guard，成功语义不变。共用阻塞/请求 ID/恢复文案改为“宠物操作”。收回写前同步核对六坐标 epoch/client/world/zone/entry_generation/owner_context、角色/屏障/共锁、完整 source 和整个原 lifecycle snapshot；因此首空目的槽、此前所有占用记录以及隐藏占用→释放的 revision 都不能变化。再核 world rows 与生命周期一致。此全快照策略比只核 source/prefix 更保守，等待 writer 期间任何未观察生命周期变更均不发送。guard 到 Connection framing/writer.write 没有 await。

沿用 Standalone 的实际 OwnerPetSession apply 后观察钩子，转交每次 owner 生命周期变化的原 body 和真实 before/after PetLifecycle，而非只转发确认 opcode。收回额外保存上次已观察 snapshot；缺段直接 unconfirmed 并只恢复当前自有上下文。无法重放的 observer ValueError 同样保守处理。主人 6E 先落权威状态，再走原钩子的 unconfirmed 恢复；90 不归因收回拒绝。正常链只有实际 53→固定三 duration 的 8E→字段匹配的完整新 67 才 confirmed，源 BC/BD 保留最新投影；冲突保留服务器状态而不回滚。完整 68、phase/entry/reset/logout、旧上下文、迟到 drain/定时器沿用原锁存和恢复机制；任何不明情况不盲重发 8C，不跨 entry 补成功。

## 实际离线验证

命令在本 checkout 执行，解释器为主库 `/Users/jun/Repos/lrmm-web/.venv/bin/python -B`，`tests/unit/_paths.py` 根据本树文件定位 gateway/tools，未导入主库实现。测试复用既有合成 map/runtime 和历史 entry 屏障 fixture，宠物与控制字节均为明确合成；实际 Standalone.api_post/on_packet、OwnerPetSession、PetLifecycle、PetRecall、GameClient.send_guarded 和 Connection 写锁执行，仅 writer/drain/transport 为 mock。

最终定向命令：

```sh
PYTHONPATH=tests/unit /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest test_pet_recall_session test_pet_recall test_pet_summon_session test_pet_summon_review test_pet_summon test_open_pet_slots test_owner_pet_session test_pet_revive_session test_pet_revive_dispatch test_inventory_session test_inventory_transfer_session test_shop_integration test_shop_purchase_session test_starter_reward_session test_starter_reward_dispatch test_starter_reward_integration_review -q
```

**254 项通过，6.917 秒，无 skip**；其中新增收回 session 28 项，计数不重复。先前独立召唤 session 22 项通过，收回初轮 22 项通过；后续补入 6 个边界测试并扩大参数化后，以该最终 254 项结果为准。asyncio 的 >0.1 秒慢任务提示来自有界参数化和既有奖励测试，最终 unittest 为 OK。

新增覆盖：

- 四 count × variant 0/1 × HP 0/100，三个 active × 全部 20 个首空位置；精确 8C、完整 67 新 generation/origin 和 SSE 深拷贝。
- 严格字段/类型/完整 expected、未知 count/variant、满口袋/空源/retired、完整屏障和角色 alive；源来自实际 8F 转换、尚无新 67 顶层原文的合法投影。
- 来源同字节新 generation、目标占用、首空前缀更换/释放、错误目的槽、完整 67 的原始身份/count/duration 改变；53 缺失、8E 缺失、67 缺失、乱序/截断、重复 53、BC 和 retired BD 的最新属性。
- 当前 90 与无关宠物不拒绝/确认收回，6E/完整68、故意漏观察的占用→清空周期，以及无法重放证据保守恢复。
- 实际 Connection.lock 阻塞后 source/首空/prefix/revision/投影/actor generation/角色生命/ready/背包/复活/奖励及六坐标各自改变均零 write。
- 共享 pending、同 ID 同意图不重发、跨召唤收回不同意图拒绝、256 上限；并发 recall/summon/repeat 只有一个 write。反向背包/技能/移动/战斗/商店/NPC/复活/奖励门禁，并运行这些系统的现有定向回归。
- 缺段回复超时、写前超时零 write、写后 drain 异常/超时/取消；已 confirmed 后 drain 异常/取消不降级。六坐标 × drain 返回/异常/取消/定时器不污染或中断替换世界；断线/超时后的迟到包、终态后的权威更新、切图/新66/reset/logout 保持旧私有收据。

`git diff --check` 与改动 Python 的内存 compile 通过；未运行默认全套或 JS，交给 root 集成验收继续覆盖。

## 未验证边界

这是离线后端 API 集成，不是实际 HTTP/网络/8C 发送、真实 53→8E→67、静默拒绝/断线恢复、Windows 显示或保存重登验收。未读秘密、未执行 SQL/console/进程操作、未接触真实角色/宠物或重启网关；运行中的旧网关不会因此自动加载新代码。

协议没有收回事务 ID，confirmed 仅为当前上下文中严格的可观察后置条件，不证明永久宠物身份或数据库保存。全套默认资源/配置回归、正式 UI、实服及持久化仍未验；本分支不开放增槽、穿戴、复活消费或任何额外宠物动作。
