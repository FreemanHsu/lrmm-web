# T1454 接线准备（候选未冻结，不是实现验收）

范围仅7lv1/spl160/ef180/0096；依T1452，不改变真实技能状态/3300ms效果生命周期，不触发任何请求。原素材与具体AN步数/完成tick/通道公式等待T1452冻结证据，不从其它技能猜。

| 入口 | 当前可复用形状 | 新7须核 |
|---|---|---|
| world-player.js:85 | healContext={world,epoch,generation:live.generation,entry_generation:state.entry_generation}；每次完整load reset | world对象、epoch、SSE generation、实际entry代次一致；terminal快照只登记seen，不播放 |
| world-player.js:369–414 | 只从当前ready/SSE skill_operation分支observe，排healSnapshotTerminal/旧失败终态 | self_effect/7/1/self、confirmed/raw_result1、MP/99/45三证全true，expected cost10/effect5及真整型MP；旧/HTTP/history/单45不能启动 |
| owner-speed/haste:35–83 | contextIdentity+绑定actor/entity/type、currentEffect当前同引用、bounded seen | trusted terminal即使绑定失效也消费seen，不能回补；相同world对象发生context/地图/owner换代要清理 |
| world-player.js:194–215 | binding={actor,entity,entry_generation,type,action,dead,logicTick,effects} | 旧speed/haste名为entry_generation但填live.epoch；真实entry代次另在healContext。新7必须约定明确，不把两者误比较 |
| world-player.js:925 | sim.tick(25)后显式step25ms(binding) | logic步驱动原AN；draw不得推进时间。counter/evasion现wall-clock _tick不直接套用 |
| world-player.js:530 | 主人原avatar.draw，随后附着drawAfterBody；casterPose优先链 | 具体ef180 pass按冻结原字段，不能猜其与ef256/270相同；多次render不得多推进、双混合次数不可猜 |
| world-player.js:25,271,418,530 | cancelSkillPose在移动更新/动作/战斗取消姿态 | 新7加入cancelPose；仅移动取消姿态与真正死亡完整reset要区分 |
| world-player.js:32,75,85,420 | pagehide/清场/load/非online phase全部reset | 新7每个reset位置和声音开关/音量(29)均接入；迟到audio.play回调不得复活 |

必要差异：现owner-speed/haste retainActor(dead)仅cancelPose，声音/粒子未完整清理；world-player即时死亡reset目前仅counter。T1452明确死亡清理动画与声音，新7不能机械复用该行为。需death event路径即时清（后台未render也生效），并在retain/draw前发现dead时拒绝/清理，避免同一death更新后又被late confirmed启动。

原counter/evasion只作receipt/音量/异步音频参考；不能用其较弱context或wall-clock更新替代本批明确合同。当前观察没有要求修这些旧表现。

候选冻结后仅有限核：正确三证一次启动；snapshot/旧context/重复/level错误/单45拒；25ms原帧完成边界、绘制不推进；移动只取消姿态、死亡/换代/断线/pagehide完整清理；mute和延迟play安全。正式源/pack/生成器SHA以作者冻结件为准；不会读活跃候选当最终结果。
