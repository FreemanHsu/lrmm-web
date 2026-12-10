# T1414 · 已证 pocket-origin3 → active67静止0 窄分类

新增`analyze-budget.py`，原`analyze.py`保持SHA **e301f0a4769bcc2ac94a6c8ed01222b2a51d0665ce2cf9fd6745607b382ad099**不变。新版本仍同一plan接口、原MP/timer/全部身份/正常关闭守卫，未修改公共实现、原failed或577执行源。未启动native/网络/UI/游戏；862/864事实来自root本轮通知，此处不替代其全资产独审。

唯一例外同时要求：W1原始origin storage=1、origin byte61=3；实际完整当前view storage=0、slot与本次固定映射一致、current budget为真int3；新原121B 67 storage=0/同active槽、byte61=0/parsed budget0；全部其它既有身份、装备及受限timer/原字节比较先后照常通过。只有此分支将budget从当前view相等字段暂时单列并允许raw offset61差异，不改raw或投影、不添加全局预算豁免。

新输出`budget_evidence`逐次列entry A/B、active_slot、真实sequence/at_ms、origin/storage、origin3/current3/native0、offset61、固定分类与证据路径。原active origin已有0/current0/native0继续严格一致；active origin3→0、origin3但当前0、2→0、3→1、错身份均拒。W1已fresh为active0时不得用历史pocket3重构例外。

依据：T618-current-history.md:16保留T616原failed及root/T622已验raw61的3→0；T270-pet-recall-confirmation.md:21明确pocket基础序列化H+4c与active67包装器B+4c1/夹31的区别；T129-pet-actor-integration.md:30–39说明8F继承budget、静止seed及BC/BD不携budget。T622-preparation-review.md与t616-root-verification-01.json给原独审/完整120B对比及budget边界。仅复用这条已证差异，不宣称新的移动能力或保存修复。

`PYTHONDONTWRITEBYTECODE=1 python3 var/t1414/check_budget.py`首轮8项通过：原strict失败被纯合成重现，新窄分类三宠A/B共6条、原0保持、上述各反例拒绝；timer仍使用原真实guard冻结函数。合成fixture不冒充862/864或未来native记录；旧日志和原分析脚本保持。`budget-SHA256.json`列新产物/来源指纹；完成本次有限补交后停止。
