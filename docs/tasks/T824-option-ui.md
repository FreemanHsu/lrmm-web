# T824 · 319 附加等级 1→2 正常 UI

2026-12-09。基线 `f4c405230b0c67ce684557525508fd674b50c729`；工作树 `/Users/jun/.codex/worktrees/t824/lrmm-web`，分支 `codex/t824-option-upgrade-ui`。有限实现与离线 JS 专项已完成，待 root 审核、集成及正常浏览器/实服验收；不等同已部署。

## 玩家入口及结果

复用背包现有材料、目标、预览、确认、取消入口及唯一 `/api/inventory/enchant` 意图。319 严格接受 `ordinary-option-upgrade-319-v1` 七字段能力：material_item319、target_items[201]、quantity1、option1、option_level2、random true。普通 319 完整八字段、count1..999、五附加字段0；目标仅普通单件201的1/1、duration/synergy/synergy_level0。5910、未附加、等级2与其它记录均不开319入口。

能力列表严格按875/311/319顺序校验；旧875顶层及旧875/311两profile快照继续可用，缺319能力不开放升级。材料切换清预览并移除不兼容目标；875/311间兼容目标保留且重新绑定所选材料能力。名称仍走 textContent。

预览显示消费1件、材料前后数量、1/1→1/2，以及失败保留、属性清除和永久销毁风险，不显示推测概率。四种 confirmed 回执分别显示升级成功、失败保持原样、装备销毁、属性清除且装备保留；confirmed仍要求实际材料/目标/C4三证，不本地修改背包。

319 result1后像1/2、result2原样1/1、result3空、result4完整0/0；四种合法预结果候选及矛盾诊断得以保留，不倒填成功。875/311遇result4只能保留合法旧后像的conflict诊断，不得pending/confirmed/unconfirmed接纳为正常分支；未知result5仍拒绝。冲突与未确认仍仅一次同步，不重发。epoch/stream/迟到HTTP/旧history/已发送取消的既有机制未改。

## 修改范围与验证

只修改：`web/equipment-enchant-ui.js`、`tests/js/test_equipment_enchant_ui.js`、本记录。

```sh
node tests/js/test_equipment_enchant_ui.js
node --check web/equipment-enchant-ui.js
git diff --check
```

全部 exit0；**34组 JS 通过**。原25组断言保留，新增9组覆盖三能力顺序与精确字段、旧快照、材料切换、319目标范围、完整记录错误、单件/999件四分支与三证不足、预结果合法候选、错误后像与未知C4、终态不回写、矛盾诊断及恢复历史、旧材料result4冲突隔离。既有六种证据顺序、代次隔离、迟到HTTP、取消与无重发测试继续通过。测试为VM假DOM，不冒充浏览器交互证据。

## 未验与归属

root负责普通319取得/当前配置核查、会话/通用反馈/公共HTML、实际正常浏览器交互及实服。未执行网络/API/SQL/Chrome/进程/凭据/配置/共享缓存操作，未创建var产物。真实取得、随机四分支、拒绝与恢复/重登/保存尚未由本任务验收；未扩大5910升级、其他option/level或自动连续升级。交付本地提交后停止，交由root统一验收集成和里程碑清理。
