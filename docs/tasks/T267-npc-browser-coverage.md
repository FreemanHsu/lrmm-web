# T267 · 四个 NPC 的有限离线浏览器覆盖

2026-12-07；root 分派基线 `8889f34`，T265 当时已交付冻结、待 root 审查。工作期间 root 告知 T265 已集成为 `0937a6c`，公共缓存由 root 独占更新。本任务只修改 `tests/browser/test_npc_art_offline.py` 与本记录，无提交、缓存改写、联网、浏览器/游戏运行、服务/进程检查或凭据读取。实现与纯静态检查完成，实际 Chrome 验收交由 root；本记录不代表浏览器已通过。

## 实现范围

既有 T208 脚本升级为 T267，仍加载正常 `index.html`、生产 `GameplayUI.prototype.sprite` 与正常合并资源命名空间。合成实体仅覆盖 `npc:16`、`npc:17`、`npc:28`、`npc:383`。四个 key、resource、name、source、atlas URL 分别核验；16/17/28 即使图像字节相同也分别请求 `npc/16.png`、`npc/17.png`、`npc/28.png`。383 保持独立 `npc/383.png`。公共缓存的真实目录是 `web/npc/`，不使用隔离构建时的 `var/.../catalog/` 路径。

期望时间与锚点来自冻结的 `tests/fixtures/t265-npc-art/source-evidence.json`，SHA256 固定为 `509fd62aa59e1b03fd395670380e5a90308cb8f6b63cb3664523fc11dd1d0b6f`。从原 INA 引用读取帧序，从原 AN 帧表读取边界与不透明像素数；以 T204/T265 的理想逻辑模型每步50ms、回step0暂停3000ms生成期望。不会从导出的 clip duration/steps 反推期望帧；导出时间字段仅作为待校验对象。

|资源|原帧表|普通帧驻留|周期|逐像素绘制检查|
|---|---|---|---|---|
|16/17/28（各自）|0/1/2/3 各重复4步|200ms|3800ms|各120次|
|383|0/1/2/3 各重复3步|150ms|3600ms|120次|

每资源60个时刻、方向0/7共120次：三个周期中各可见帧切换、动画回零、hold结束之前/当时/之后，hold中点及25/50ms邻近点，并到达第四周期起点+1ms。383 原 T208 的14个时刻全部保留。方向0用整数位置与零相机；方向7复用原单方向，并加入非零小数位置和相机，验证生产舍入后的固定预期落点。

每次检查整个320×240透明画布的所有RGBA字节。源像素从浏览器解码的原尺寸 atlas 取得，期望位置使用原 AN 边界与固定原偏移 y−7，独立于导出 dx/dy；另核验导出锚点、单层/无镜像、四纹理唯一帧、裁剪范围与原不透明像素数。各 atlas PNG 的冻结 T265 字节指纹也预检。此范围验证生产帧选择、裁剪、落点与方向回退；颜色仍以导出 atlas 为参考，不声称本 harness 独立重解 AN 像素或验证 Windows 显示格式。

每资源生成一张截图，8格显示实际 sprite 绘制的四帧×方向0/7，标题明确 `T267 OFFLINE / SYNTHETIC`、资源key/原名、`NO LIVE SERVER`，并显示中文“离线合成”、帧驻留与周期。截图来自合成 section，不混同实服画面。

## 执行与隔离

仅显式 CLI 启动随机 loopback 静态服务，拒绝端口18800；不会启动网关或连接游戏。复用 `test_hair_avatar_offline.py` 的 `static_files` 与严格 `request_kind`，浏览器路由及HTTP handler均核验固定预检白名单，仅允许同源规范静态GET；拒绝API、外部地址、编码/穿越/查询变体与其它方法；拦截WebSocket，禁用service worker。新NPC文件由递归静态白名单自动包含，无须更改共享 helper。

保留既有请求/字节预算，增加180秒整体完成检查、图像解码12秒界限、Playwright默认15秒操作超时。像素检查为固定有限循环；180秒预算不是操作系统强制杀进程的硬时限。Chrome带禁用后台网络/组件更新/首次运行选项；此措施不等于操作系统级网络审计。

只接受新建、直属 `var/`、名称以 `t267-npc-browser-` 开头的输出目录，已存在路径拒绝；T208目录不再作为写入目标，历史报告/截图保持。预期由root执行一次：

```sh
.venv/bin/python -B tests/browser/test_npc_art_offline.py --output var/t267-npc-browser-01
```

报告包含实际浏览器版本、开始/结束UTC、所有网页静态文件与harness/helper/builder/research/T265文档/fixture起止SHA、白名单SHA、atlas SHA、逐资源检查结果、各截图SHA、静态请求与拦截/页面/console/响应/WS错误，以及浏览器和本地静态服务关闭结果。源变化或任一检查/错误使结果失败；失败亦尝试关闭资源并保存已有检查。失败阶段和异常类型/栈文件行号保留，不输出任意异常内容或网络响应体。资源像素错误采用本地固定错误标签。

## 已执行与未执行边界

已执行：内存 `compile` 校验Python语法；AST提取内嵌JS后 `node --check` 校验语法；加审计钩子的纯导入、原证据case生成与 `--help`，禁止socket、子进程、文件写入/删除/改名后均通过。确认每资源120检查、3800/3600周期及200/150帧驻留。均使用 `python -B`，没有写pycache。未为镜像实现新增无意义unit。

未执行：实际Chrome、截图、HTTP静态服务、共享缓存构建、游戏/网关/API/WS连接、原Windows客户端、全套回归。浏览器版本、四张图SHA和运行输入起止SHA须由root实际运行产出，本任务不伪造这些值。尚未证明首次墙钟相位、卡顿补步、GetTickCount回绕、Windows活动显示模式、当前地图实体/菜单/服务授权或实际复活；1348/1420类型冲突不在范围内。

## root实际离线Chrome验收
root已审工具并执行var/t267-npc-browser-01，Chrome159.0.8154.58，四资源各120次（总480）像素检查全通过，200项source起止一致且逐一复算；四截图哈希均核并实际查看，正常关闭浏览器/随机静态服务。没有游戏API或WebSocket、页面/console/HTTP错误。原字节归档evidence/t267-npc-browser-01，report SHA ff71e2238b58a47ff85eefa0c4025f1bfbcb01bf72bea9c4356255caf687b688。来源以报告工作树指纹为准，T265实现已在0937a6c；此工具当时未提交。仅正常页面加载加合成实体renderer验证，不是实际地图世界或Windows视觉验收。
