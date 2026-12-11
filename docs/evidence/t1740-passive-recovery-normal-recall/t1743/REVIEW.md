# T1743 · 固定952六口袋末态到未来023严格入口

已冻结纯适配，未发生未来登录。仅复用私有加载的 `var/t1682/reentry_assets.py` 六口袋完整entry/跨entry `_protect` 比较；替换它的 `load_reference` 为本次固定952证据，不调用旧931历史loader，不造认证/执行驱动，不修改原952/950/948材料。

固定末态是主人023/(177,140)、Lv20/XP75039/GP10925871/SP3/HP73/MP15；普通208在pocket1、Lv21/XP82869/HP121/MP60/max196/60/budget3。其余五宠、完整18库存/时效、技能/44/任务及主人全部字段保留。未来epoch必须>953；**原新67必须直接121/60**，不能低值后BD补足，也不能把121预测成182。保持原120B仅96..99已证例外与原双clock180秒边界，无新生命/预算/时效容差。

## 实际前像的有限重放与信任边界

`load_reference()`逐SHA核原report/raw/root-audit/replayed/释放及纯依赖，流式核原642-source tar与9个历史opaque tar。原执行status仍 `observed_requires_root_review`。root接受状态明确为 `root_actual952_passive_recovery_and_normal_recall_verified`，全资产/运动/正常召回与released953强pin。

这里复用root完整被动恢复/运动验收边界（7个growth proofs、2个prewrite、21个被动观察、一次真实HTTP登记），不机械重做root完整审计，也不把召回当战斗：四HTTP仅login/select/recall/logout，无新summon/attack/move/B6/B8/BE/伤害包。642执行源闭包由已pin root审核与原tar证明；本模块不要求与保存比较无关的未来 `fireball_growth_once.py` 仍等旧磁盘SHA。

本模块独立从252原RX复核：

- 实际dispatch完整source与HTTP/body/cycle相同；生产PetLifecycle在写前和末态完整重放。
- 写后生命事件严格为等值完整BC →53→8E→新67。BC14stats+synergy逐值等于真实写前121/60，新67就是末口袋origin；生产 `positive_lifecycle` 证明confirmed及首空pocket1。
- 其它五宠完整记录不变；末全资产等真实召回后完整快照。
- 原66完整owner等末owner；原68完整18库存、43/44/4A/46逐值等末状态。
- 全RX计数仅原已证65/CE metadata各1；真实command只有100/105/140各1。
- 末完整snapshot之后tail为空；offline953/completeclose952、三个roles、无pending/latest/连接完整核同。

这不是本任务独立认定未来存档通过。948缺6E/第二结算未接受以及全局生命回退债仍保留；952这次被动BD恢复和正常召回不能替代那些结论。

## 接口与来源

- `PINS`：32个固定源/证据路径SHA。
- `EXTRA`：当前模块/pins及非opaque固定依赖，供root完整执行闭包收录。
- `OPAQUE_EVIDENCE`：本次原tar加9个历史tar共10项；只固定SHA，不嵌套归档、不import、不递归展开历史。
- `load_reference()`：返回真实末state/全部rows/owner/空tail/online_interval/offline_epoch/真实recall_proof及prior操作历史；无伪快照。
- `entry(state, rows)`：当前完整023六口袋零业务entry，加固定主人与208严格值。
- `compare_fresh(fresh, rows, *, current_start, current_fresh)`：同原严格完整比较，返回prior_epoch952/无位置例外及全资产证明；不签发权限。
- `equal`、`fixed`、`fixed_bytes`保留root可组合入口。

## 有限检查

`load-01.log`首轮通过实际原件绑定、完整召回/端点/空尾。`check-01.log`首轮通过12个明确synthetic future例：一正例；HP120回退、无证据HP182、低新67后BD、未知原byte95、错map/cell、低新66 MP后BD、主人HP下降、68时效变化、额外summon写、非forward epoch均拒。输入始终不变。公开未来例是离线构造，不称实服新67或保存已核。

本批没有检查失败；没有修改公共/Git/缓存、认证/现场/网络/SQL/浏览器。运行源和pins冻结后停止，root负责后续独占使用。
