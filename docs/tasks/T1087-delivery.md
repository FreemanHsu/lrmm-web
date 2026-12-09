# T1087 · 宠18对另一自有活动宠的模型与会话交付

基线 `ca7b8fd2e5b95b89d57dc9b269fe79c2a29dd3b2`；分支 `codex/t1087-pet18-other-session`。按 T1087 冻结合同完成有限离线实现，待 root 审查、sender/正常 UI 集成和单次实服验收。没有真实 other 施放证据。

新增 `other_profile(caster)`、固定 `pet_positive_other_request(caster_slot,target_slot,owner_id,identity)` 与 `PetPositiveOtherCast`。profile 仍只来自已审278/Lv35、18lv3/16MP/8格/5000ms/effect5，独立 profile_id 为 `own-pet18-level3-other-pet-v1`。codec 严格互异活动槽0..2、owner≤1023及私有5B。other 意图只接受六字段 target，完整保留目标槽、owner、entry、目标 generation/resource/level；数字拒绝 bool/float，两个 generation 可相等，不能把六字段同槽请求伪装成 self。

other 复用 self 的双证规则与严格递增水位：匹配99(1)及施法宠相邻16MP只能得到 `result_observed`，kind 为 `pet_positive_other`，effect_observed 始终 false。owner/目标宠 MP、99错槽或错owner、主人45不能补证；0/拒绝码/14/未知、矛盾、自然回复与重复扣费沿合同。终态冻结，没有效果表、倒计时、收益或动画推断。owner 三证与 self 四字段规则保持。

session 能力明确新增 `other_pet_casters`；每个 caster 的 targets 按槽升序，来自当前完整、存活、variant0、非本槽的活动生命周期。目标不用具备18 profile或16MP。目标验证独立核对 lifecycle 与公开投影的全部 view、generation、完整 stats、HP 与 state、共享普通战斗污染记录。owner 效果表/slot5占用不充当目标宠效果事实。

预约与 Connection 写锁 guard 冻结/复核双方身份及三方权威静止位置；距离仅 caster→target Chebyshev≤8。source MP/最大MP沿既有写时重基线规则，target 自然 MP 变化不影响消费归属。pending 每包保留双方当前生命周期，任一召回/换代/死亡/位置失效/战斗或连接变化即 unconfirmed，沿原恢复通道最多恢复一次，无重发。所有目标共用 source CD、请求 ID 与业务互斥。仅调用 root 负责的精确接口 `send_pet_positive_other(entity_id,slot,target_slot,*,guard=None,on_write_started=None)`。

改动限于两 gateway 模块、两个新 unit 文件、原 owner/self 各一处空能力断言、本文及独占 `var/t1087`。未改 client、standalone、web、公共合同/功能/状态文档，未访问 HTTP、SQL、实服、Chrome、共享缓存或服务。

## 有限验证

- `test_pet_positive*skill.py`：36 项通过，含新 other 5 项、既有 owner/self 31 项。
- `test_pet_positive*session.py`：最终41项通过，含新 other 10 项、既有 owner/self 31项；初轮40项通过日志也保留。
- 既有 `PetPositiveClientTests` 与 `PetPositiveSelfClientTests`：8 项通过。此处没有运行依赖本地配置缓存的 standalone 集成，新的生产 other sender 由 root 验证。
- `git diff --check` 通过。

覆盖6个互异槽对、编码帧解密核对、99/MP两个顺序、0/14/未知/缺证/矛盾、六字段真类型及错误身份、零MP且无profile的208目标、双方召回/替换/死亡、目标8/9格及owner距离无关、三方静止门、queued guard零write/零CD、目标MP自然变化与source写时MP、共享owner/self/other ID/CD与业务锁、一次恢复、旧entry历史及终态冻结。使用真实本地生命周期 reducer 和 Connection 锁，sender边界为合成夹具，全部身份为合成值；通过测试不等于实服可玩验收。

原始测试日志和源码/产物 SHA256 清单保存在 `var/t1087/`。测试无失败轮次；初轮和最终轮分别保留。公共集成、正常UI、单次真实other请求与全部资产核验仍属root后续；活动HPMP跨entry、效果覆盖/自然结束/收益、Windows和全保存继续未证。
