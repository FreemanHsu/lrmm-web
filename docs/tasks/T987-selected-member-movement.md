# T987 · 原数字单选成员与73/74普通移动

基线788561ff；root负责公共API/锁/资格/页面/实服与集成。T986有限原合同正在收束，已核原73正文3B=73 x y（C41b9f0/Z80e1040→XHERO::Move80a1f60），74正文4B=74 activeSlot x y（C41c670/Z80e0f70→XBATTLE_HENCH::Move8092d90）。主人单动不调用宠Move；单宠不带owner。沿原75/76，等当前位置或已移动暂存时不立即回。原部分编组连续73/74非原子，本批只默认1..4单成员和反引号全队，原整队72不改。

## 子任务T987纯模型边界

GPT6Astra/high，独立codex/t987-selected-move-plan，规定worktree。只写gateway/selected_move_plan.py、tests/unit/test_selected_move_plan.py、docs/tasks/T987-selected-move-model.md；不改公共standalone/protocol/OwnerMovePlan。输入build_selected_move_plan(records,motions,actor)，actor精确{slot,generation,target}。复用owner_move_plan._participants既有严格完整当前roster验证，所选必须在其中（variant1不能选），slot0主人或1..3宠。目标严格u8二元list、不接受bool，独立精确payload73/74。不以宠HP/MP猜变体或放宽未知。

不可变计划含public()返回独立actors单行；matches(records,motions)重验整个有效roster身份/generation和selected身份，不能网络/计时/猜到达。不携带任何服务凭据/owner私有尾；不授权发送、配置和实服。测试原3B/4B精确编码、空槽/variant1/未知variant、稀疏槽、代次复用、重复或额外字段/bool/越界、输入不改与输出独立、旧72不变。

独占var输出，完成提交后停止。子交付仅待主审，无账号/网络/SQL/配置/进程/Chrome权限。root只有拿到完整原合同并审查后才接正常页面与公共请求；沿共享request_lock、最终写guard、pending与恢复，不伪造75/76/移动终点。
