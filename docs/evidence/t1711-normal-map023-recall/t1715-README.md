# T1715 — 绑定确认召回的同值 BC 窄候选

结论：原实际942使用执行原helper可精确复现 `Recall-only active208 changes require natural BD`；候选完整重放严格939→942初始180桥、同entry BD182、真实两前写/HTTP登记、53/8E/67召回与最后完整候选快照均通过。原report仍failed，未修改或重发任何实际动作。这是验收helper缺少原合法召回BC分类的修正，不是产品协议/服务器修复。

## 具体原包与允许边界

实际原active0 BC在2376137311.69525：
`bc0000001c001000280030000400040005000f000c00b6003a00b6003a0000`
其后原53在2376137329.327666、8E在2376137331.219916，随后完整新67。gateway/pet_control.py `parse_pet_control`按exact31B解析完整14×u16和synergy；本BC的所有14stats及synergy精确等recall.body.expected_source和此前实际BD后的状态（HP182/MP58）。BC不含预算字段，预算/其它原记录仍由现完整PetLifecycle/PetRecall与资产比较保护。

候选只改变fireball_growth_assets.py：将recall_only生命门移到本次`_pet`完整确认之后，再审全部initial→current原包。仅满足以下全部条件的active0 BC被接受：

- 存在本次已confirmed recall（本次check的纯候选proof，或后续complete复用已接受recall）；原before/body必须经原_pet与positive_lifecycle证明。
- 实际BC时标严格晚于recall.before且不晚于recall.after，同epoch；该完整原行精确存在于该recall.proof.raw，并在唯一原5300之前。
- 原生产decoder解析成功，active0、全部14stats等已逐BD单调累积当前值，同时等冻结body源stats，synergy同源；最多一条此BC。
- 此后仍必须通过原full assets/raw/SSE、command counts及MotionLedger。实际HTTP/body/dispatch.before登记和源generation由原完整motion/positive_lifecycle重证，未新增未经证明的成功标志。

日常prewrite/观察没有confirmed recall时BC仍拒；区间前后BC、重复BC、属性/生命/synergy变值均拒。所有BD下降/溢出门保持。未发布ledger前失败不留下accepted recall。默认非recall_only分支保持原行为；原完成态后新的BC不会被历史区间吞掉。

## 交付与检查

- `fireball_growth_assets.py` / `candidate.patch`：待root安装的唯一候选。
- `fireball_growth_assets.executed.py`：从本次execution-sources.tar.gz成员读出的原字节，并核等report.source_sha256及当前公共原helper；无tar解压副作用。
- `original-reproduction.json` / `check01.log`：精确原失败复现与首轮3组通过。
- `actual-corrected-proof.json`：8个真实完整proof（原4个root_growth_checks逐值相同、两prewrite、召回、最后完整current），含原strict fresh桥、真实entry_after_fresh、recall原证及最后完整快照。
- `gate-negatives.json`：针对本次原BC的7项明确synthetic反例：无recall、重复、改非vital stats、改synergy、区间之前/之后、53之后。调用从候选AST提取的同一门，不另写平行分类器；不是这些变造包实际发生的声明。
- `check02.log`：追加旧T1641 prepared003与T1647普通默认实际proof逐值相等，最终4组通过，无本候选新失败。

复现：`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1715/check.py`。不import根执行入口、不运行认证/浏览器/现场。

## 实际边界

最后完整root_failed_current时间2376137907.378916后的两条原remote78保留在corrected输出tail，未伪造含尾新快照，本任务不额外声明全世界尾状态保存。根完整close/offline943与租约释放仍由root独立审计；不把候选proof当整个原run passed，不关闭宠生命持久化债。实际原请求只login/select/recall/logout，无新召唤/攻击，正常召回已发生，任何后续均不得重放。
