# T1084 loading01 实际有限审查

核验通过，范围仅一次 slot2 入图与正常退出；没有施法、召唤、召回或保存验收。审计脚本 `audit.py` 的58项检查通过，结构化结果在 `audit.json`；没有修改主库、服务、共享缓存或原报告。

实际链为 offline760 → online761/057/(88,113) → offline762。请求严格 login/select(slot2,1707120702)/logout 各一次且HTTP200；无其它POST。zone发送仅认证64与ready69各1。报告终态和独立offline-after均为762/retry0/world/pending空/latest空/ready=false/connected=false/zone0，last_close精确为761、complete=true、login/manager/zone；lease已released，report/runtime/deployment/active lease/offline-after的引用SHA一致。

原捕获文件有25行，**24个唯一捕获RX**。46的`460800`在同epoch、同received_ms重复写2行（一个带redactions），protocol实际计数1；standalone.py 508–516的双记录路径解释此现象，T1064也相同。实际zone RX计数合计26：捕获的66×1、43×1、67×6、68×1、4A×1、46×1、44×1、6A×12，再加未进入该选择性原包文件的认证65与被动CE各1。不能把25行称25次独立RX。

重放原66完整owner、6份67的PetLifecycle全投影、68完整库存、4A技能、46 SP、43任务、44合成技术及12个6A实体均与最终投影匹配；fresh→final完整资产不变。最后捕获包早于final snapshot，之后没有该捕获范围的尾包。该文件并非所有协议RX的全量日志。

与自行定位的 `var/t1064-loading01/report.json` 最后742前像相比：owner、库存、技能、SP、任务、合成技术、initial_sections和全部六宠decoded逐字段相同；每宠120B全等，96..99也全等，**没有启用或隐藏T373/T530的4B例外**。完整world其余差异仅epoch/entry_generation、时钟、owner motion generation与实体received_ms，已逐项列在audit。Owner Lv20/XP65639/GP8004676/HP73/MP15；六宠口袋仍0..5，源5为278/Lv35/variant0/HP610/MP49/maxHP610/maxMP65。库存18槽/装备空；8326 duration10800不变；8115×7、8593×98不变；SP8、任务1/2均state2。

536源码指纹已独立复核：tracked以历史运行commit `3d248031451cb23961bdf6e0ef7cb682a29fd9c3` 原blob核SHA，未跟踪的原封装/部署材料以保留文件核SHA，0不匹配；逐项见 `source-verification.json`。因此后续driver集成不会被误报为本次运行中源漂移。此审计没有重新读取真实进程或HTTP；PID/启动实例仅核root保留的deployment/runtime/lease链。

# T1081 两提交有限代码审查

审查原 `ee453a9738056ba2509c3301f3cf3e7cfb1c5142` 加 `1f35e1806aec1d26936b69ffa0ac26ab544b63dd`，已保存固定diff和最终driver副本。driver SHA256 `a6f5cf1f5ec8ebc612fbec4dbc1939496fd71b25029cffdf3c3e283531ef82a0`。**未发现这两提交新增的具体执行阻断。** root薄封装自动恢复/cleanup归属由另一审查处理，此结论不替代该封装修复。

- `positive_scope/positive_reference/positive_compare` 固定self057/Lv20/六口袋，选5→active0；要求新root proof/报告/唯一state SHA，原742只作背景。以实际761 final_assets纯内存调用scope和exact比较已通过，不需放宽资产门。
- `positive_budget/positive_once/PositiveOwnedSession.guard` 自身模式禁复活/移动/战斗/未知路径；summon/cast/recall各最多1，resync最多2；请求尝试标志先记录，不因结果未知重发。第二提交补cancel与logout互斥、关闭后拒全部POST，并保持原guard的精确body约束。独立纯内存5个反例（两方向关闭重复、第二cast、move、revive）均拒绝。
- `positive_run:1768–1817` 显式操作正常目标select为self_pet；取消核零POST/写计数；唯一confirm严格同caster/target generation；hard refresh只读并保持收据；resolved后正常一次recall、原53/8E/67完整生命周期/全rows核对。未知分支观察恢复后退出，不再recall或cast。没有刷新默认owner导致后续误施放：cast唯一发生在显式self选择之后，刷新后不再cast。
- `positive_proof/positive_verify:1568–1648` 以写时clock重建MP前像，当前epoch真实BC/BD与matching99重放self纯状态机，owner45不补证；源/目标/收据、写时CD、98计数核。无写时证据只能unconfirmed，未声称当前效果或save。
- 同entry选宠origin严格全等；正常生命周期变化另由原reducer证明。跨entry选宠/非源raw仍严格，96..99实际变化会停并保留，而非自动放行；当前761对742全等，不构成此时已证阻断。HP/MP差异保留，恢复selected raw/vitals保持严格，未借T1070研究吞掉保存债务。

仅调用6个纯函数场景，不跑实服main，不重跑既有大套。输出见 `driver-probe.py`/`driver-probe-01.json`。本轮完成停止。
