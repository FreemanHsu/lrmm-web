# 多人世界和独立部署候选版验收

[17 项决定和验收条件](../prompts/S7-S8E.md) · [v0.3 基线](S2-S6.md)

从 main 40c5cf93 在 codex/server-s7-s8e 按阶段交付到 v0.9。目标包括多人社交、成长与资产、全内容对账、原生候选部署、跨设备访问、空库恢复和新一轮 120 分钟单人净活跃综合验收。1707 完整保留，新世界不导入旧账号、存档和经济。现有试玩目录和并行分支不参与。S8-F 另决。

|阶段|负责人及文件|验收矩阵与阶段记录|状态及提交|
|---|---|---|---|
|S7-A|social 负责 store/007.sql 与 social*.go，social_web 负责 remake-social.* 及单测，主会话负责其余接线、进程、浏览器和提交|[三身份社交、消息及隔离](s7a/ACCEPTANCE.md)|fa9e4cad 社交通过，组织撤权另见后续联测|
|S7-B|growth 负责成长模拟、队伍和浏览器，social 负责宠物，social_web 负责面板，主会话集成|[四模板主宠曲线、七身份队伍、权限与断线交接](s7b/ACCEPTANCE.md)|98cd8447 七身份和双人专项通过|
|S7-C|social 存储、social_web 贡献、growth 浏览器、主会话结算集成|[贡献窗口、守恒、重放与产出](s7c/ACCEPTANCE.md)|616c1f5b 三人两轮及重启通过|
|S7-D|social 事务、growth 绑定和浏览器、social_web 面板、主会话接线和对账|[报价、绑定、并发、断流与对账](s7d/ACCEPTANCE.md)|559e63f1 三人含核心成交及重启通过|
|S7-E|social 存储、social_web 面板、growth 浏览器、主会话联测|[公会角色、退出、解散、连贯多人流程](s7e/ACCEPTANCE.md)|d89ca188 三身份连贯验收通过|
|S7-F|social 造数、social_web 负载客户端、主会话监控与实测|[分级容量、慢订阅、资源与长尾](s7f/ACCEPTANCE.md)|fe2a3d17 150 人短测通过，200 人触发停止条件|
|S8-A|growth 负责清单、social 存储、social_web 后台页面及浏览器、主会话发布集成|[清单、管理、版本发布与回退](s8a/ACCEPTANCE.md)|fa6e07fb 三角色两玩家、重启通过|
|S8-B|growth 成长和战斗、social_web 地图、主会话任务与集成|[五段成长、职业、任务及 18 门](s8b/ACCEPTANCE.md)|846ac3b3 双新号实走和 6 个边界样本通过|
|S8-C|growth 逐项对账、social_web 首领用例、主会话联测及客户端差异|[地下城、首领、201 图和两线差异](s8c/ACCEPTANCE.md)|db3bd37a 两组三人及四首领实战通过|
|S8-D|主会话集成，social 归档、social_web 控制脚本|[权限、部署、局域网、私网及运维](s8d/ACCEPTANCE.md)|7b444a17 本机、mini、双通路、自动拉起与独立恢复通过|
|S8-E|主会话负责升级、浏览器、恢复和核算，growth 与 social_web 交叉复核|[三端长测、升级、两次恢复、回退和建议](s8e/ACCEPTANCE.md) · [覆盖](s8e/COVERAGE.md)|a8522573 净活跃 121 分 17.495 秒，重启、三人重登及全库比对通过|

**v0.9 验收通过，建议保留候选，暂不切换正式写入。** [试玩及建号](../README.md) · [候选部署与运维](../deploy/README.md) · [首发路线](s8b/ACCEPTANCE.md) · [S8-E 复测命令](s8e/README.md)。执行 `git log -1 --format=%H -- server/acceptance/s8e/ACCEPTANCE.md` 定位最后一阶段。mini 保持候选运行，本树临时测试服务已停。正式空库、旧服最终一致快照、异机备份恢复和实际主机容量待 S8-F 决策。未切换、未退役旧服、未推送。

每次接续先核对 git status、git log、工作树内 var/s1 的进程归属和最新验收报告。每阶段用 server/s1 test 验证独立 PostgreSQL、Go race、HTTP 与 SSE，再跑 Node、Chrome 及阶段专项。开发树专项在 18872，仅用本树 var/s1/e2e 和 var/s1/test。S8-D 与 S8-E 另用新建的独立安装根、恢复根及 18874–18876，三者各有独立控制和集群校验。完整命令及实测结果按阶段记录，未执行项保持待验。跨阶段共用文件由主会话集成。
