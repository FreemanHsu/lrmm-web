# T139 主人宠物公共接线独立复核

2026-12-07；最终结论：**PASS（本报告限定代码与离线范围）**。初审发现的 3 项问题已由 root 修复，最终冻结版本独立复验通过，详见末节；下文保留原失败复现与指纹。不是实服验收。初审只写本文件，之后 root 明确授权新增独立回归测试；全程未修改生产代码或总状态，未 commit。

## 范围与基线

- `/Users/jun/Repos/lrmm-web`，`codex/1707-complete-client`，HEAD `54ca64ec5907e8f9b9691648f8935f90f71c3827` + root 冻结的 T135 未提交集成。
- 已读 CURRENT、CONTRACTS（重点 T131/T133/T134/T136）、T135 及相关任务说明；审查 standalone/owner session/move plan/core baseline、三份浏览器生产文件和 owner 新增测试。
- 使用合成 transport、历史非认证 entry fixture、Node VM 生产 handler。没有网络、游戏连接、网关进程、SQL、凭据、浏览器或真实资产操作。未重复 root 正在跑的全量测试。
- 接口以源码为准：明确 `actors`；仅 `owner_roster_legacy_safe` 仍真的 entry 接受旧 targets/无代际 pet attack。动态 active 增删/替换后不可凭长度继续接受旧意图。

## 问题 1：已写移动在 await 后成员失效时丢失超时恢复（P1）

位置：`gateway/standalone.py:403`、`:444`–`:451`。

`send_motion_action` 写后返回时若 roster guard 已失效，只抛 ValueError。`send_move` 因而跳过其后的 `expire()` 注册。53 已取消被撤除宠物自己的等待，但其余成员的 pending 仍保留。假如这些成员缺 ACK，会无限等待；既无 5 秒恢复，又保持 ready。浏览器收到 HTTP 拒绝还会清本地 pending，与网关分歧。问题与写前 guard 拒绝不同：写前 ProtocolError 会进入现有重同步路径，现有测试覆盖了后者但漏了前者。

独立复现：复用 `OwnerMoveSessionTests.asyncSetUp` 的真实 bridge，替换 fake `send_guarded` 为先断言 guard、记录实际 payload，然后在返回前 `await b.on_packet(b'\x53\x02',20)`；调用 `move()`，不交付剩余 ACK。

实际输出：

```text
result: 会话或动作成员已变化，旧移动或攻击结果已丢弃
wire_count: 1 ready: True pending_slots: [0, 1] recovery_tasks: 0 aborted: False
next move: 等待上一条服务器确认
```

建议 root 在创建 pending 时确保其恢复定时器必达，或同会话写后成员失效时执行受完整上下文保护的恢复。不能重发 72，不能误把撤除作为 ACK；旧上下文不得关闭新连接。还需覆盖写后 53、active67 替换、所有成员已真实确认、换 zone 后返回等组合。

## 问题 2：owner 全量投影清除同代宠物的 6E 状态（P2）

位置：`web/gameplay-ui.js:52`，关联 `:76`–`:77`、`:262`/`:271`；`gateway/standalone.py` 6E 分支与 `gateway/owner_pet_session.py:_rows`。

现有 entity_state 会把本人宠物的 `status=1/hp=0` 写入 UI 宠物行。owner lifecycle 没有收纳 6E status，后续任意 owner_pets（甚至另一只宠物 BD 或口袋 91）全量替换 pets，移除同代行的 status；如果尚未收到该宠 HP 的 BD，旧 lifecycle HP 还会覆盖 0。渲染仅以 status===1 选择死亡动作，攻击列表又以 hp>0 筛选，因此 UI 能恢复错误的存活/跟随外观或重新把该宠列为攻击参与者。这是 T135 全量替换引入的新覆盖面；原来的宠物 BD 只原位更新对应数值，不删除 status。

独立生产 handler 复现：初始 active0/generation7/hp100；传 `entity_state {epoch:1,key:'0:22',status:1}`，确认 status1/hp0；再传 revision2、同 generation、原 hp100、没有增删 actor 的 owner_pets。实际得到：

```text
after owner roster: { hp: 100, status: undefined }
```

建议明确 6E 的同代状态来源与生命周期投影合并规则，或独立保存按 generation 绑定的运行状态；不能跨 53/8F 或 active67 换代继承旧状态，也不应把派生状态写成假 67。测试应覆盖状态→无关宠物/口袋更新、状态→本宠 BD、换代清除、后续权威状态恢复。这里只确认现有已支持的 6E handler 与新全量事件的确定覆盖结果，没有声称实服出现该包序。

## 问题 3：正常怪物状态更新被当作攻击目标换代（P2）

位置：`web/gameplay-ui.js:91`，关联 `web/world-player.js:98` 的 `upsertRemote`。

attack 捕获目标对象 e 后每次 await 检查 `world.entities[target]!==e`。但普通同怪物 entity 更新也会由 upsertRemote 直接替换对象；gateway 在怪物移动/伤害等常规路径发 entity。因此角色攻击 POST 等待期间收到同一怪物、同资源、仍存活的 HP 或位置更新，就会取消后续所有宠物攻击。它没有证明实体被移除或槽复用，原有正常“角色+宠物”操作因此出现偶发缺宠攻击。

独立生产 handler 复现：勾选宠物攻击、存在一个存活宠物；fake post 在第一次（角色）返回前把 `world.entities['4:27']` 替换为同样 kind/id/status、仅 hp100→99 的对象。实际输出：

```text
same monster HP update: 会话或目标已变化，后续攻击已取消 POST count: 1
```

建议为目标使用真实生命周期身份或同一实体普通更新保持对象身份；保留移除/复用/死亡/选中新目标/epoch/stream/操作代守卫。单纯删除检查会削弱复用隔离，应同时测试普通更新继续攻击与移除后同 key 重建取消攻击。

## 已通过的严格范围

独立执行：

```sh
PYTHONPATH=tests/unit:gateway python3 -m unittest test_owner_pet_dispatch test_owner_move_session test_owner_motion_delivery test_owner_pet_session test_owner_move_plan test_core_pickup -q
node tests/js/test_live_connection.js
node tests/js/test_owner_move_transport.js
node tests/js/test_owner_pet_presentation.js
```

97 项 Python 通过，3 个 JS 文件全部通过。额外三个问题复现为内联 Python/Node，只读取生产/测试模块，没有落盘新测试或改测试断言。

结合代码审查，当前未发现以下范围的新问题：

- 真 66 重建 entry 与 owner context；67 不提前释放 68/技能/REQUIRED/预期 active 的入图屏障；非 online 锁存后 owner 包不复活旧上下文。
- 53 从公开 active/motion 立即撤除，保留私有 retired；8E/8F 继承投影而不伪造 67；同代 BC/BD 不重建动作路线；pending 成员取消不计 ACK。
- CorePickup.from_lifecycle 只取占用基线；新宠证据仍只由原始完整 67 进入；自己的 87 独立必需；待确认期间未知容器变更使旧结果 unconfirmed 并恢复，无经济重发。
- 72 实际槽排序、空槽压缩、variant0 参与与 variant1 跳过；请求 actors 精确集合/代际；stop 复用计划；写锁前的成员代际拒绝。
- 延迟 update 捕获私有上下文、generation、motion_revision；撤除/复用/同代逆序不会重建旧 actor。浏览器原子验证 owner delta、清撤除者本地等待，按 serverSlot 映射稀疏 actor；宠物攻击 await 的 pet generation 检查确实拒绝替代宠物。

没有新增召唤/收回 API 或真实正常管理验收；无线代际的旧包若在槽复用后才首次收到，不能靠本地 generation 识别，仍是既定限制。

## 审查对象指纹

以下为初审问题复现后、root 修复前采集。限定五份生产 diff 命令 `git diff -- gateway/standalone.py gateway/owner_pet_session.py web/live-connection.js web/world-player.js web/gameplay-ui.js | shasum -a 256`：`9fb09991f7bd0e02ccbcc026dd643ca731dff028a9df5d0a4861e891ed9bb247`。未把 root 可变文档纳入该 diff 指纹。

|文件|SHA-256|
|---|---|
|gateway/standalone.py|c3828cf0707f236bd6f5f00c845112f5e4a873fba324621db651b7e1e577a191|
|gateway/owner_pet_session.py|92b824a3279b22fbd60385abcf0d17a9f851de881770ee164f89a1dec4be2925|
|gateway/owner_move_plan.py|12af4e70e3d33be890d42c5eca293f658c56c80bed954f00098ae63793decb2f|
|gateway/core_pickup.py|550a374a4cbc092154752c66cd6866774007d6f08e95203e0c82756ff5e367ec|
|web/live-connection.js|dd2cbb30afe6fc1f4475f01545c4c70d1096c162366eb925cbe0d810637a3bf0|
|web/world-player.js|4ca069c547550e7c8a13b0f0254c85610f806d620a4f88e54d0f036716f17b14|
|web/gameplay-ui.js|0b1e7c9448ab3646b920b301cba0480c33b2295f4f734d6f16b80971a77d2316|
|tests/unit/test_owner_pet_dispatch.py|1e55d256f875217af1363ed46aa1d15cec66d6c276537a3d8bfa103ee64cccb3|
|tests/unit/test_owner_move_session.py|083b7ed26ff7ed5d9387790e4a59af8b2a64d710e002277e59dd0bd12ae5a0aa|
|tests/unit/test_owner_motion_delivery.py|8a334dbfa86ffafea5eb3053102a89292854e4d7e4168f8d72beb690990ec6a4|
|tests/js/test_owner_pet_presentation.js|a6f6e7479cc0303566838cb61140246dd3be192d4cc7067cd803940fb0e84237|
|tests/js/test_owner_move_transport.js|8c5ccd4522823a14cd73dc562c1856032ca1c5f7901e0b3eee6cbe360f340909|

## 修复复核进行中

root 接受三项问题并修复，初审 SHA 和失败输出保留。追加授权仅写 `tests/unit/test_owner_pet_review_regressions.py` 与 `tests/js/test_owner_pet_review_regressions.js`：Python 2 项覆盖写后 53 必须恢复、本人 6E 死亡状态经过无关 91 全量投影仍保存；JS 覆盖同怪物普通更新继续宠物攻击，以及移除→同 key/resource 重建→重新选中仍取消旧循环。

初步修复后独立扩大执行上述 97 项所用模块加 `test_owner_pet_review_regressions test_pet_lifecycle test_pet_view`：**140 Python 通过**；原 3 JS 加独立 T139 JS 均通过。之后 root 新补的目标移除/用户重选递增操作 generation 也经 T139 JS 通过。等待 root 完成 T141 后最终冻结，再采最终指纹；此处不把尚未冻结的工作树写成最终 PASS。

## 最终冻结复核：PASS（代码与离线范围）

root 明确最终 freeze 后重新审查 6E adapter/dispatcher、T141 纯状态投影、移动写后恢复和攻击取消边界，并执行：

```sh
PYTHONPATH=tests/unit:gateway python3 -m unittest test_owner_pet_review_regressions test_owner_pet_dispatch test_owner_move_session test_owner_motion_delivery test_owner_pet_session test_owner_move_plan test_core_pickup test_pet_lifecycle test_pet_view test_pet_state_projection -q
node tests/js/test_live_connection.js
node tests/js/test_owner_move_transport.js
node tests/js/test_owner_pet_presentation.js
node tests/js/test_owner_pet_review_regressions.js
```

**153 Python 全部通过；4 个 JS 文件全部通过。** 另外内联独立重放了外国 owner 的 6E、截断 6E、非 online 后旧本人 6E，确认三者均不修改 owner pets/motion/lifecycle；非法长度明确拒绝。纯状态 T141 的 u8 严格值域、无 retired 归因、BC/BD 保留 status、完整新 67 清除派生状态等 13 项也纳入上述 153 项。

三项修复分别确认：

1. 写后 roster guard 失效且原完整上下文仍 ready 时，只中断捕获的 zone 并转重同步，pending 清除，不能无限留在线上，也不重发。旧上下文返回不触碰新会话。
2. 严格 11B 6E 在 owner identity 匹配后进入 adapter，再由 active 同代投影保存 status；死亡同步 stats[10]/hp 为 0。无关 owner 全量事件不再恢复旧 HP 或清状态，origin 不伪造。纯模型不接受 retired 状态源。
3. 普通同怪物 HP/位置更新不再因为对象替换中止攻击；当前死亡、身份资源变化、epoch/stream/操作代失效仍拒绝。当前目标移除与用户重选递增操作代；移除→同 key/resource 重建→重新选中不能复活旧循环。

此 PASS 只覆盖记录的源码审查、合成 transport/Node handler 和历史 entry 重放。没有浏览器或实服结论；T140 真实 Chrome 离线结果属于另一份报告。召唤/收回 API、管理操作、真实协议全时序、存档和无线代际旧包识别均未在本任务验收；后续生产变化需重新核对相应指纹与范围。

最终五文件限定 diff SHA-256：`bfda3818bdda7415a4cb3d53a032ad52b8f009bcc9fdf9f5321e91b56abd0157`。再加入 `gateway/pet_view.py gateway/pet_lifecycle.py` 的七文件限定 diff SHA-256：`1f59ef894a83bdfb0d1fca72c55bd2769e5d33b71c206740ee077b5527fd41fb`。HEAD 仍为 `54ca64ec5907e8f9b9691648f8935f90f71c3827`。

|最终变更/新增文件|SHA-256|
|---|---|
|gateway/standalone.py|750e214d84566f8833eaec0e7382da1092d17b77406d62cdd525620528e2e5c4|
|gateway/owner_pet_session.py|694db994c749208cb46edd125c16c0c5927d10e64cd56ed114d735823f840051|
|gateway/pet_view.py|e844fcfb4f5920910066bf0c16cf15721e5460befd715c630e9d27fc569ab3a8|
|gateway/pet_lifecycle.py|440c4550d652996c82c3256997cbd11bc48cd00b139fe4fa78a8f0cd089eb02e|
|web/gameplay-ui.js|7d3b3be38b1d210911b55c862cf4253396779ea27c46adaa617b7efb3717662b|
|tests/unit/test_owner_pet_review_regressions.py|92f1d6eaaa021a8a2611f905fa2ce25ae1062481fd37d91cbce7e5d4fc280a24|
|tests/js/test_owner_pet_review_regressions.js|8677ae5fe5cd20988dda728dbd8bcd2001f4fa30bc74697d3abecaad9cac22fe|
|tests/unit/test_pet_state_projection.py|200c17f9a55e1b22519c693adf9c707e81822a6419b6f0e7227c7953c31c9769|

owner_move_plan/core_pickup/live-connection/world-player 与初审表中的源码指纹相同。本 agent 的最终写入范围仅本报告和上述两份 T139 regression 测试文件。
