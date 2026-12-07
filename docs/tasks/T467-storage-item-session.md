# T467 仓库物品存取会话

2026-12-07，独立分支 `codex/t467-storage-item-session`，基线 `8ec5198`。仅新增 `gateway/storage_item_session.py`、`tests/unit/test_storage_item_session.py` 和本记录。复用 T460/T464/T465 的已核证据，不追加低风险静态研究；本交付不连接网络/API/SQL、不改进程/资源缓存或公共接线，不代表实服验收。

## root 接线接口

`StorageItemSession(StorageSession)` 覆盖 `init_storage_session/reset_storage_entry/invalidate_storage_phase/invalidate_storage_npc/check_storage_idle/observe_storage/observe_storage_operation`，新增 `async transfer_storage_item(obj)`、`observe_storage_pocket(body)`、`check_storage_item_continuity()`、`storage_operation_view()`、`storage_operations_view()`。活动经济对象是 `storage_item_pending`；唯一同域 busy 检查仍是 `check_storage_idle()`，host 的 `check_storage_shared_idle()` 只检查其他域，禁止反调仓库 idle。

root 将 `/api/storage/item` 路由至 `transfer_storage_item`，body 精确为 `{epoch,request_id,session_id,generation,revision,direction,source_slot,quantity,expected_source}`。direction 仅 deposit/withdraw，expected_source 是完整八字段含 slot 记录；拒绝 bool/缺字段/额外字段、超源数量及错代际。每 entry 最多 256 个经济 request ID，不淘汰；同完整 body 返回缓存，异意图拒绝。只读请求缓存独立沿用 T465。root snapshot 增加 `storage_operation=storage_operation_view()`、`storage_operations=storage_operations_view()`；进度和终态统一 SSE `storage_operation`，参数 `operation`。公开结果使用 T464.public 加 epoch/session_id/generation，完全副本隔离。本模块不改 world，包括不在 world 写收据字段。

每条实际85先由生产分发器严格解析并应用 world.inventory.pocket、递增 skill_rx_seq，再调用 `observe_storage_pocket(body)`，保留正文 mode 与 slot。完整68不是85证据，活动经济期间收到替代完整68时 root 必须显式失效并恢复。F8仍经 `observe_storage(body,t)`，只可由当前连接分发；经济发送下界在解析及可见仓库 state 更新之前拦截，旧序号的 malformed F8 也不影响活动操作。完整新66调用 reset，所有非online phase调用 invalidate，原NPC移除/替换调用 invalidate_storage_npc。host `set_phase` 须同步更新阶段并使生命周期失效。

`_storage_item_policy(item_id)` 默认 False，必须由 root 用可信原配置提供。准备及实际写锁 guard 均要求完整68（self.seen含0x68）、当前完整仓库目录和所有非空槽详情与摘要一致、原NPC/地图/服务资格、原范围16/真实位置证明、ready/online和同epoch/client/world/zone/entry。角色绑定参照 InventoryHistory：client.character.name必须等于非空world.player.name，slot为严格0..255，另带player.type；未知身份拒绝创建操作。

T464负责无时效源、目的无同ID、容量/空位及所有完整记录合法性。发送前保留完整双域前像；真实 `GameClient.send_guarded` 写锁内再次逐字段比较前像、资格/目标/身份/revision和其他域锁，然后重新建立 T464 模型，冻结当时skill_rx_seq。只发一次 `F7 npc 04 action(1/2) source_slot quantity:u16LE`，不发目标槽，不预测服务器空位，不改资产，不构造退款。

额外冻结严格u32的player.gold和完整inventory.equipment（物理0..14、完整record），在实际guard及每个F8/85经济观察前重验。root在每条生产包应用末尾调用 `check_storage_item_continuity()`，活动期间出现GP或装备变化立即conflict恢复，避免F8+85确认遗漏中间BE/装备变化；不比较player整对象，HP/MP/经验等无关定时更新不会误冲突。owner_pets稳定子集由root接入，不在本模块直接冻结含生命投影变化的整份宠物snapshot。

## 关闭、确认和恢复

T465本地 close 会 invalidate 可见StorageState并清详情，而且 closed 后不会reduce增量。T467在发送前深拷贝独立完整StorageState，只用于经济证据；F8 hook对该观察副本应用实际F8，85从已应用world读完整真实后像。故本地close只隐藏窗口，保留经济pending/共享锁/hook，不能开始新请求；迟到双方回执仍可确认原操作，且不重开或补写已关闭窗口。服务器F8/0C终结为unconfirmed并恢复，不冒充本地隐藏或成功。

两方向/两种回包顺序均由T464精确字段及数量守恒裁定。单边只发布进度；已知拒绝保留raw_result；单边之后拒绝、mode7或不相容实际增量冲突恢复。未知/畸形/未实际应用85或错误mode、3秒发送/结果超时、取消/断线/NPC失效保守unconfirmed，不重发。已完成双域结果赢过迟到发送错误。guard之外的旧timer/旧context不abort或修改新连接；正常重新入图快照不能倒填旧结果。

当前entry收据及最多256条终态历史只读展示。reset先封存pending，再按稳定角色身份保留同角色终态并加prior_session；切换角色或身份缺失清空历史。旧request body缓存不跨entry用于发送。历史是观察收据，不声称原协议事务ID、SQL serial、持久化或崩溃原子性。

## 离线验证与未验边界

`python3 -B -m unittest discover -s tests/unit -p 'test_storage*.py'`：86项PASS，其中T467新增14项。使用真实GameClient.send_guarded、生产codec/StorageState/T464和离线fake Connection；临时RUNTIME，既有configuration测试为mock，不进行真实远程查询。

新增验证涵盖两个方向/双方先后、精确请求、无world预测、关闭后完整迟回与锁、严格输入/完整68/全部详情/资格/同ID/时效/容量、实际写锁前全前像/原NPC/共享锁/角色变化、接收屏障及旧malformed包、已知拒绝/partial冲突/mode7、未知和未应用85、实际短时send timeout/取消/发送错误/成功赢过错误、单边与静默超时、旧epoch/client/world/zone/entry/timer隔离、同角色prior_session及跨角色清空、256ID和副本隔离。追加验证覆盖guard内GP/装备变化、F8或85最终确认前GP/装备变化、每包末连续性入口，以及HP/MP/经验变化不误判。

root继续接入现有地图玩家入口、可信原配置、实际移动反馈、真实存1/取1、关闭重开/重登以及单边断线恢复；本任务不重复已经可靠的原规则研究，不以此阶段交付为审批节点。

## 归档与里程碑清理

独有产物仅上述三个跟踪文件；没有只留在worktree var中的必要证据。提交后agent停写；root在最近合适里程碑验收和集成后，核对cherry-pick补丁等价或实际集成记录、确认无活动任务及未提交/独有成果，再统一清理本任务worktree与临时本地分支。保留活跃/待验收分支、用户分支、主集成分支和main，不改变推送授权。
