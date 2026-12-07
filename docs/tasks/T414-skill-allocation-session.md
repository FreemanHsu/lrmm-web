# T414 · 已有技能 SP 分配会话

2026-12-07，基线 `db96cf5`，实现 T409/T411 与 `docs/CONTRACTS.md` 的 T413–414 会话接口。仅新增 `gateway/skill_allocation_session.py`、`tests/unit/test_skill_allocation_session.py` 和本文。未访问实服、API、浏览器、网络、SQL、凭据或原配置缓存；不宣称真实成功或持久化验收。

## 交付

`SkillAllocationSession(GrowthSession)` 接入现有 init/reset/invalidate/shared-idle 生命周期，提供 `allocate_skill_points(obj)`、单条/本 entry 历史视图、`observe_skill_allocation(body, sequence)`、`check_skill_allocation_continuity()`。私有 `_skill_allocation_profile(skill)` 默认 None，生产可信 T412 配置、Standalone MRO、API、46/47 原子投影、SSE/state 与 UI 由 root 集成。

严格接收 `{epoch,request_id,skill,points,expected:{level,allocated_sp,skill_points}}`，沿 T411 纯模型固定 48 count1/flag0。单 request_lock 序列化，当前 entry 256 个回执不逐出，同 ID 同语义返回既有结果、异语义拒绝；公开数据沿纯模型仅增加 epoch，之前结果只在同角色恢复显示 `prior_session`。不乐观修改世界、不重发、不退款。

提交与实际 Connection 写锁 guard 分别核对完整 skills/SP/角色（含 GP）/库存/owner pets/map 与 epoch/client/world/zone/entry/owner context，写前捕获真实 RX floor。完整快照检查独立于 `_sale_ready`/`_equipment_ready`：原技能加点没有存活、MP、角色等级、距离或移动证明门槛；网页既有成长、装备、施放、经济、移动、战斗、拾取及 NPC 未决互斥保留。内部配置也在写锁重新核对。

观察器要求 root 已完成每个原包的权威投影，再逐包核对整个预期状态。47 按 ID 更新原来已学的记录，46 更新余额；只有匹配的真实 46+47 双证才确认，不要求或伪造 4A ACK。已知无消费拒绝可释放门禁；未知码、矛盾、未归属技能、独立 49/新 4A、自己 B6/B8 成长通知、其它资产变化均 conflict 并只恢复捕获的自有 zone。合法 BC/BD 通过既有 role/pet helper 重演，允许真实属性更新。

send/result 各 3 秒界限；超时、取消及发送故障保持未知，早到终态胜过迟到 drain error/timeout。切图即使先更换 epoch/world，也保存最后活动请求的未知回执；旧 timer 不会发布进新 entry 或覆盖新请求。

## 验证

36 项新增离线会话测试全部通过，使用原有入图 fixture、真实 `Connection.lock` 和无网络 writer。覆盖两种回包顺序、等级不变、封顶少耗、已知拒绝/未知码/矛盾、结构异常/错误技能、缺任一 ACK、完整前像冻结、写锁零字节拒绝/真实 RX floor、共享门禁、原版不设条件、合法 BC/BD、B6/B8/49/新 4A 冲突、256 回执、取消/超时/迟 HTTP 与旧 owner/zone/epoch/timer 隔离。

定向组合验证一次通过 100 项：

```sh
PYTHONPATH=tests/unit /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest test_skill_allocation test_skill_allocation_session test_growth_session test_equipment_session -q
```

当前基线 Standalone 尚未使用新 MRO，测试 adapter 仅补 47 原子投影和观察器接线，其他包走生产 dispatcher；检测生产已继承 `SkillAllocationSession` 后自动走完整生产 dispatcher。该边界明确，不把 adapter 的通过当作生产集成完成。root 集成后应复用本组验证，只针对接线差异补必要验证；不重跑无关研究或全量套件。

## 后续交付边界

生产正常入口和恢复接线由 root 收束，真实成功仍受 T409 当前角色全部已满/新角色未学的证据限制，不能造候选或以失败替代成功。多技能批量、flag1、零消费、学习及重置保持原范围，未冒充完成。本任务无仅存在 worktree var 的必要产物，必要依据和复现步骤均在受版本控制的文件中，验收并集成后可按里程碑清理规则核查清理任务分支/worktree。
