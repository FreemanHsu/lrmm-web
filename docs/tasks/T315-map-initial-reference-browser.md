# T315 — 初始 action 投影的正常 world 离线 Chrome 验收

2026-12-07；主库生产基线 `33efd2a`（T307 的 `ef75df6` 已集成）。新增 `tests/browser/test_map_initial_reference_browser.py`，仅写 `var/t315/` 和本文。输入是 root 完成的主库 `var/t307/preview/maps/{025,055,056,061,062}/`，未使用 worktree fallback。没有改生产文件、正式 MAPS、公共文档、Git 或共享缓存，没有重新构建。

**run03 通过：53 个正常 world-player 场景，全部 70 个目标真实对象实际 dispatch；33 次普通目标原 AN 像素比较、15 次 no-write 全 canvas 零变化比较。** 未验证 Windows、实服入图、全地图所有对象视觉、动画或未解释 tail。root 独立复跑另记。

## 来源与完整世界

先逐图比较 `world.json` 与 `world-data.js` 完全相等。读取五张固定原 XMP，独立按 width/height/name-count 定位 34B 对象表；完整 **4453 条对象**逐项验证 id、offset、raw、x/y、action/step/speed、category 和 fade。保留原整表和顺序，未替换/删除非目标对象；浏览器各图测试前后完整 `worldPreview.data` 与输入 JSON 相等。

原来源共37文件（5 XMP、28 INA、4 AN），对照投影 metadata 的固定 SHA。所有投影对象 source_action 保留原 action，effective_action/frame 与 manifest outcome 相同；保留 raw missing_action 诊断及完整投影。前驱 positive-count 的原程序解释依赖已主审 T306/T307，本 harness 没有重新执行原 EXE 或推导新的原生语义。

独立 AN header/RGB555 run 解码器改自 T303，不导入生产解析或像素模块。全部68有效对象的 atlas crop 与原 AN RGBA 全字节相等，anchor/尺寸相等、mirror=false、普通 render_kind 不扩展。两条 no-write 精确检查 frame7、dimension_query_frame5、anchor[-10,-11]、22×21 和无 atlas/pixel 存储；没有画查询 frame5。

| 原问题组 | 实际 dispatch ID | effective action / frame | 场景数 |
|---|---|---|---:|
|025 ob303 action8|1138,1139,1174,1427,1441,1443,1456,1485,1486,1516|7 / 7|与下一组共17|
|025 ob303 action10|1126,1128,1130,1431,1434,1435,1437,1451,1511,1513,1520|7 / 7|同上|
|055 ob043 action12|298–305|7 / 28|6|
|056 ob043 action27|681–717|7 / 28|4|
|056 ob016 action16|533,534|7 / 7（no-write）|16|
|061 ob047 action43|472|23 / 23|5|
|062 ob047 action43|244|23 / 23|5|

以上70均实际进入正常 renderer；并非68个有效对象各自都做独立正常画布 pixel capture。68个源 atlas crop 全核，正常目标33个 capture 逐场景核像素；精确主目标 ID/场景如下，其它目标在同场 dispatch 自动覆盖，无需重复37个同坐标实例：

- 025：center=1126/1138/1174；1126另做 left-top/right-bottom/fractional/offscreen；coverage-center=1427/1431/1434/1437/1441/1451/1456/1485/1511/1520。
- 055：298做 center/left-top/right-bottom/fractional/offscreen；305做 coverage-center。
- 056：533/534/681做 center；533另做 left-top/right-bottom/fractional/offscreen；533和534各做 fade-on/fade-off/fade-left-edge/fade-top-edge/fade-bottom-edge；681做 fade-impossible；684/693做 coverage-center。
- 061：472做 center/left-top/right-bottom/fractional/offscreen。
- 062：244做 center/left-top/right-bottom/fractional/offscreen。

## 正常 dispatch、像素与零写入

原 `web/index.html` 仅在响应 body 中额外注入五图 world-data.js；world-player/renderer/navigation均原字节提供。访问 `http://t315.invalid/?map=025`，后续通过原 `worldPreview.switchMap` 加载其它完整地图，未绕过 validateWorld 或初始化。暂停模拟、关闭 anchors/paths/collision overlay，通过离线 player.pos 使跟随镜头定位目标；不是步行/导航或角色cell同步验收，截图 HUD cell仍为离线初值。

每个场景由原 world-player.render 筛选、分类、排序、计算 objectOpacity 并调用 renderer。委托包装只记录输入、读取前后像素，并调用原 draw 一次。透明 Proxy 对原真实 CanvasRenderingContext2D 的 get/set/call计数，方法绑定原ctx继续执行；计数不包括包装自身的 getImageData。

53场景逐一独立重算可见矩形和完整 dispatch 序列：category2按(y,id)，category0按Y稳定排序，category1保持源顺序。检查包含character/pet的实际队列Y顺序、角色Y和每个对象的整数 anchor。025对象1174为真实category1，实际在普通对象和演员后派发；没有将它改成category0。所有目标原字段保留，完全离屏5场景目标不派发。

普通33次 capture：读取目标原调用前真实 canvas 底图，Python按原AN二值alpha独立 source-over，再与绘后完整可见目标矩形RGBA精确相等。覆盖完整、左上/右下裁切、`Math.round(-0.5/+0.5)` 半像素取整，以及三种实际有效 source/frame：ob303/7、ob043/28、ob047/23。此比较发生于目标刚绘后，不将后续演员/物件覆盖解释为目标错误；未新增最终画面全部对象逐像素验收。

两个 no-write 共15次目标 capture均在**正常 world dispatch**中发生，比较完整1280×820 canvas的 **4,198,400字节**，before=after且renderer ctx **gets=0、sets=0、calls=[]**。同时验证其22×21查询矩形参与可见区域；left-top/right-bottom/fractional仍派发，offscreen按正常边界排除。它们保留category0并参与原Y排序，没有删除或压缩ID。

每个上述 no-write场景还要求至少一个其它真实物件正常 drawImage且实际改变像素。例如056/533 fade-on同场 id4/ob048改变49447字节、id651/ob052改变246字节、id507/**普通ob016**改变1108字节。no-write未泛化到整个ob016资源，也没有导致世界其它绘制停下。完整trace含全部对象ctx计数及改变字节数。

淡化：533/534的center与fade-on实际 opacity=128/255；fade-off、严格左边界、顶边界、脚点底边界均opacity=1。每个dispatch均由Python原条件独立验证 opacity及fadedObjects顺序。056 ob043虽然fade_enabled=true，但frame28的dy=0，严格 `player.y > o.y+dy && player.y < o.y` 无可满足区间，实际始终opacity=1；fade-impossible明确跑脚点y边界，没有伪造它的透明场景。本次没有对另一个普通对象的半透明RGB混合做像素验收。

## 网络、来源稳定与关闭

无HTTP server。BrowserContext全部请求只接受 `http://t315.invalid` 的GET并本地fulfill，API路径、其它host/scheme/method、路径上跳均abort；WebSocket全部拦截关闭，service worker被禁用，无passthrough。没有网关/实服/API/SQL/console/凭据访问，也不操作既有进程。

run03实际66响应均200，读取浏览器 `Response.body()` 后重新算SHA，与每个fulfill body逐项相等。HTML记录原源SHA与注入body SHA，其余原字节不变。9份明确源码、109份读入文件前后SHA一致；包含37原来源及五图20份运行数据（world.json/world-data.js/objects-atlas/ground-atlas）。world-validation.json不是浏览器运行输入，本次没有重复读取核验，T307资产报告仍是其构建证据。所有errors/forbidden/missing为空；finally关闭自有浏览器，browser_closed=true。

run01为受限沙箱Chrome启动SIGABRT/TargetClosedError，未进入页面；工具批准后run02实际渲染但harness未将JS负零经JSON得到的Python浮点-0.0规范成int，独立composite切片TypeError失败。仅修复测试整数规范化后run03通过，生产代码未改。两个失败报告/日志原样保留，不计通过；run02浏览器已正常关闭，run01由Playwright记录进程退出和临时目录清理，报告browser_closed=false因未成功取得browser对象。

## 复验与交付

新输出目录必须不存在。根源路径只用于原素材读取，运行不访问配置。

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B \
  tests/browser/test_map_initial_reference_browser.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --run root01 > var/t315/root01.log 2>&1
```

Chrome `159.0.8154.58`；run03退出0。最终报告 `var/t315/run03/report.json`，1,035,030B，SHA256 `c30235782c03a389ff685fd7f7f8af19aa607a046edc14250c3269899aae2196`。包含全部实际ID/场景/trace、48像素摘要、68atlas原像素摘要、来源与响应SHA及关闭状态。

四张代表截图已逐张目视：

- `025-1174-center.png`：真实category1对象呈黑色轮廓；独立源解码确认ob303 frame7全部10723个不透明像素均为[0,0,0,255]，不是替代填色或缺失贴图。
- `055-298-center.png`：黄色三角物件及周围海岸/棕榈/岩壁。
- `056-533-fade-on.png`：城墙场景，目标no-write与同场其它物件正常绘制。
- `061-472-center.png`：沙地岩石/仙人掌场景。

所有截图位于 `var/t315/run03/`，完整SHA保存在report。像素验收使用原canvas数据，不用HUD覆盖的截图像素。未称原Windows视觉相等、在线支持、原阴影绘制完整或其它missing_action/frame bounds通用支持。测试与本文交付后停写，等待root审查和独立复跑。

## Root 主验收

主库33f9960、未提交harness实际独立复跑root01退出0：Chrome159.0.8154.58，53场景/70目标/48像素case（33普通、15全canvas no-write）/66响应；109输入及9源码、4截图SHA再核，4图已目视。证据docs/evidence/t315-map-initial-reference-root01/report.json SHA ad1f88bef1687df4ed737c2e795d9b2770478929715903150efb02d9a65975c1。只接受本文有限离线正常world范围，不代表Windows/实服/全图。
