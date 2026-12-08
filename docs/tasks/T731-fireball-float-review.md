# T731 · 火球目标接收时钟有限独立复核

2026-12-08；基线 `bc6a4f10fb8102d047503f2893475601c1033614`。只读复核 root 未提交的 `gateway/fireball_session.py` 与 `tests/unit/test_fireball_session.py`；本任务唯一交付文件为本文，不提交、不改产品、不操作网络/SQL/游戏/Chrome/既有进程，无新 worktree。已读 T728/T724 任务及两文件 diff。

## 核心修补结论

有限复核通过，未发现此修补放宽权威目标约束。它只在 `_fireball_selection` 的深拷贝比较副本移除 `received_ms`，不修改 world 实体，不改共享 `strict_equal`，不改发送、结果和恢复逻辑。

生产 `standalone.py` 对 6A/6B/6C entry、78 motion、6E status 都附加本地接收时间。`strict_equal` 明确拒绝 float，甚至同一个 float 自比也 false。旧代码把实体整体复制到 frozen，因此实际浮点时钟足以让未变化的目标在 Connection 写锁守卫中失败。actual04 `before_cast` 中目标为 `4:86/resource420/generation2`、cell `[44,182]`、HP7780、status0，`received_ms=2167906507.630166`；原对象自比 false，仅去除此键后自比 true。

保留的约束包括：目标 key/kind/resource/entry_generation、完整实体其余字段、cell/target 静止判断、deadline 存在性、距离；角色/技能/资产 frozen 比较、当前 epoch/client/world/zone、owner context、entry generation，以及发送水位。此修补不将收到新包等同于目标变化；收到相同权威状态仅改变本地时间时可继续，权威字段变化仍拒绝。

## 独立离线探针

使用现有 `FireballSessionTests` 的生产 dispatcher、GameClient 与真实 Connection 锁模型，writer 为离线 fixture。将 actual04 的真实目标完整嵌入 fixture，并将 fixture 主人静止坐标放到该目标格；这是“真实目标前像 + 离线会话”的发送守卫复现，不宣称完整真实世界回放或实服施法。

通过 `git show bc6a4f1:gateway/fireball_session.py` 在内存编译旧类，仅替换 `_fireball_selection` 进行对照；未改磁盘产品文件。每个场景重新初始化 fixture，在持有 Connection 锁后启动 cast、施加变化，再释放锁：

| 场景 | 结果 | 写 frame | abort |
| --- | --- | --- | --- |
| 基线方法 + actual04 原目标 | unconfirmed | 0 | true |
| 修补方法 + 同一原目标 | pending | 1 | false |
| 锁内只增加 received_ms 0.5 | pending | 1 | false |
| 分别改变 key/id/kind/resource/目标 entry_generation | unconfirmed | 各0 | true |
| 分别改变 cell/status/HP/maxHP/direction/budget/level | unconfirmed | 各0 | true |
| 分别新增 target `[45,182]` 或 deadline0 | unconfirmed | 各0 | true |
| 替换 owner context | unconfirmed | 0 | true |
| 增加会话 entry_generation 或 epoch | unconfirmed | 各0 | false |

共20个场景断言通过；新上下文不 abort 与现有恢复归属规则一致。最后单独运行新增回归：`PYTHONPATH=tests/unit python3 -B -m unittest test_fireball_session.FireballSessionTests.test_real_float_receive_clock_does_not_block_unchanged_target -q`，1项通过。`git diff --check -- gateway/fireball_session.py tests/unit/test_fireball_session.py` 通过。复用 root 已有 before/after 日志：before 164项中新增 float 回归唯一失败，after 209项通过；未重复跑整套或扩大实服操作。

复现探针方法：加载 report 的 `steps[step=before_cast].state.world.entities['4:86']`；分别调用 `FireballSessionTests.asyncSetUp()`，放入 `b.world['entities']['4:86']`，更新 `obj.target` 的 key/resource/entry_generation，将 `b.latest[0].cell/target` 设为目标 cell；使用 `queued()` 得到 lock/task，变更上述字段后 release，断言 receipt 和 `frames`，最后 `asyncTearDown()`。基线方法通过 `exec(compile(git_show_text,...), dict(fireball_session.__dict__))` 获取并用 `patch.object` 临时替换。所有探针均 `python3 -B` 内存运行，无额外独有 var。

## actual04 原始结果与宠物恢复差异

报告唯一 `/api/skill/fireball`，epoch350；receipt立即 unconfirmed，MP/success/death observed均false。before_cast/cast_result 的 zone send152(0x98)与receive153(0x99)计数均0、主人MP均915；raw_proofs 三项为空。原包也未包含98/99。随后恢复351、正常offline352，normal_close_verified/source_hashes_stable均true。应分类为客户端发送前拒绝，不能计作服务器随机失败或技能成功。

宠物 HP/MP 的三个差异可明确对应恢复阶段 BC→BD 时序，不能把早期 recovered 快照作为最终值：

- `recovered.bridge_ms=2167909177.369375`。原包 epoch351 第166–168行完整 BC 分别带 `0:0` HP41289/MP334、`0:1` 和 `0:2` HP65535/MP712，即报告 after。
- 第190行 `2167909180.042666`，`bd000a55a1`：0号宠 stat10=41301。
- 第191行 `2167909181.234166`，`bd000b5a01`：0号宠 stat11=346。
- 第192行 `2167909182.275541`，`bd010bdb02`：1号宠 stat11=731。
- 第193行 `2167909183.371583`，`bd020bdb02`：2号宠 stat11=731。

这四个 BD 比 recovered 快照晚约2.7–6.0ms，恰好还原全部报告宠物 HP/MP 差异；epoch350 第128–131行同样四个 BD 与 before_cast 值一致。依据生产 BD 解析 actor/index/little-endian value 独立解码，不以截图推断。此证据说明快照边界先于权威补充更新；不声称已新增完整晚期 world 快照，也不替其余9项 duration 差异作无限范围资产验收。

## 证据定位与边界

- `var/t728-fireball-actual04/packets.ndjson` SHA256 `864e0e3442906fd2114558a8070d6f79b32a88e55e771dd4e329f48c0699ad2b`，本次独立重算与报告一致。行号均从1开始。
- 复核时生产文件 SHA256 `450a384e3cc48b78f8c13f5be86d274ea3df1158e202a9060c4aa3369056e1be`；测试文件 `ac6eb535cdb8a3f232963bd3c51999e80b470e2f6d5f9137fd96f39036c20574`。
- before日志 SHA256 `bd205223613ded08a72347c09daaa5541cd2283c50cb1edacc2bcf9b105d196d`；after日志 `c9b5e51a584afe7b8b4bb1c547d22fe1346a7f2fa392e06b4608eae51a96d794`。

本复核支持 root 接受最小修补并自行决定后续唯一实服操作；不授予其它 agent 操作权，不将 pending 离线帧当作实际成功，不关闭随机失败/拒绝/未决恢复等既有欠项。必要原包与报告仍由 root 在里程碑归档，本任务无 worktree 或临时分支可清理。交付后停止。
