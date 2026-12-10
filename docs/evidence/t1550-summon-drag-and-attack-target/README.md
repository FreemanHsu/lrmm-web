# T1550/T1551 · 宠物召唤拖放及普通攻击目标守卫（有限离线归档候选）

本目录是 T1557 的归档候选，只封存既有来源研究、交付、root已完成检查与正常Chrome合成产物。没有新实服操作，没有重新执行被归档脚本、浏览器或业务审计，不替代T1555/56独审，也不称默认全回归已完成。

`manifest.json` 映射92原件：79文本确定性gzip、13原PNG；原字节3,696,351，artifact存储3,092,320。每件保存原路径/原SHA/字节数及存储SHA/字节数；gzip解压后逐件等于原SHA，PNG逐字保留。归档结束后原件目录清单与SHA未变。没有重新编码/目视图片。

## 收录范围

- var/t1546、t1547、t1549：既有成员普通攻击/真实目标身份时序缺口及口袋→空出战槽入口研究，有限原汇编窗口/指纹。原客户端文件、素材字节、历史执行tar不复制。
- var/t1551、t1552、t1553：有限后端目标expected_target候选、PetUI召唤拖放候选、正常页面验收候选与各自依赖/测试记录。目录内候选、原稿与patch均按原样保存，不把旧草稿替换成最终代码。
- var/t1554：显式17个已完成日志/源迁移或修正脚本/说明。正在运行的default目录以及其run_default.py启动脚本不纳入，root后补。
- 三个正常页面测试类型、四轮原产物：summon-browser01、summon-browser02、旧pocket、旧member；第一轮来源仍原样保留，不被后来的补充pin替换。

## 正常Chrome报告字段（非本归档重跑）

|原目录|原status|原checks|原耗时秒|边界|
|---|---|---:|---:|---|
|var/t1553-pet-summon-drag-browser-01|passed|26|7.261|合成authority，actual_game_server=false|
|var/t1553-pet-summon-drag-browser-02|passed|26|8.516|合成authority，补充来源pin后的独立一轮|
|var/t812-pet-drag-browser-t1554|passed|21|6.693|原口袋移动/交换兼容|
|var/t987-member-browser-t1554|passed|30|7.247|原成员选择/Shift等兼容|

四报告均记录source_hashes_stable=true及正常browser/playwright/server清理；字段精确摘录及各原报告SHA在browser-reports.json。本归档没有再次打开页面或进行独立视觉验收。原报告的scope/限制仍优先，不把合成召唤收据或模拟移动称为新的真实服务器结果。

## 原失败与来源边界

所有有限失败原样保留：T1551原目标身份缺口反例；T1549锚点长度误设；T1552首次variant1源夹具被正确拒绝、末次公共来源相等断言差异；root driver迁移前检查及修后检查。具体原因/修正以各原README/log为准，不将测试夹具/来源记录问题冒称游戏失败，也不清除真实原缺口证据。

root browser-source-pin-note/diff及修前副本保留：首次源pin合并脚本的addition-only断言失败发生在写前；root按实际候选列表替换差分保留protocol并增加npc/skill_effects，第一轮成功执行源未改。本归档不跨轮回填来源列表。

references.json仅引用公共T103/T812原报告与本批合同的路径/SHA，未复制公用历史报告；其它历史证据入口仍保留在原报告文本。没有递归枚举var自身或本候选目录。

排除：var/t1554-default01、var/t1554/run_default.py、未完成T1555/56、任何历史执行tar及原客户端/素材文件。默认回归和后续独审由root另行补入。preparation保存本次有限打包脚本/首轮通过日志；本归档流程首轮通过，无新失败轮次。
