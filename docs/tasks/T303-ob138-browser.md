# T303 — ob138 正常 world 离线 Chrome 验证

2026-12-07；主库基线 `7743a40`，输入复用 T297 的 `var/t297/preview/maps/072/`。独占新增 `tests/browser/test_ob138_projection_browser.py`，结果只写 `var/t303/`；没有构建、修改共享 web 缓存、生产文件或正式 MAPS，没有 Git 写入。未访问网关、HTTP API、SQL、凭据或原 Windows 进程；浏览器是本 harness 自建且已关闭的 headless Chrome。

**run02 通过正常 index/world-player 路径的有限离线验证。** 不是 Windows 对照或实服验收，也不开放 072–075。root 独立验收另记。

## 来源与实际覆盖

读取固定原 `ob138.ina`、`ob138.an`、`072.xmp`，SHA 分别为 `33c8862332db2be3d151b484f558bd1e0e56abffab28ad35a7b1e801df56eea3`、`f1a6b5c909f2f56444da25b5334cadf8fced79a3d706126d8d5357d7142e9d24`、`071d07bde13ce8685b614f855dba0e21dd13f517569ad490a1ea7d9a93de8b50`。检查 world-data.js 与 world.json 相等，并保留 `ob138-enabled-tail-v1`、`source_incomplete=true`、`disabled_tail_bytes_missing=12`、原双 SHA 诊断。

测试内独立定位 XMP 名字和 34B 对象表，实际 1315 个对象中，522 个 ob138 的完整原行、id、offset、坐标、action/step/speed、category、fade 与导出逐项一致。500 个 category0、22 个 category2；全部 visible，fade=false。测试不替换或删除地图对象，结束重新比较完整 world 与输入相等。

独立 AN header/RGB555 行解码器不导入生产解析/像素模块。AN 有 48 帧；**072 实际只引用 action/frame 0–46，未引用 47**，因此浏览器覆盖仅 47 帧。47 个导出 atlas 区域分别与原 RGBA 全字节相等，dx/dy/w/h 与原 AN header 相等，mirror=false、无 marked render_kind。第47号帧仅被独立源读取器解析，不计浏览器覆盖。

## 局部画布像素

235 个比较 = 47 帧 × full、left-top、right-bottom、offscreen、fractional 五种位置。每个用例直接取地图内真实对象与实际 atlas 图像，调用生产 MapObjectRenderer.draw，按 camera 决定 anchor；没有人工构造替代对象。独立 Python source-over 对照原 AN 的二值 alpha/RGB555 RGBA，使用不透明背景 `[31,67,109,255]`；逐画布完整 RGBA SHA 一致。

fractional 检查 `Math.round` 对 -0.5/+0.5 的取整；左上、右下检查部分裁切，离屏检查背景不变。没有测试 ob138 淡化，因为所有实际源对象明确 fade=false。

## 正常页面 dispatch、排序、裁切与遮挡

正常 `web/index.html` 只在响应 body 中额外注入 `maps/072/world-data.js`，原 world-player.js/map-object-renderer.js 均原字节提供。打开 `http://t303.invalid/?map=072`，正常初始化 worldPreview/gameplay；不调用在线按钮。关闭 anchors/paths/collision overlay，暂停模拟，在每个场景设置离线 player.pos 使跟随镜头指向目标。此定位不是角色正常步行或导航验收，HUD cell 保留原离线初值。

51 场景组成：47 个逐动作代表对象，另1个真实 category2 背景对象（id131/action32），左上裁切、右下裁切、完全离屏各1。绘制委托包装仅记录输入和目标绘制前后 canvas 像素，仍调用原 draw 一次；正常 world-player.render 负责筛选、排队和调用。

- 所有场景逐项计算可见源对象；实际完整 dispatch ID 顺序必须精确等于 category2 按 `(y,id)`、category0 按 Y 稳定排序、category1 源顺序。普通队列的 actor 混排也检查 Y 顺序和当前 character Y。
- 每个实际 dispatch 检查 anchor/camera 后整数目的地；所有 ob138 均走 ordinary atlas，opacity=1，frame=原 action。
- 50 个有目标场景在实际普通绘制前读取底图，独立叠加原 AN 像素，完整目标裁切区与实际绘后 RGBA 相等；第51场景确认目标完全不 dispatch。
- 场景总共观察到398个不同 ob138 ID，覆盖0–46全部动作及category0/2；**不声称522对象全部经过浏览器 dispatch**。
- 15处真实源对象重叠 witness：目标不透明像素绘后为目标原色，后绘真实 ob138 在该坐标有另一不透明原色，最终 canvas 为后者；报告同时记录对象 ID、坐标、两个颜色和完整 trace。例如 scene0 的 id14→id16，画布 `(627,409)` 从 `[106,82,8,255]` 到 `[139,106,32,255]`。这证明所测重叠结果与真实后绘对象像素一致，不宣称完整画面或原 Windows 遮挡逐像素相同，也不验证演员全部遮挡规则。

## 隔离、响应与关闭

BrowserContext 全 `**/*` 路由，只接受 `http://t303.invalid` 的 GET，本地文件 fulfill；api 路径、其它 host/scheme/method、路径上跳都 abort 并使测试失败。WebSocket 全拦截关闭，service workers=block，没有 passthrough 或 HTTP server。未知本地资源404并使测试失败。

run02 实际54个响应全部为200；不仅记录 fulfill body SHA，还读取浏览器 Response.body 复算并逐项匹配。HTML同时记录原文件 SHA 与注入后的实际 body SHA，其余响应源/body相同。58个读入文件前后 SHA 一致，9份明确源码前后 SHA 一致；errors/forbidden/missing均为空。正常页面完整地图数据在执行前后相等。finally 关闭浏览器，`browser_closed=true`。

首次 run01 的 Chrome 在受限沙箱启动时 SIGABRT/TargetClosedError，未进入页面/渲染；保留 `var/t303/run01.log` 和 `run01/report.json`，它是环境启动失败，不算渲染回归。随后获工具批准以 require_escalated 启动相同离线 harness 的自有浏览器，run02成功。没有接管或停止其它进程。

## 命令与交付

输出目录必须不存在，每次使用新的 `--run` 名称。若沙箱不允许 Chrome 启动，应通过工具申请仅本 harness 的执行权限。

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B \
  tests/browser/test_ob138_projection_browser.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --run run02 > var/t303/run02.log 2>&1
```

run02 使用 Chrome `159.0.8154.58`，退出码0。报告 `var/t303/run02/report.json` SHA `63ac727f7c99ec9b0b8da3a0f5b2d435cb04e0406f1405e2941f94e9b4870b49`；源/响应/读入文件摘要、235用例、51完整trace与50像素SHA、398 ID、15遮挡witness全部保留。

四张正常页面画布区域截图均已目视检查，草地、岩壁与树木正常，包含正常页面HUD覆盖；精确像素比较使用 canvas 原始 getImageData，不使用截图叠层像素：

- `var/t303/run02/scene-00-center.png`：id14/action0，中部普通对象场景。
- `var/t303/run02/scene-47-center.png`：id131/action32，真实背景类对象场景。
- `var/t303/run02/scene-48-left-top.png`：id14左上裁切。
- `var/t303/run02/scene-49-right-bottom.png`：id14右下裁切。

072的142B未解释tail、073–075全场景、frame47浏览器绘制、对象动画/动态生命周期、原Windows和实服入图均未验证。测试源已冻结交付；root复跑期间不修改。

## Root独立验收

Root审完整harness并复跑root01退出0：235局部像素/51正常场景、398实际ob138对象dispatch、15遮挡witness、54响应SHA通过；9源码及58输入文件前后SHA复核，四截图已目视。归档docs/evidence/t303-ob138-browser-root01/report.json SHA f2608bd1d7f7a237635f5c8c6c58e677d894aa6c780b47773f714f3fd01a05c3，截图原字节同目录。root日志var/t303/root01.log。接受072实际引用frame0–46的有限正常绘制，frame47/完整522对象逐个运行/Windows/实服/未解释tail不在结论内。正式MAPS与web缓存未改变。
