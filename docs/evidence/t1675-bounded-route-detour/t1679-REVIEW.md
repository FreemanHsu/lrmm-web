# T1679 有限侧移候选独审

结论：冻结候选在本范围未见确定阻断。产品候选 SHA `6871854a5b6b1a0711728197ff9841b82bfd55b2a7ce64e64f8a7830590411b3`，公开 unit SHA `18a3cdd0f67aacfa7863bd9502a4837b18a32583fbb8c199348e56ca1bd1e85a`。

- 旧 PLAN 的原前缀与两个候选集逐字保持；旧方案能返回时不会进入新分支。新分支仅 literal true、单 owner、无活动宠且 local completed 坐标等原 latest.target。Python 仅 mode023/one_way 开启，每地图首次 dispatch 前消耗额度。原 140 moves/1800s、完整 asset callback、默认模式、切图和收尾均不变。
- 首段必须相邻一步、metadata<100，并复用原 checked：真实 owner/slot/generation、原 local/report native 路径与17/49上限、路径每点允许属性。实际唯一 write 调用 AST 未变，仍只发送第一段 plan.body；失败/未知不恢复侧移额度。
- 预测新75的 C=旧 target、T=侧移目标，仅作用于私有 hypothetical。第二段调用实际 WorldNavigation.planPartyMove，再核两条原 native 路径/同代次/metadata/严格剩余 cost下降。原 navigation 的 planPartyMove 不修改 actor.history；候选只复制并读取原 actor 字段，不写真实 sim/latest/nav。它不承诺未来怪物/NPC碰撞不变或服务端到达。
- 下一轮重新 idle/check、读取真实 snapshot 并完整规划，未保存或发送预测第二段请求。真实第二段如果不能成立会按原门停止，不回滚/补发首段。
- 本次独立 AST/源校验通过：仅 PLAN 和 Flow.__init__/walk 改动，旧规划前缀逐字相同，实际 write 仍恰一处且 AST 同旧；冻结 manifest 全项相符。作者的7个 Node检查、5个Flow检查、36次旧12段精确输出比较及2公开测试已读取，未重复执行，也不算本审计新实测。

927故障的离线新侧移为(117,142)，预测后段目标(116,134)。预测是明确 synthetic planning-only；下一 fresh66 若将原 reported 起点更新，可能根本不经过该异常分支，未来正常路线通过不能宣称已实测该侧移。完整资产证明仍依赖 root 已要求的 full asset callback，Flow 自身 projection 未被升级或冒充全资产。

公开测试使用受 pin 的原实际927归档和实际 navigation，自动临时目录不导入认证驱动；局部模拟 Flow 的 write 抛异常仅用于证明一次/不重发，未代替真实原包资产门。候选未新增网络入口或任意地图/宠物分支。

审查首轮 check01 的比较基线读取了 root 刚安装的同版公共文件，因实际差异为空而停止；该审查错误及原脚本保留。随后改读原 T1670 execution tar 的旧 driver，核其原 SHA后 check02 通过。没有改任何候选/公共文件，也没有 Git、Chrome、HTTP、SQL 或现场操作。
