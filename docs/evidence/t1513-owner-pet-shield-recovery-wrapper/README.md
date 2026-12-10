# T1513 · 已完成7/5的零业务重登/恢复候选

仅候选，未来安装名 **var/t1516_completed.py**。runtime/lease/output均T1516，当前文件为`var/t1513/completed_wrapper.py`。未import或运行任何wrapper、attest、prepare、execute，未产生租约/新entry/恢复；只读取实际888原件并用纯reducer离线重放。8组窄检查通过。

## 实际前像与严格边界

T1509已根审原report：唯一915→865及匹配99；最后完整`before_normal_close`为888，主人MP **887**，active0 HP13276/MP295，active1/2 MP747。75条原RX，实际尾**为空**。loader从原状态/原包计算并核根tail，不合成尾后完整状态，不将887替换为915/865或预测909。

固定root audit/released889/完整close888、原603 source archive SHA和offline-after；所有原执行快照及实际dispatch前像通过公开7/5守卫重放，原双证调用公共`owner_pet_positive_proof(...skill=7,level=5)`。不重放业务。T1512实际audit已出现，候选现固定其实际SHA，核`independent_owner7_pet_first_cast_verified`及相同report/raw/archive，保留`complete_transitive_import_runtime_pin_verified=False`。原603归档缺7个传递导入tools，当前Git相等不能追认旧runtime冻结。下一T1516显式纳入这7个真实tools路径、当前SHA及HEAD blob校验，仍需root最终接受独审并固定pins。未改原report/source_count。

`predecessor.load_reference()`返回原T1489兼容形状：

- `report`：原真实888报告；
- `constructor`：真实最后完整状态、全部75RX、真实clock_end、原clock_start→clock_end UTC在线区间、**实际7/5 public receipt**；
- `tail`：真实空尾独立证明；
- `retained_owner_mp_gap`：原877→899/+22未闭合债；
- `reference_sha256`：固定原证映射。

历史收据只允许这次7的`prior_session=True`或None，旧2不能替换新前件。新66主人必须严格等于真实887尾；若出现未被旧客户端观测的回复，沿原门失败，不能借已知+22解释放行。活动宠生命差异仅沿未改T1482逐字段显式诊断，全非vital/budget/raw120B允许offset、三3709 type1/nine inventory timers/type2长墙钟不扩大。

## 唯一必要资产适配

`completed_assets.py`继承原T1482 `CompletedOwnerPetAssets`：

1. 构造器额外限定实际receipt skill7/level5；
2. 仅覆盖 `_adopt`，实例化公开`OwnerPetPositiveAssets(...skill=7,level=5)`，随后将其HTTP门接回原完成态 `_http`。

原 `compare`、bridge/recover/observe/tail、零业务HTTP、两实际online区间、主人新66比较均为原函数对象，不复制或改写。旧T1482的自然尾函数只处理原包自然变化，不依据旧2发送参数；本候选不用其旧880 loader。

## 外壳复用

沿已审T1489→T1422 LearningOwned→原RootOwned的认证/归属/自动恢复只cleanup/close竞态修复。state/snapshot/prewrite AST与原T1489相同；只替换前像、资产类和T1516/deployment路径，run末增加明确债务字段。

正常范围：login/select→同entry硬刷新零POST→唯一现有resync→正常close，180秒。禁止7/2施放、学习、分配、移动、购买、召唤/召回；只有原5个HTTP白名单，完成正常路径4POST。实际resync仍先asset gate再write，保存pre-resync原snapshot；必须捕获真实完整old-close且尚无新66的HTTP观察边界，记录同host bridge_ms映射UTC。新66需在该观察边界之后。没有捕获就停止恢复验收并正常cleanup，不猜精确socket关闭时刻。

当前前提是已核offline889；未来执行前仍由既有loading.local实时验证T1507目的/加载源/自有进程/现场，再与原terminal完整稳定字段比较。历史gateway42729/ssh42728不当作当前授权。新部署或新entry导致不同，root须另核；候选不绕过。

## 执行源与历史tar分开

原T1509 `execution-sources.tar.gz`为64,088,113B，固定SHA `5ef383a12181e71d58fb7d640ee30a86786a6df58ef826ec5eaddfc07f142ebe`。保留原路径，loader和每次`sources()`都核实际字节SHA，但`source_hashes`/新执行tar仅排除pins中后缀`.tar.gz`的历史不透明证据文件。代码、JSON、原RX和pins文件自身全部继续冻结。

新report额外保存`opaque_evidence_sha256`。后续根审必须：

- 新执行tar成员集合精确等于`report.source_sha256`，逐成员SHA核验，不能再把不透明历史tar算成缺失源码；
- `opaque_evidence_sha256`必须精确等于已pin的历史tar子集，逐路径核文件SHA，与loader固定EVIDENCE SHA一致；
- 当前`sources()`仍会拒历史tar漂移；现场后/释放前应复核该子集及pins，不把排除打包等于排除完整性验证。

这不改任何旧运行包或旧审计规则；只是下一次执行源归档避免机械嵌套翻倍。未来审计未实现于本项，不宣称已完成新归档/恢复。

## 验证与残余界限

`check04.log`8组通过：真实888全部快照+75RX+空尾；方法对象原样继承；公开7守卫真实前像构造；auth允许/cast拒绝；新7历史精确/旧2拒绝；恢复门AST相同；原887新66门不变。

首轮`check01.log`保留：测试误把已明确新增两项债务report字段的`run_completed`整个AST要求原样，导致测试断言失败。未发生reducer失败或业务执行。第二轮只收窄该不成立的测试断言，产品候选未为测试放宽。`check-before01.py`保留原测试。

未来fresh/恢复可能仍因887前像或其它真实资产变化停止；候选不保证实服通过。effect、persistence和全局vital修复始终不声明；完成态reentry/recovery仅在实际全门通过后报告。root负责独审、pins、安装、正常执行和释放，本候选没有现场权限。

## 传递导入差异追加

T1512实际发现的7个`tools/check_*`精确清单在`predecessor.IMPORTED_TOOLS`；`tools-git-check.json`记录本次当前HEAD逐Git blob/文件/SHA相同。sources()逐项检查并显式加入，不泛扫全tools。纯reducer检查导入轨迹中未发现这7项以外的tools；wrapper本身未导入，因此不冒称覆盖所有运行分支。独审原审计和这些代码全部进下一source闭包。`completed-wrapper-before-import-closure.py`及`predecessor-before-independent.py`保存追加前候选，不重写原实际记录。
