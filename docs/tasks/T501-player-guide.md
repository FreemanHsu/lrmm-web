# T501 玩家操作指南修正

2026-12-08；基线41ccbbd，工作树 `/Users/jun/.codex/worktrees/t501/lrmm-web`，分支 `codex/t501-player-guide`。仅修改 README.md 与本文档，不改生产代码、历史 VALIDATION 或证据。

## 交付范围

收束正常启动与操作说明：更正登录按钮名，明确地图点击移动与工具栏入口；补齐仓库数量预览、确认、取消和恢复，更新药水、装备穿脱、出售、召唤收回、卷轴及NPC付费复活、已接入技能入口。删除把旧角色资产当现状的叙述，不扩展完整攻略。

普通8115仅声明数量UI、配置及会话已接；T499实服尚待，不宣称完成。NPC付费复活仍无实际收费验收；装备、商店、技能等逐项保留已证物品/技能和有限实测范围，不推广为完整系统。

## 有限核对依据

- [CURRENT](../CURRENT.md) 与 [FEATURES](../FEATURES.md)：C03/C04/C06、D04/D09/D10、E03–E05/E07/E09/E10、F07。使用当前汇总和既有有限证据，不重新研究原协议。
- UI文案：`web/index.html`、`character-selection-ui.js`、`character-creation-ui.js`、`gameplay-ui.js`、`storage-ui.js`、`equipment-ui.js`、`shop-ui.js`、`shop-sale-ui.js`。普通装备三候选核 `gateway/equipment_session.py` / `equipment_profiles.py`；仓库地图与物品资格核 `gateway/standalone.py`；付费复活等级范围核 `gateway/pet_revive_price.py`。
- 既有实服记录：[召唤收回](../evidence/t359-pet-management-live-01/README.md)、[出售](../evidence/t379-shop-sale-live-01/README.md)、[9004穿脱](../evidence/t392-equipment-live-02/README.md)、[受伤药水](../evidence/t398-injured-potion-01/README.md)、[学习与SP](../evidence/t436-run-01/README.md)、[回避术](../evidence/t451-evasion-02/README.md)。这些记录各自保留未验边界，未把旧失败报告改成通过。
- 仓库：[T471正常存取有限主核](../evidence/t471-root-verification.json)、[T474硬刷新有限主核](../evidence/t474-root-verification-02.json)、[T494配置核验](../evidence/t494-root-verification.json)、[T495数量UI](T495-storage-quantity-ui.md)、[T496当前会话集成](T496-storage-stack-session.md)。T471/T474整体原报告仍failed，README仅复用根核确认的子范围；5904中断恢复与扩容使用FEATURES已汇总的T477/T482/T483/T489结论，不重启验证。

## 验证与交接

已验证README的7个、本记录的13个相对文件链接存在，31处引用按钮/面板文字与当前UI匹配，`git diff --check` 通过。纯文档修改不重跑生产回归或实服测试；无网络、API、SQL、凭据、进程或资源缓存操作。

所有独有成果仅在两个跟踪文件，无var或临时目录必要产物。提交后停写供root集成；每里程碑由root核验停止使用、补丁等价或实际集成记录、无未保存成果后归档并清理任务worktree/临时分支。保留main、主集成、用户及活跃/待验收成果，不推送或改写历史。
