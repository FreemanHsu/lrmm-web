# T1738 actual950审计与两代保存前像桥

actual950独立结论：`independent_actual950_zero_business_entry_verified`。原failed保留，原错误确为把“当前完整快照”强制等于原67保存值，未容纳入图期间自然BD。原67严格保存75/17成立，不是由之后BD掩盖低值。

## 原实际核验（已冻结旧组）

633个原执行文件逐成员SHA、8个外部opaque archive SHA全部核同。3HTTP全200仅login/select/logout，零召回、攻击、召唤、移动。原30行捕获/29 logical、65/CE各1未捕获payload边界保持；空尾、正常offline951/close950完整。

pre66 BC为75/17；新active67同样为Lv21/XP82869、HP75/MP17、max196/60。原67之后收到BDHP77、BDMP19，两条均在首个完整candidate2379487544.133916之前。首/末完整快照均77/19。新66全部主人字段、六原67、120B除既有budget61及96..99例外、库存18timer、技能/SP/44/quests等严格比较通过。

`audit.py`原样复现T1735错误，再用` saved948_entry.py `窄候选核首/末完整对象，没有裁剪raw、没有伪造早时快照。root原journal提取的安全事件按offset/end/SHA核同；全部6原67和2BD逐一绑定canonical PetLifecycle发布/current，pre66 BC仍仅前置通知。原报告、执行源和原T1735都未修改。

冻结旧组：`saved948_entry.py`、`pins948.json`、`audit.py`、`audit.json`、`replayed.json`（audit02成功）。其中audit写明当时释放待根，不后改。后到root接受与released951已由`release-binding.json`及未来pins独立绑定，不冒称本审查亲验现场。

## 两种用途明确分开

1. **旧保存证明/actual950 inspector**：`saved948_entry.compare_fresh(...)`仍固定948的原新67必须75/17、epoch>949。修正仅让它从该严格初值逐包解码原67之后active0 HP/MP BD，要求单调且不超过原max，再与实际完整current view及canonical lifecycle精确相等。后续BC/B6/B8等不能冒充自然BD。每只其他宠物仍全view等初值。完整资产比较只在副本中对这两个已证BD字段还原到初值，以核其余字段；原state/raw不变。
2. **下一次保存桥**：`reentry_assets.load_reference()/entry()/compare_fresh()`固定已审核actual950末态77/19；新原67必须直接77/19，epoch>951。固定root_actual950_zero_business_entry_verified、originalfailed、633原archive/report/raw、released951均必须精确pin，缺根接受则拒。此接口绝不把下一次原75/17加BD77/19当成保存77/19。

两个compare均保留180秒真实UTC/monotonic双钟/原包时界、完整owner/pets/inventory/skills/44/quests、零业务、当前身份/seed、无继承combat或pending。旧948缺死亡/第二settlement=false和健康债保留；950零业务重登不是补攻或补结算。

`entry_after_saved948.py`仅为旧actual950验证后的同entry延续；`entry_after_fresh.py`供下一future77/19桥使用。二者沿T1713机制，以**实际完整fresh当前值**为锚：actual950应从77/19继续，而不是造75/17锚点。未来若原67为77/19、首个完整快照已由原BD到79/19，则后续锚为79/19。

未来`active_origin_mapping.expected_hex`只是比较规范，当前950的origin仍保存原75/17，规范仅把已证BD后的77/19写入比较副本；不是已收到的未来67。不执行任何业务或健康恢复，T1734召回范围独立负责。

## 有限检查与原失败

- `python3 var/t1738/check.py`：actual950及10个有限检查通过。覆盖原67低HP/MP后BD掩盖拒绝、把77冒作旧75保存拒绝、BD下降/超上限、BC替代、未知raw、额外command，以及实际完整77/19锚后合成BD79。
- `python3 var/t1738/future_check.py`：3个明确synthetic未来检查通过；严格新77/19成功、旧75/17后BD掩盖拒、未来77→79后同entry81成功。无真实未来声明。
- `check01.log`首轮失败是合成BD插入时间早于输入数组最后一个真实远端包，原前稿保留。改用已存在的实际最后完整快照（仍77/19）作为延续锚，`check02.log`通过；不裁剪/重排原行。
- 最后只修未来模块首行说明（旧948描述改950），同步continuation依赖SHA；行为未变。旧组未动。

`pins.json`按原源列表提供闭包与外部opaque引用；不嵌套执行tar、不依赖未来可变的成长三模块。root应使用最终future文件SHA，不能沿首次文案修正前SHA。diff、logs、checks与manifest均保留，仅var/t1738产物。原failed不改；最新950以后的保存、全生命债、Windows未验证。冻结停止。
