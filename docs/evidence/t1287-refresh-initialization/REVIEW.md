# T1287 · 878确认后硬刷新异常的有限离线诊断

确定缺陷：`tests/browser/test_equipment_enchant_live.py:1835` 的原谓词 `()=>worldPreview?.live?.ready&&window.equipmentEnchantUI` 可在正常硬刷新初始化期间抛 `ReferenceError: worldPreview is not defined`，并同时触发 `pageerror`。最小建议仅改为 `()=>window.worldPreview?.live?.ready&&window.equipmentEnchantUI`，不改变产品、资产门、重连协议或业务次数。未经声明的标识符在进入可选链前即求值失败；window属性不存在则安全返回undefined等待。

直接因果路径：`web/world-player.js` 是async IIFE，第40行等待四张原atlas加载，第734行才设置window.worldPreview，第866行才创建equipmentEnchantUI。`page.reload(wait_until='domcontentloaded')` 不等待这些图片/async初始化完成。原recover第1834–1835行可在缺全局时调用等待表达式。原报告正止于confirmed截图、未到refined_reloaded，failure为Playwright Error（消息为空），errors仅browser_pageerror；稍后的root_failed_current完整可用，与此竞态吻合。但实服错误已脱敏，无法据现存原件绝对认定同源或排除另一个当时错误；不补造原异常文本。

最小离线复现 `reproduce.py`：复用 `offline_page.run_page` 的同一静态文件白名单、512请求/120秒界、API fetch/XHR/EventSource/WebSocket/sendBeacon全禁、serviceworker禁用、Chrome无背景网络及finally关闭逻辑。仅在内存把输出父目录改到独占var/t1287，没有修改现有工具文件或网络守卫。使用正常页面及生产JS，只将native Image的onload延后700ms使已有竞态可重复；不重写world-player或目标谓词。

同一浏览器硬刷新后，原谓词实际抛Playwright Error，安全消息ReferenceError: worldPreview is not defined，pageerror同样记录worldPreview is not defined。随后window前缀谓词正常等待；归档root_failed_current的合法824完整状态通过生产live.sync/正常UI注入后，ready=true、equipmentEnchantUI.operation.status=confirmed、material.item=878。此次只重放前端状态，没有发送C3、购买、resync、登录或退出游戏。原实际施用绝不重做。

证据：`browser-02/diagnosis.json`、`browser-02/report.json`、`reproduce-02.log`。harness status保持failed，因为原谓词造成的预期pageerror被既有严格harness正确记录；不能把该预期错误抹掉改成passed。window_predicate.wait_succeeded、production_sync.ready与pageerror_same_signature均true。blocked=[]、forbidden=[]，browser/playwright/server全部closed，静态源前后SHA稳定。原首轮`browser-01/report.json`因沙箱不允许私有端口bind，browser/server均not_started，原PermissionError保留；随后使用已授权的离线运行权限成功复现。

`source-proof.json`核执行归档tar中driver/world-player/live-connection/OwnedSession四目标源逐SHA等原605源映射，并核浏览器所用两个web源同执行源。605全源码完整验收属于root，本诊断没有重复冒称逐个核全605。原report/raw/tar SHA均记录；原statusfailed及正常offline825事实不改。root可以单独修这一个确定driver等待错误，然后以既有零业务观察器验证加载/刷新；本诊断不授予重复实际878施用或新的游戏连接。未修改任何既有源或原报告，无SQL/凭据/实服/API访问。产物封存后停止。
