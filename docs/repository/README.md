# 仓库交付索引 · 2026-12-12

最新阶段交接见[当前事实](../CURRENT.md)与[交接入口](../HANDOFF.md)。

## 第三阶段 · 成长、装备与宠物培养

`codex/growth-loop` 从 `f132f278` 开始，快进合入 `main`，保留截至 `a4383ea7` 的 21 个开发与验收提交，另有导航整理 `bb15157a` 和本次交付文档。玩家可从[成长与装备](../GROWTH-LOOP.md)开始。[阶段验收](../evidence/t1799-growth-loop/stage-acceptance.md)记录两轮练级、装备穿脱、合成失败与存档核对。[任务记录](../tasks/T1799-growth-loop.md)保留分支收尾时的状态与原始失败。

合入前复验通过 48 个模块的 633 项 Python 测试、10 项角色资源测试，以及 `scripts/test.sh` 中的全部 JavaScript 测试。测试使用本机原始资源和生成缓存。导航整理只集中管理按钮、步行与到达提示，新增合成师和龙猫区两组离线测试。此次复验未重新登录或操作实服资产。

## 前两阶段与历史资料

第一阶段的 19 个提交已快进合并并推送至 `main` 的 `da15968d`。第二阶段从该提交建立 `codex/combat-loop`，通过快进合并交付至 `main`。历史分支 `codex/1707-complete-client` 保留在 `e7bc532c`。

第二阶段保留全部 8 个开发与验收提交，另附本次交付文档整理。产品提交为 `61422afc`，[阶段验收](../evidence/t1798-combat-loop/stage-acceptance.md)提交为 `22507b2c`。交付前复跑 44 项 Python 测试和 5 个 JS 脚本，覆盖攻击代次、实服回包重放、成员移动、技能目标、页面布局与战中用药。此次整理未更改产品代码，也未重新登录。

- [历史瘦身和首次发布](GITHUB-PUBLISH.md)与[交付校验](delivery-validation.json)是当时结果。
- [第一阶段分支交付](DAILY-LOOP-DELIVERY.md)中的1dc5f096和“不合并”适用于合并前的那次分支发布。原始报告和校验不改。
- 旧提交查[映射表](history-commit-map.tsv)，默认测试按已有工具恢复查询别名。请保留原件、恢复包和八份回归依赖，避免重新引入历史大文件。
