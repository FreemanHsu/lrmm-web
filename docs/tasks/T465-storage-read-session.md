# T465 仓库只读会话

2026-12-07，独立分支 `codex/t465-storage-read-session`，基线 `c0575d5`。仅新增 `gateway/storage_session.py`、`tests/unit/test_storage_session.py` 与本记录。使用 T459/T460/T462/T463 既有证据，不新增原版静态研究；未连接实服/API/SQL，未读取账户或真实日志，未改进程/缓存/公共接线。交付后停止，等 root 集成正常地图入口、移动反馈和恢复闭环。

## 接口与接线

无基类 `StorageSession` 提供 `init_storage_session/reset_storage_entry/invalidate_storage_phase/invalidate_storage_npc(key)/check_storage_idle/storage_session_view/observe_storage(body,t)/async storage_action(path,obj)`。host 提供 epoch/client/world/zone、entry_generation、skill_rx_seq、ready/phase、request_lock/task/emit/set_phase、位置证明及地图 flags。init 时 skill_rx_seq 已存在；完整新66调用 reset，只清此只读请求历史，经济历史由 root 独立维护。非 online phase 调用 invalidate；NPC移除/替换调用 invalidate_storage_npc。

host 必须覆盖 `_storage_policy(resource,mapid)`（默认 False）和 `check_storage_shared_idle()`（默认 NotImplementedError），配置来自 root 真实证据。共享 hook 只检查其他域，不反调 `check_storage_idle()`；它在初次准备、实际发送写锁和回包当前目标核验时运行，避免自身 pending 递归拒绝。`check_storage_idle()` 只检查本只读 pending/uncertain，供其他系统共享门禁使用。

公开 view 深拷贝字段为 `{session_id,generation,npc_key,resource,state,pending,quote,uncertain,closed}`，state 为 StorageState.public 或 null。新 entry 为 null 身份、generation0、无 pending/quote、uncertain=false、closed=true。pending 包括 request_id/action/status/session_id/generation/npc_key/resource/closed/rx_barrier/revision，引用均隔离。统一 `emit('storage_session',state=view,result=...)`；result 为 `{request_id,action,status,session_id,generation}`，status pending/received/closed/unconfirmed。HTTP 返回相同 result，close 返回 `{closed:true,session_id}`。

API严格字段：

- `/api/storage/open` 与 `/api/storage/quote`：`{epoch,request_id,npc_key,expected_resource}`。
- `/api/storage/detail`：`{epoch,request_id,session_id,generation,revision,slot,expected:{item,count}}`。
- `/api/storage/close`：`{epoch,session_id}`，纯本地隐藏、零游戏包。

request ID 同 entry 最多256，不淘汰；同ID同action/完整body仅返回缓存，不重发或重开隐藏窗口，异意图拒绝。ID为1–80 ASCII字母数字下划线横线；bool不冒充整数。关闭必须匹配当前 session_id，不能关闭新窗口。open/quote/detail 共用唯一 pending；所有 body 在发送前深拷贝。

open 固定 F7 npc 08，创建 session_id=request_id、新generation、独立StorageState，清旧quote和详情。quote固定 F7 npc 01 00，仅显示服务器current_state/price与request_id；同NPC当前已打开会话保留 session_id/generation/StorageState，便于后续明确购买使用已核前像；无当前会话/已关闭/换NPC则创建独立无目录会话。不同NPC切换必须无 pending，旧对象同步关闭。detail必须当前完整目录/代际/revision/非空槽摘要一致，使用真实count发送 F7 npc 04 03 slot countLE16。摘要不补零成详情。没有购买、存取、宠物或金币请求。

## 回复、取消与恢复

epoch/client/world/zone/entry_generation及 context 对象共同绑定；发送通过真实 GameClient.send_guarded，实际 Connection 写锁回调重验当前身份/phase/ready/可信policy/原NPC索引及resource、reported_near半径16、motion证明/attack taint、其他共享锁与原请求仍pending。detail再核revision/摘要。仅在实际guard通过时冻结skill_rx_seq接收屏障。单发送和结果各有3秒界限，不原地重发。

host须只向观察器传递当前连接 F8，且先递增真实 skill_rx_seq。会话先隔离无效owner及旧序号，再调用严格codec；F8无NPC/请求ID，因此context+唯一pending+实际RX屏障只是归属条件，不是原生幂等性。新66建立新接收下界；接收分发器不可把旧连接迟包伪装成新连接事件。

正常pending只接受对应list/quote/item_detail；详情额外严格匹配slot/item/count/revision。目录收到仅代表目录完整，详情才有完整record。close期间保留pending锁，匹配迟包只终结为closed，不重开或填新窗口。F8/0C优先关闭并终结读取，经济hook可见closed；旧序号仍先隔离。未知/畸形/冲突回包保守失效并恢复；F3最低等级提示没有原请求关联，本模块不猜拒绝或消费，读超时后未知恢复。

`observe_storage_operation(event)` 默认 None；状态先更新，再向hook传递独立事件副本。后续经济mixin返回非None表示已处理归属。无只读pending的合法item_update/item_remove会同步独立仓库；pet_update/pet_remove使目录不完整；mode7原值保留。没有归属的quote/list/detail/purchase/refusal不确认任何结果，保守恢复。读取pending期间冲突资产delta先同步并交hook，然后读请求未知恢复。此hook不等于经济确认。

恢复只终结原pending、隐藏/标未知，然后要求host重新同步；旧timer只有持有同context和同pending对象才有效，不能abort新epoch/client/world/zone。set_phase同步改变owner后也不会abort新zone。服务器已收到的正确结果赢过迟到send错误或取消。phase失效不主动abort；新66不倒填旧读收据。StorageState关闭后可能仍含旧catalog供诊断，但complete=false、详情清除且closed=true；UI必须隐藏关闭视图，不把旧摘要当可操作前像。

## 验证

`python3 -B -m unittest discover -s tests/unit -p 'test_storage*.py' -v`：49 tests PASS（T465新增18个会话测试，既有codec11/state7/configuration13）。配置测试为既有离线mock，不执行实际SQL或远程连接。T465使用临时RUNTIME、合成packets、生产StorageState/codec/StorageSession及真实GameClient.send_guarded，只有ZoneConnection写入用离线fake替代。

覆盖实际目录/详情/独立报价及同会话保留、关闭取消零购买、关闭pending迟回与锁、F8强制关闭hook、256ID不淘汰及异意图、严格字段/revision/摘要/空槽、wrong-kind/slot/count/未知包、实际guard接收屏障及旧seq、NPC替换/范围/地图/phase/ready/共享锁变化、真正排队写锁前变化、send失败/实际短时timeout/任务取消、先正确回包后send失败、旧epoch/client/world/zone/entry/reset回调与timer、模式7、state先于hook、输入输出副本、默认hooks拒绝。

不是实服验收。当前真实NPC配置/等级提示、正常浏览器入口、移动反馈、跨域经济守恒、开仓后重新08、真实断线重入及持久化由 root 在完整可玩功能中闭环；宠物与金币仍未开放。不因本交付重复既有可靠验证。

## 归档与清理

必要证据、实现与可重跑测试全部随提交归档；无只存在本worktree var中的产物。root每个里程碑验收后统一核成果已集成（cherry-pick须查补丁等价或实际集成记录）、agent已停止、无未提交或独有成果，再删除符合条件的任务worktree和临时分支；不删活跃/待验收分支，不改变main或推送边界。本任务不自行删除工作树。
