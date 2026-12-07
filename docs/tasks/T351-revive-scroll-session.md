# T351 普通8115卷轴复活会话适配

范围：基线 `b93f9b879cbfc692a2706d7724e4bc612d806efb`，直接主库独占新
`gateway/pet_revive_scroll_session.py`、`tests/unit/test_pet_revive_scroll_session.py`
和本文。Standalone、API公开状态/路由、真实操作由root负责，纯规则复用T349。
本任务只离线开发；不联网、不登录、不使用凭据、不消费游戏资产。交付仅待root主验收，整体D09未完成。

## 交付与接线

`PetReviveScrollSession(PetRevivePaymentSession)`复用入图context、request_lock和现有全局经济门禁。
覆盖`init_pet_revive_session`、`reset_pet_revive_entry`、`invalidate_pet_revive_payment`、
`check_pet_revive_idle`，使已有非online/登出/切图失效路径一起封存卷轴请求。
NPC读取、NPC付款和卷轴分别保留operation，卷轴不覆盖`_pet_revive_operation`。

- `await revive_pet_with_scroll(obj)`接`/api/pets/revive/scroll`；严格七字段
  `{epoch,request_id,item_slot,pocket_slot,expected_item,expected_source,expected_gold}`。
  HTTP item/source分别是完整公开背包行/宠物行，纯模型source由owner生命周期完整record取。
- `pet_revive_scroll_operation_view()`和`pet_revive_scroll_operations_view()`分别为当前收据和
  当前epoch所有收据的深拷贝；SSE `pet_revive_scroll_operation`携带`operation`。
- `observe_pet_revive_scroll(body,before,after,gold_before,gold_after,*,inventory_before,inventory_after)`
  在实际owner lifecycle（含A4）、85/68/BE/owner8A8B投影world之后调用；before/after为实际生命周期，
  inventory前像必须在修改前深拷贝。owner6E保留实际投影后进入未确认恢复，不向纯模型伪造包。
- `check_pet_revive_scroll_continuity()`每packet末尾检查未观察的库存/金钱/生命周期/角色变化。

完整宠物、技能、入图屏障、ready/loaded、活角色、有效金币context及全部owner公开行一致才可提交。
普通8115、count1..999和五附加字段全0，以及目标口袋variant1、stats_current、装备槽0..3由纯模型核验。
不要求NPC服务、距离或费用；公开快照不能证明地图0x08和服务器私有角色状态，所以不能承诺服务器必接受。

初次建意图在request_lock内保留全库存、全owner快照、角色状态、金币；真正Connection写锁guard再次核全部前像、
共享门禁、context和目标，只在该时刻重建pure以取得最新RX floor。唯一发送C3，绝不自动重试。
每entry最多256收据不驱逐；同ID不同意图拒绝，同ID同意图只返回。两个标签页可取回较早终态。
新entry仅为同名角色保留`prior_session`历史，不继承pending锁、不倒填成功。

## 结果与异常闭环

只接受实际A4后源85精确减1或mode0清槽双证。金币不得变化，HP同值不妨碍确认。
F3不是事务拒绝；静默、只有一半、反序、发送失败/超时/取消、未观察变化均不能假定成功或退款。
全量68只作恢复屏障，绝不成为成功证据。失败路径保留实际服务器投影，封存conflict/unconfirmed，
进入重连以取完整状态；只允许捕获的旧client/world/zone被中止，旧drain/计时器不能污染新entry。
已确认优先于迟到drain异常；取消仍向调用方重抛CancelledError。

## 验证记录

新增测试直接复用生产Standalone dispatcher和真实Connection写锁，writer/drain、地图资源沿用既有离线fixture。
初始角色/宠物数据使用已脱敏历史记录；所有C3/A4/85/BE及异常均为合成输入，不是实服证据。
2026-12-07，root接线工作树已审查：实际owner更新后调用、资产前像在修改前捕获、8A/B仅本人归属、
包末连续性和既有phase失效顺序正确。未发现需要修改公共文件的问题；本人未改任何公共文件。

实际离线命令及结果：

```sh
python3 -m unittest discover -s tests/unit -p 'test_pet_revive*session.py' -v
# 71 passed / 0.935s：31付款、19NPC读取、当时21卷轴
python3 -m unittest discover -s tests/unit -p 'test_pet_summon_session.py'
# 22 passed / 0.397s
python3 -m unittest discover -s tests/unit -p 'test_owner_pet_session.py'
# 28 passed / 0.010s
python3 -m unittest discover -s tests/unit -p test_pet_revive_scroll_session.py
# 补实际owner6E接线缺口后，22 passed / 0.428s
```

共122个不同相关会话/归属用例通过。21→22只新增原先未覆盖的实际owner6E路径；未修改生产适配器。
首次接线前临时内存Harness运行发现一个测试自造summon pending缺`receipt`字段，修正合成fixture后
以上生产Standalone执行全部通过。正式测试文件没有替代dispatcher，不会在缺生产路由时悄悄通过。

未验证边界：真实8115服务器接受/拒绝、真实A4/85顺序和消耗、实际网络切点、持久化/正常重登、
后续召唤收回，以及普通8115以外道具。此处异常输入均为离线合成，不能替代root真实验收。

推进重心遵循当前用户要求：以卷轴入口→权威单宠复活→相关异常恢复作为本次功能单位，复用既有证据；
正常召唤是后续独立服务器操作，本适配器不自动召唤，不扩展其他物品或通用强化。
