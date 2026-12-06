# T005 · 背包完整堆移动至空槽

状态：实施中；主 agent 负责集成/网页/实服；协议模块交给 T003 完成后的短期执行任务。
基线 b7480d0；隔离 worktree /Users/jun/.codex/worktrees/t005-inventory/lrmm-web，分支 codex/t005-inventory；缺少配置缓存属预期，模块纯离线。

## 已确认与输入
必读主仓库 docs/research/inventory-operations.md（T003交付）、gateway/gameplay.py、docs/CONTRACTS.md。原客户端0x48bb9b→0x4910e9发送0x83 + byte0 + src + dst + count:u16LE。服务端副本成功源/目标两个0x85，无独立成功ACK；静默拒绝与0x68均可能，现服仍待实测。

## 修改归属
sub-agent 只改隔离 worktree 的 gateway/inventory_ops.py、tests/unit/test_inventory_ops.py、docs/tasks/T005-protocol-delivery.md；不修改 standalone、前端、gameplay 或其他文件。不得登录/调用实服/修改生成缓存。主 agent 独占 standalone、web、集成测试。不得读取输出配置凭据，不修改旧项目。

## 公共接口
- move_request(source:int,target:int,count:int)->bytes：严格拒绝bool、越界槽（0..79）、同槽、非1..65535数量；仅类型0的0x83请求。
- class InventoryMove，构造 InventoryMove(request_id, source, target, item)。复制item快照；字段 source、target、request_id、observed:set。
- observe(pocket:dict, slot:int|None=None, full:bool=False)->str|None：增量记录观察到的源/目标槽；只有两槽均收到更新或全量时评估。完整移动结果（源不存在，目标item/count/option/option_level/synergy/synergy_level相等，duration允许自然流逝）返回 'confirmed'；原槽保持、目标空返回 'rejected'；其他返回 'conflict'；不完整返回None。不修改pocket，不靠发送成功推断状态。
- public()->dict：返回 request_id/source_slot/target_slot/item(复制)，不暴露内部引用。
超时/会话/HTTP/防重由主agent实现；模块不联网、不写世界。

## 测试及交付
验证精确封包、全部输入边界、两条85正反顺序、重复源更新不能误确认、全量确认/未改变/冲突、时效自然减少、其他物品数量变化不能冒充本请求、拷贝隔离。运行相关纯单测即可；不要求缺缓存地图通过。提供本地提交及命令结果，交付仅待验收。主agent独立审查后顺序cherry-pick。经济结果必须最终实服且前后槽位/数量/归属核对。
