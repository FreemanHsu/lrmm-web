# T013 · 普通HP药水单次意图模块

状态：模块790c3f9已集成，主agent集成与独立T015复核完成；待实服验收；隔离worktree /Users/jun/.codex/worktrees/t013-hp-module/lrmm-web；基线688a40c。必读主仓库docs/research/hp-item-use.md及现服表/二进制指纹证据（尚未提交可只读）、docs/CONTRACTS.md、gateway/inventory_ops.py、gateway/gameplay.py。

已确认3704单次角色使用请求84 slot03；回复先BD绝对HP再源85减1，但观察器必须容忍乱序；满HP仍可消耗1。T011推荐满HP拦截是可选新保护，不是原版规则；主agent选择保留原版满HP可用语义，UI明确显示满HP仍消耗。禁止你自行加满HP拒绝或消费实物。

独占文件：gateway/consumables.py、tests/unit/test_consumables.py、docs/tasks/T013-hp-delivery.md。不能改standalone/UI/其它公共文件，不联网/生成缓存/读配置/操作旧项目。

明确接口：
- hp_use_request(slot:int)->bytes，固定角色3与opcode84，严格int0..79，bool不接受。
- class HpItemUse(request_id,source,item)：复制普通3704源记录，严格count1..999、duration/option/option_level/synergy/synergy_level都0；slot合法；不修改调用方。
- public()->dict复制：{kind:'use_hp',request_id,source_slot,item}。稳定仅请求字段，HP观测另属性，不改变public去重依据。
- source, request_id属性；observed_slot:bool、hp_value:int|None。
- observe(pocket,slot=None,full=False)->None|'confirmed'|'conflict'：只有源更新/full标记才判断源；无hp_value不得confirmed。数量恰少1（原1清槽）且稳定字段相等+hp_value已收到才confirmed；原数量不变返回None，不把刷新当拒绝；其余源记录不符合前置或预期则conflict。其他槽更新不得确认或冲突。
- observe_hp(pocket,value)->None|'confirmed'|'conflict'：value严格int0..65535，保存绝对生命，使用已观察的源槽条件判断；由主agent只在角色HP事件时调用。
- HP变化不必为增加/max，消耗与HP同步只能证明观察结果；无事务ID，不声称精确因果。死亡/未知HP/expected校验、共享互斥、epoch、超时重同步、防重和UI由主agent集成。

测试：严格3字节及边界；源expected复制；HP-only/slot-only不确认；先HP后85/逆序；last-item清槽；重复包不重复扣；不变全量不拒绝不确认；错误物品/数量/属性冲突；满HP同值仍可确认消耗；坏类型/非3704/未知属性拒绝。纯离线，不依赖资产缓存。提交只含上述文件，报告结果待验收。


## 主agent实服验收（de4af93，2026-12-06）
- 真实Chrome网页：满HP39543/39543，使用3704槽18后988→987；取消无84、过期expected本地拒绝、同IDHTTP防重、刷新复用、正常下线重登及旧epoch拒绝通过。除该1瓶外所有背包/装备稳定字段一致。
- 第二独立协议实验：网关游戏会话先离线，收到真实`bd030a779a`（39543）后断开本测试自有连接，此时源槽仍987且pending；自动重登取得986，累计84只发1次，旧epoch拒绝，再正常重登确认保存。
- 正常下线后固定只读SQL全部30条与重登结果一致，19背包+11装备，仅3704总消耗2瓶，986保留原槽18。6162槽5×1、107槽6×3、地图112/(36,178)不变。
- 证据evidence/t013-hp-live、hp-recovery、hp-sql及截图。T015发现6问题已修复并独立复核，保留失败触发说明。
- 局限：两次均满HP，不证明受伤后的恢复净量；地图/特殊状态服务端拒绝、最后一瓶、其它物品仍需实服样本。取消是发送前选择取消，已发消费不可撤销；不把离线合成样本当实服覆盖。
