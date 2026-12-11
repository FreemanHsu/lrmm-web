# T1705 — UI准备后冻结召唤/召回完整前像候选

仅供root审查安装后续正常周期；未修改公共代码、Git或实际记录。当前活动208的prepared recall属于另一任务，不能把本候选当已执行修复。

## 确认的原失败

`var/t1703-growth01/report.json` 原status仍failed，实际请求只有login/select/summon/attack/logout，无recall。原939召回前观测2374823559.365708的active0 HP178；真实 `bd000ab400` 在2374823795.953083更新HP180；root_failed_current 2374824971.204458完整前像HP180。两份六宠完整记录分别通过生产`preparation_lifecycle`原包重放，包含generation、projection_revision和origin，未改原JSON。

`original-reproduction.json` 用提取的原pet_action和完整原记录复现 `Current full pet prewrite selection differs`，0次写。这里只复现guard输入与严格全source不等，不声称重新运行实际root外壳。

## 最小差分

候选 `fireball_growth_once.py` 仅改变嵌套pet_action：

1. 保留原输入为 `before_{kind}_ui_prepare_candidate_unvalidated`（record继续走原OwnedSession.snapshot）。
2. 完成原panel/select/preview。
3. 读取真实x.state，先保存新 `before_{kind}_candidate_unvalidated`，严格context；从该完整观测构建原expected body，执行既有完整hooks.check。
4. 原click/arm/dispatch/HTTP200/body/receipt/原包wait全部不改；任何异常不重试，不补发。result[kind].before使用这份新观测。

保留 `checked('before_'+kind,before,before,expected)` 的原接口。GrowthAssets对before_summon要求该自边界；它仍从self.previous检验完整raw/SSE前缀，并在非业务阶段将self.previous→after交给MotionLedger（当前公共源286/288、398–405行）。这不是把新快照当fake fresh，也未用新快照重置guard。root真实dispatch.before登记代码完全未改；后续summon/recall原操作before仍可早于实际dispatch，由既有accepted边界组合校验。

## 有限检查与限制

执行：`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1705/check.py`。

`check02.log` / `check-result.json` 9项通过：实际六宠双前像与唯一BD、旧顺序准确arm失败、候选UI后刷新完整source并保留原前像、arm源变化拒绝、dispatch projection变化拒绝、完整hook失败零写、新epoch零arm、召唤同样UI后读取、AST除pet_action外全同。全部只有一次尝试。

UI、HTTP及wait_operation为明确合成替身；生产context/strict_equal/实际PetLifecycle被实际调用。未重跑整套GrowthAssets+MotionLedger+root真实浏览器组合，不把替身checks宣称完整资产或HTTP验收。旧check01是首轮8项通过记录；check02增加精确原arm失败断言成为9项，未覆盖原日志。没有本候选检查失败。实际failed的来源SHA与失败事实保存在manifest及原复现。

root安装用 `candidate.patch`（目标tests/browser/fireball_growth_once.py），应先核before源SHA；未自动应用。原公共源检查结束时仍与 `fireball_growth_once.before.py` 字节相同。
