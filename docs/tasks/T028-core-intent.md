# T028 纯宠物核心拾取意图
基线1a3c727+T025完整record契约。必读docs/research/core-pickup.md/core-entry-barrier.md、gateway/entry.py/pet_snapshot.py/consumables.py、docs/CONTRACTS.md。
直接共享checkout严格文件独占：只新建gateway/core_pickup.py、tests/unit/test_core_pickup.py、docs/tasks/T028-core-intent-delivery.md。无公共文件修改/无网络/实服/控制台/进程/缓存/提交。
目的纯状态模块：core_pickup_request(drop_id) -> bytes81+bareidLE16，严格int0..255无bool。
CorePickup(request_id,drop, pets, actor_id)：drop严格kind1，id0..255，resource0..65535(实际field统一resource)，variant0..65535，cell二整数0..255，generation正int；actor_id严格0..8191；pets为当前world.pets字符串键映射，storage1slot0..19；保留deepcopy原始drop、初始已占槽集合。满20拒绝。
public()->{kind:'pickup_core',request_id,drop:deepcopy}。不写入world，不发送、不恢复、不造结果。
observe_pet(pet)->None/'confirmed'/'conflict'：只接受成功pet_entry的records；初始已占slot允许HP/exp/rawhash变化不视成功，新增storage1空槽且resource==drop.resource记为candidate；非匹配新增槽/多于一个candidate冲突；相同candidate后续更新不重复数；storage0不计。不要求variant相等除非研究充分确认最终67 record30等于地面字段（请核实后记录）。
observe_pickup(actor_kind,actor_id,drop_id)->None/'confirmed'/'conflict'：仅目标drop、kind3且自己actor_id记录ack；相同drop他人拾取conflict，不相关drop不计。必须candidate+ownack双证才confirmed，次序不限，单独地面消失绝不是成功。
reject_ownership()->'rejected'：只供外层已经确保全局唯一pickup且86无id时调用；若已有candidate或ownack则conflict，不能静默覆盖混合证据。
类终态锁存：confirmed/rejected/conflict后返回相同状态（重复事件），不要由late事件改写。纯模块不依据服务器结果超时推断拒绝。
主agent将处理epoch/ready/pets_snapshot_complete/单一经济锁/request-id/expected对照/地面generation/1格距离/断线不重发。不要实现这些外部依赖。
测试双证顺序、重复/他人/不相关/满容量/旧记录变动/非法id/var0/nameunknown120字节保存、拒绝和混合证据，输入不突变。如契约与事实冲突立即消息。
