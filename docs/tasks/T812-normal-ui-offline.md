# T812 · 正常附魔311与宠物拖放离线浏览器检查准备

2026-12-09，基线主库 `86fc0a8`，共享主库定界编写。仅修改 `tests/browser/test_equipment_enchant_offline.py`，新增 `tests/browser/test_pet_pocket_drag_offline.py` 与本记录。生产接线、资源发布及Chrome执行由root独占；本任务未提交。

## 附魔311正常入口

保留T797现有875完整检查，在原正常背包材料/目标select与预览/确认/取消按钮上追加311普通记录。种子同时调用生产 `enchant_capability()` 与 `enchant_capabilities()`，不伪造可用能力。311/201展示随机失败、永久销毁和必耗材料风险；311/5910只展示已支持的失败保留分支；取消零POST。

新增result2保留、result3销毁两条合成三证路径：双击唯一六字段POST、源完整前像与无乐观资产修改；材料增量加结果不足以确认，目标增量也不自行补终态；显式当前operation确认后核对材料减一及正确装备状态。正常共享背包与附魔面板文案都必须描述失败分支，不能落入整堆移动文案。晚到HTTP pending不倒退终态。另补311 conflict保锁，以及新epoch只读history不被旧HTTP、旧epoch或旧stream升级为销毁成功。

## 宠物正常20格入口

复用归档完整合成宠物 `tests/js/pet_pocket_move_rows.json` 和T774历史世界外壳，通过原 `LiveConnection.sync/event` 与root既有 `configurePocketDrag` 接线；不调用configure、不增加替代UI、拖放事件模拟器或新script。

手势复用T744 native mouse down/move/up方式，操作正式 `pet-pocket-grid` 原20格。空槽预览整只移动、占用槽展示双方完整名，检查root回调把焦点送到既有显式确认。覆盖取消、面板收起、Escape、源/占用目标权威前像变化、恢复旧前像不复活、同epoch完整同步失效。显式双击确认仅一个完整六字段 `/api/pets/move` 合成POST，无乐观口袋变化。已发送后收起/Escape不撤销；owner_pets只更新位置，显式pet_operation才确认。晚HTTP pending不倒退终态，记录真实native MIME事件并检查pagehide清理。

## 种子、隔离与来源

两个脚本均使用共享 `offline_page.run_page`，由其限制静态GET、阻断fetch/XHR/WebSocket/EventSource/API并记录当前生产静态资源及额外输入的SHA256、提交、截图与清理结果。T774只作历史形状种子，不声称历史资产当前有效。宠物脚本移除历史active motion并使用完整合成口袋记录，owner revision和事件结构遵循生产校验。

两个脚本显式从 `MAP_WORLDS[同map]` 当前公开资源重建完整合成碰撞schema，包括原始flags/metadata字节与 `MapCollision.resource` 源图指纹，再走生产校验；没有只改历史hash、关闭校验或改写资源。种子与报告明确此为合成地图authority，不能当真实服务器碰撞证据。

## root运行与验收边界

本代理仅完成Python AST解析与限定文件 `git diff --check`，均通过；未执行Chrome、网络、API、SQL、实服、进程控制或缓存生成。未调用两个脚本，也未把编写完成标为浏览器通过。root待共享生产源码和静态资源稳定后，顺序运行到新的专用var目录，例如：

```sh
python3 tests/browser/test_equipment_enchant_offline.py --output var/t797-enchant-browser-t812-01
python3 tests/browser/test_pet_pocket_drag_offline.py --output var/t812-pet-drag-browser-01
```

附魔保留原T797输出前缀兼容已有归档；宠物使用T812新前缀。若失败，先区分脚本假设与产品缺陷，只处理具体失败点，不反复扩大实服经济验证。只有root报告status passed且source_hashes_stable、阻断/页面错误为空，才可记正常Chrome离线证据。即使通过也只证明正常DOM/手势/合成权威分发，不证明随机概率、实际消费/销毁、保存重登、原Windows或触屏等仍独立排队的验收欠项。

交付后代理停止；无子worktree、独有var或运行中资源需要清理。

root实跑：附魔49项/6.216s、宠物原生拖放21项/4.738s均通过，零错误、源稳定、Chrome/Playwright/本地server全关闭。root目检311销毁反馈与正式20格交换预览截图。证据分别docs/evidence/t812-enchant-browser-01、t812-pet-drag-browser-01；仍是离线合成而非实服。
