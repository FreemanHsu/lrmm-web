# T1039 新模式交付复审

审查对象：专属树 `/Users/jun/.codex/worktrees/t1039/lrmm-web`，commit `18065f274eac64f8ad4947cd264c49454fdc5a6f` 相对 `1880cbf8` 的四文件差异。复审结束树干净，关键三份源码/测试与该commit无差异。本次没有修改主库或专属树、没有服务/网络/实服操作，只运行纯离线定向单测并写本文。

结论：除root已发现并准备局部修正的采集起点间隙外，未发现新的实质控制流或资产豁免缺口。建议按该有限修正集成；本报告审的是18065f27，尚未核修正后的新commit，不冒称最终根集成已通过。

## 一处已确认的有限修正

`finish_moving_target`用 `moving_target_before_confirm` 的bridge_ms/packet_counts作为原包核对起点，但18065f27的capture offset在 `confirm_moving_target` 返回后才记录。两者之间的审计包可能被漏采，receive counter closure会拒绝，属于保守误停而非假通过。

root提出只将新模式offset移至 `confirm_moving_target` 前、继续保留 `before.bridge_ms < received_ms <= result.bridge_ms` 过滤，方向正确：早取offset确保覆盖快照之后所有包，过滤保持不借快照前/后的包。旧mode无需改变。计数闭合不应删减。

## 控制流核对

- flag在输出创建前验证：只允许prepared/9/cast，排斥原owner-moving和stationary-only；原9/10主人移动路径不变。
- `prepare_moving_target_observation`只初始化一次deadline=monotonic+30；取消后再次调用不重置，confirm与Flow.once再次核剩余时间。每次观察资产/预算，不等待丢失所有权或readiness。无候选只等待当前只读窗口，不走walk/approach/pre-cast resync。
- 候选严格owner C=T、有效已报告位置；目标C/T严格非bool整数、C!=T、身份/revision有效。C/T两端8格是驱动的保守样本筛选，不是新增产品原规则。
- 正常UI第一次预览/取消零POST；取消后重新选fresh目标并创建第二次最终预览。最终对完整target、owner、owner eligibility、body及UI冻结epoch/MP/target identity/revision复核；同值revision变化、ABA、HP/目标变化、UI预览失效均零发送停止。不把新revision写回旧预览。
- `Flow.once`先登记attempted再click；HTTP失败、拒绝、未知均不清除。新模式预算只承认一条cast路径、一个98，拒move/resync/NPC/宠等业务；无二次cast分支。后端拒绝造成无98而HTTP已有记录时也只会保守停止，不补发。
- 新结果在原包读取/资产断言前保存实际operation/request/epoch；confirmed才核原99+MP，拒绝/未知/conflict不继续业务。错误分支还保存failure_observation，不用异常覆盖原终态证据。
- 新模式从finish直接返回，不调用recover_and_relogin；finally仅正常关闭（精确归属由root封装）。新结果均recovery_pending/root_review_required，CLI成功状态列表未扩，所以即使有限confirmed审查通过仍exit1。此退出码不能单独判定产品失败，也不能当完整恢复保存验收。

## B6审查边界

`review_moving_target_b6`未改原check默认行为，输入深拷贝归一化，原快照/报告保留。以下条件形成有限审查，而非通用经验豁免：

- 初始/确认前/结果/body同epoch；目标当前三字段及owner entity一致。当前目标消失或复用拒绝，跨entry拒绝。
- 40秒快照窗口，原RX按顺序和截止；审计opcode packet_counts差量闭合。原99恰一条且是同目标9成功；其他技能/广播、combat、重建/升级/生命周期或未知统计更新停止。
- B6每个实际actor最多一条、10字节绝对经验，必须严格增加且未达next_experience；当前快照必须逐actor等于已收到值，无B6者不许变化。允许实际actor子集和实际增量，无固定+300、旧XP或固定{1,2,3}。
- 有B6增长要求唯一同目标原6E死亡及结果目标status1/hp0；额外死亡拒绝。此处支持有限同窗口事实核对，不声称9独自造成数值伤害或所有奖励归因。
- owner MP只接受原BD03/0B首个精确−40、之后单调恢复、最终值与快照相等；其他BC/BD全部停止。归一化仅移除该已闭合MP变化。
- 所有宠原67完整120B在三快照逐字相同，包括经验37:45八字节、base/next等；其它actor stats全部相等。投影经验归一化后仍跑原完整check；GP/SP、包数量、原始字段、未知额外资产等未获豁免。活动宠HP/MP变化不会被B6路径放行。
- 同entry投影B6核同不等于新原67保存核同。返回明确cross_entry_verified=False、recovery_pending=True，不能用safe=True覆盖旧宠vital保存缺口。原学习流前件仍是当前窄scope，若不满足即停止，不补学习/经济动作。

## 实际验证

独立运行 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -m unittest test_owner_weaken_moving_target_live_driver -v`：12/12通过，1.114秒。覆盖唯一30秒窗、取消后fresh/ABA、只两次预览一次确认、禁止额外业务、失败不重试、终态保存、B6/MP截止与缺包计数、未知actor/升级/竞争证据、完整原经验字节保护、其它资产和跨entry拒绝。未重复交付方已报77项，也未执行浏览器/默认全套/实际服务。

root envelope已完成的22项探针不在本次重跑或扩展；本报告不改变其认证/关闭权限。
