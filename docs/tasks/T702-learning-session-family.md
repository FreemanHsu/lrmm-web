# T702 NPC267 可信技能学习会话参数化

隔离基线 bd72849，分支 codex/t702-learning-session-family。只修改技能学习会话、其专用 unit tests 和本记录；root 负责配置 provider、普通菜单策略、UI、公共接线及实服验收。不依赖 T700 未提交文件，无联网、实服、SQL、Chrome、配置或共享缓存操作。

新增内部 `_skill_learning_paths()` hook，默认仅 `{1: PATH}`，保留旧 `PATH=(1,53,72,82,121)`。root 可按其原证与当前配置审核结果覆盖精确 skill→tuple 映射。HTTP 字段、candidate 和 operation 字段形状均不变；客户端 skill 仅与当前已绑定候选核对，不直接选 profile。最终 choice201 仍只走独立学习意图，未改普通 NPC policy。

真实 DialogSession request/received 连续推进候选前缀：同上下文、NPC 实例/位置及 revision 下，完整连续且唯一的路径才绑定 skill。共用前缀、跨分支、跳页、旧 revision、重复完整路径歧义均无候选。路径映射在打开菜单时冻结，推进、回执、预览、实际连接写锁及等待经济结果时重新核对；配置变化后须重新进入菜单。学习费用只从绑定 skill 的可信 profile 读取，沿原完整资产前像冻结，并在写锁及待结果期间复核。原 prerequisite_group=0 限定保留，不泛化前置规则。

仍只发送一次原 A6(npc,201)，要求写入屏障后的实际 46、BE、49 和对应 A7 全到齐才确认；49 仅投影 skill/level/allocated_sp，未定义尾四字节丢弃。不同 skill49、资产/上下文冲突保守恢复；等待写锁变化零写入，发送后未知不重发，重入保留旧未确认收据，不用新完整快照补旧 ACK。已学 skill1 不再阻止按可信原路径学习 2/3/7。

离线 fixture 注入四条已确认路径：1=(1,53,72,82,121)、2=(1,53,74,83,121)、3=(1,53,72,84,121)、7=(1,53,72,88,121)。测试费用刻意使用不同的合成 GP/SP，验证会话确实随绑定技能取配置；这些费用不作为原版或当前服配置证据，也未写入生产 provider。

验证：

- `python3 -m unittest discover -s tests/unit -p 'test_skill_learning*.py' -q`：77 项通过，其中原会话 43 项和新增族会话 16 项；覆盖四路径公开字段、49 未定义尾丢弃、已学1再学2/3/7、三经济证据加 A7、取消/关闭、未知恢复与同编号不重发、跨分支/旧revision/伪造skill、配置漂移及写锁变化。
- 对话 17 项、NPC 会话 12 项、技能分配会话 36 项回归通过。
- `git diff --check` 通过。未跑全默认、浏览器或实服；此交付不代表新增技能已开放或完整验收。

开发中发现 JSON 专用 strict_equal 不接受内部 int→tuple 映射，已改为双方严格验证类型后的映射相等比较；原保护使用 JSON 严格比较不变。无独有 var 产物，无待保留实服材料。提交后停止写入，等待 root 集成和里程碑清理。
