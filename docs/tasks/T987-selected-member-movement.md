# T987 · 原数字单选成员与73/74普通移动

基线788561ff；root负责公共API/锁/资格/页面/实服与集成。T986有限原合同正在收束，已核原73正文3B=73 x y（C41b9f0/Z80e1040→XHERO::Move80a1f60），74正文4B=74 activeSlot x y（C41c670/Z80e0f70→XBATTLE_HENCH::Move8092d90）。主人单动不调用宠Move；单宠不带owner。沿原75/76，等当前位置或已移动暂存时不立即回。原部分编组连续73/74非原子，本批只默认1..4单成员和反引号全队，原整队72不改。

## 子任务T987纯模型边界

GPT6Astra/high，独立codex/t987-selected-move-plan，规定worktree。只写gateway/selected_move_plan.py、tests/unit/test_selected_move_plan.py、docs/tasks/T987-selected-move-model.md；不改公共standalone/protocol/OwnerMovePlan。输入build_selected_move_plan(records,motions,actor)，actor精确{slot,generation,target}。复用owner_move_plan._participants既有严格完整当前roster验证，所选必须在其中（variant1不能选），slot0主人或1..3宠。目标严格u8二元list、不接受bool，独立精确payload73/74。不以宠HP/MP猜变体或放宽未知。

不可变计划含public()返回独立actors单行；matches(records,motions)重验整个有效roster身份/generation和selected身份，不能网络/计时/猜到达。不携带任何服务凭据/owner私有尾；不授权发送、配置和实服。测试原3B/4B精确编码、空槽/variant1/未知variant、稀疏槽、代次复用、重复或额外字段/bool/越界、输入不改与输出独立、旧72不变。

独占var输出，完成提交后停止。子交付仅待主审，无账号/网络/SQL/配置/进程/Chrome权限。root只有拿到完整原合同并审查后才接正常页面与公共请求；沿共享request_lock、最终写guard、pending与恢复，不伪造75/76/移动终点。

## root公共集成与有限验收

T986四原源/32窗口root重核；纯模型722bbafc→98cb1096，UI f6b5c4d1/2e17ec39→b73c932e/1267a679。新增/api/move-actor沿shared send_move，精确单成员73/74、整roster身份/原碰撞channel/生命/歧义目标最终guard。pet_move不能授予ownerproof。正常1–4/反引号控制地图点击和普通攻击，既有自动导航helper仍明确完整72，选择不是详情面板。

18纯+16公共selected、旧owner26/motion38、UI14/选攻击7/旧攻击40、正常Chrome16及root移动/桌面截图目视通过。T989修前finite6含3个缺口复现：死亡73、写前死亡、歧义返起点可能无ACK；现死亡/歧义均请求前及写前核，原失败保留。旧整队文案断言已保留原整队措辞并区分单成员，未删断言。细节evidence/t987-root；尚无真实73/74，不把合成75/76当实服。
