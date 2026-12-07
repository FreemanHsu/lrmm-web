# T230 — 宠物恢复服务只读会话适配器

2026-12-07；分派公共基线87bf7c7（未运行Git核对）。仅新增 `gateway/pet_revive_session.py`、`tests/unit/test_pet_revive_session.py` 与本报告。已读README、CURRENT、CONTRACTS最后T230及T219/T222/T224/T226/T227、shop_session、PetReviveService、Standalone及相关共享门禁。未改公共接线、网页、纯codec/状态、缓存或秘密，未联网、执行console/SQL、发游戏包或操作既有进程。

## 有限结果

`PetReviveSession`拥有独立`pet_revive_flow=PetReviveService()`。只读策略为057资源16“合成助手”、17“合成助手”、28“恢复宠物”，menu_type4/server_type4/mode0；1348/1420仍排除。`pet_revive_capabilities()`返回原名、地图、open/read_only；没有报价、9F或宠物修改。服务税为原`tax_ratio_raw`，非税版本号。完成服务读取不能当复活完成或实服验收。

公开hooks：`init_pet_revive_session`、`reset_pet_revive_entry`、`invalidate_pet_revive_phase`、`invalidate_pet_revive_npc(key)`、`check_pet_revive_idle`、`observe_pet_revive_service(body,t)`、`pet_revive_action(path,obj)`。

`_pet_revive_context`精确捕获`(epoch,client,world,flow,zone,entry_generation)`；`_pet_revive_operation`捕获request_id、key、实体对象身份、cell副本、write_started及rx_floor。发送前在socket guard中重查当前context、全部ready/完整宠物与技能屏障、活着、各服务共锁、同实体对象/current resource/map/cell、无motion taint和权威16格范围，不能只凭最初的ready。请求锁内先记收据和发SSE，再yield。

POST `/api/pets/revive/open`严格字段`epoch/request_id/npc_key/expected_resource`；close严格`epoch/request_id`。内建int排除bool/float；key使用规范十进制且npc0..63。相同ID先取旧收据，不重发、不重开；改目标身份复用拒绝。close匹配当前request_id，旧A不能关闭新B，pending关闭仍保留共锁。关闭无游戏包，合法迟到回复仅生成closed收据，不重新显示服务。

发送和回复各3秒期限。发送error/timeout/cancel、畸形当前9C、目标失效仅恢复捕获且仍current的自有zone；正常received/closed收据胜于晚到发送错误。取消保留异常语义，不吞CancelledError。旧上下文/旧timer不影响新flow/zone，generation在发送等待中变化不能返回仍pending的旧收据。失效锁存uncertain；仅真实新66允许重建flow，不随重开清收据/锁。

## Root接线要求

1. 初始化调用init，真实66安装world后调用reset；每次非online和换连接/退出/切图均invalidate。reset允许在完整初态尚未到齐时安装context，但open必须满足loaded/ready/online、完整PetSnapshot、world的pets/skills_snapshot_complete、REQUIRED和当前owner_pet_context。
2. 公共`StandaloneBridge.check_shop_idle`加`check_pet_revive_idle()`，使移动/战斗/资产/技能/普通NPC/shop/summon反向互斥。适配器自己的发送/接收重验调用`ShopSession.check_shop_idle(self)`（含purchase gate）及`check_pet_summon_idle`，避免自己的pending经公共门递归拒绝。既有PetSummonSession发送前`super().check_shop_idle()`绕过Standalone公共重写，root应结合MRO审查反向发送guard；未在本任务修改该公共模块。
3. 9C只按**唯一当前pending service**分派，不能按4B长度猜服务类型。无pending/多pending不得任意选service。当前callback仍由owner按client/zone归属过滤；本接口仅接body/t，不携带旧client。
4. RX全局`skill_rx_seq`由dispatcher在包到来时推进；write_started以及真正写前记录的rx_floor只排除发送前/不推进的输入，不能证明发后包归属。
5. 52服务失效、NPC移除/同key资源变化/实体对象替换均调用`invalidate_pet_revive_npc`。received服务本地关闭；pending失效进入不确定恢复。接收端另有对象身份和cell再校验兜底。
6. SSE固定`pet_revive_service`，数据`state=pet_revive_flow.view()`及`result=receipt|null`，二者深拷贝。state含service/pending/uncertain，service不含items/quote。快照可按同名暴露view，并另暴露`pet_revive_capabilities()`。另有只含原因/接收时点的`pet_revive_ignored`诊断事件。

## T226同NPC迟包限制

9C没有request_id、资源或实体代次。本实现可拒绝旧context、已关闭失效context、无pending、发前输入、同key新对象、资源/cell变化；不能区分上一请求的重复包在下一次同NPC写入之后到达。测试明确复现`a received → b write → matching old bytes`会归入b；没有以本地revision或rx_floor宣称该歧义已解决。这里只是读取税原值，不可用于建立消费授权或9F事务证据。后续消费层遇无法归属输入须同步，不得猜测成功。

## 实际离线验证

`python3 -B -m unittest discover -s tests/unit -p 'test_pet_revive*.py' -q`：最终 **92项通过 / 0.109s**，其中新增适配器19项，其他是既有codec/纯状态/部署工具mock/A4投影检查。过程中新增测试插入位置导致一次IndentationError，已修正并重跑完整同组通过；不省略失败历史。

新增测试独立fake transport覆盖3候选原名/仅9B、原tax和无world修改；HTTP严格类型/字段；全部共锁、完整屏障、活着与16格边界；socket等待期间条件变化/实体复用；旧epoch/context各坐标/旧timer；关闭保锁和迟包不重开；旧close；重复收据；timeout、发送error、取消及received胜于晚错误；畸形和错NPC回复；phase锁存；发前RX隔离与同NPC发后歧义；SSE/返回深拷贝。

没有浏览器、全仓默认检查或实际type4服务样本，也没有实时税、费用、扣款、复活或存档证据。适配器交root集成验收，本子任务停止写入。
