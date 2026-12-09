# T964 · prepared28 本人有限 live 模式（待 root 审查）

基线1142355d；独立分支codex/t964-owner-speed-live。只扩既有 `tests/browser/test_self_effect_family_live.py` 的显式 `--owner-speed-prepared` 分支，旧T699/T841函数语义保持。子任务仅离线，不访问配置、SQL、网络、Chrome、账号或共享缓存，也不宣称实服通过。

新模式要求root显式 `--execute --gateway-pid <fresh-owned-PID> --output var/t964/actualNN`，输出必须全新。PID是root当次操作权声明，不替代root进程/加载代码指纹核对。历史offline594/旧epoch不能授权；正常登录选slot0/arlen1707后，以完整fresh003前像核20技能中唯一28lv3/allocated63、70MP/effect13/480000ms/CD25000可信能力、本人存活、三活动宠完整静止、当前完整66且12/13均空。当前实现为有限首批进一步要求fresh66全部效果空；不满足即零技能/业务写并正常关闭自有连接。

正常I打开技能、普通快捷栏绑定28到F1、F1本人预览取消零POST，再次F1预览，唯一普通 `/api/skill/self-effect` 请求。复用OwnedSession精确请求body/request_id/source哈希拦截和send_budget；正常成功全程仅login/select/self-effect/logout四POST，zone除entry100/105及空heartbeat外只增一个98。没有学习、分配、道具、移动、攻击、恢复或重试。

匹配当前epoch/request_id的confirmed收据须target=self/28lv3/expected70MP与三个observed标记；另复用现有原包解析验证相邻一次70MP下降、唯一本人28成功99(1)、唯一本人45开始28/13。原收据与原包证明先保存，再检查资产；匹配99后若资产异常同样保留failed原report/原包，不重发。正常硬刷新保持当前epoch、收据、资产和send预算，零POST重放，随后正常退出。失败/finally沿OwnedSession关闭；已发但未验证logout不重发。

完整资产复用owner_weaken_assets纯结构/投影，绝不把28传成9或10，也不复用其学习/经济规则。保护数量、角色/宠身份与归属、GP/SP、装备、完整技能、任务、经验、完整44/合成术及未知宠字段。只允许匹配同连接45改变主人28/13；其它效果保持。已知物品时效沿fresh前像bridge_ms计算有界下降；宠装备时效在本同连接模式精确保持。本人/活动宠自然回复仅允许同连接不低于上一观察且不超过max；此次主人MP下降必须有独立相邻70原包证明。所有跨epoch立即拒绝，绝不正常化宠vital回退。

不等待名义8分钟，不推算本地消失；若过程中实际45结束则按原包核对。恢复/保存由root另行零业务observer完成，不属于此模式的passed语义。攻击间隔、自然完整结束、覆盖/抵消、失败/14、原音画、Windows继续留欠项。

离线入口：`python3 -B tests/browser/test_self_effect_family_live.py --owner-speed-prepared --self-check`。窄测试覆盖错误等级/点数/能力、任意skill占12或13、部分前像、错误目标/epoch/request、缺三证、多POST/98/其它写、保护资产/经验、fresh时效与同连接回复边界、跨epoch拒绝及旧函数AST不变。有限验证（全部离线）：

- `PYTHONPATH=tests/unit python3 -B -m unittest -v test_owner_speed_live_driver test_self_effect_family_live_driver`：28项通过，新11项与旧17项；`var/t964/offline-tests-final.log`。
- 显式prepared模式`--self-check`：11项通过；`var/t964/self-check.log`。
- `git diff --check`：通过；旧模式函数AST逐项保持1142355d原样。

首轮`var/t964/offline-tests.log`的1个失败保留：测试误把相同绝对MP包重复当作第二次扣费，已改为第二次真实70MP下降；原解析允许相同绝对值更新的语义未改。测试fixture由已归档t928完整状态合成map003/追加9与10两已学行，并明确不是当前连接前像。

本交付仅待root审查。root另行核当次加载代码/PID/账号独占权并显式execute，方可形成有限实服结论。
