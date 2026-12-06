# T198 · 修正头发与条件空装备的离线 Chrome 验收工具

2026-12-07；工具和纯 harness 测试已交付，**本 agent 未执行 Chrome / 工具 main，实际浏览器结果待 root 验收**。分派基线 `f8d20c2`（未执行 Git）；读取 CURRENT、CONTRACTS、T194、T196、T197、T192 隔离工具、旧 avatar 浏览器工具和当前 `web/avatar.js`。仅写本任务单及两个分派测试文件，未编辑 web、cache、manifest、配置或公共文档。

## 覆盖和判据

`tests/browser/test_hair_avatar_offline.py` 仅接受 `--output`。root 在 T197 缓存重建后运行：

```sh
.venv/bin/python -B tests/browser/test_hair_avatar_offline.py --output var/t198-hair-avatar-browser-01
```

路径必须为不存在的 `var/t198-hair-avatar-browser-*` 直接子目录；已有结果、错误前缀和 symlink 逃逸拒绝，不能覆盖历史报告。无 `--live`、自定义 URL、账号或配置参数。import 不读取文件、不建目录、不导入 Playwright、不创建 socket/进程。

正常 `index.html` 从新建随机 `127.0.0.1` 静态服务加载；禁止选择18800。启动指定本机 Google Chrome，阻止 service worker，并在页面创建前安装 HTTP/WS 路由。只放行同 origin、精确白名单的静态 GET；所有 API、外部、其他端口、WS、query/fragment、编码路径、目录逃逸和非 GET 均拒绝。服务端也拒绝非白名单路径和非 GET。没有实服、SSE、SQL、登录或角色操作。

页面完成正常初始化后暂停演示循环，保留原生产 `AvatarRenderer` 和 `liveAvatar`。逐一传入明确标为 synthetic 的三种 presentation input：

|catalog key|目的|
|---|---|
|`0:9315:9001:8569`|旧装备组合的修正 layer4 发色|
|`0:9315:9001:65535`|原色哨兵；另核PNG SHA256仍为 `14838db062b07d5d976ca5959b66173e7081a4fb83cb53c40dbf5f66801b9cc2`|
|`0:0:0:8569`|条件普通空装备；明确 `pets_snapshot_complete=true`，inventory 的 pocket/equipment 均为完整对象|

每种必须有 `supported=true`、`render_profile=hair-layer4-v2`、layer4 和正确颜色 mode，成功实际加载图集并成为 `liveAvatar.current/image`；占位圆和文字绝不算成功。

每个组合遍历9 action×8 direction，要求72唯一clip；读实际 tile dimensions、anchor、columns，验证步骤/时长/图块界限，调用生产 `draw` 绘制每clip时间中点帧。camera 使用非零小数，actor位置结合实际anchor；动态大小同时覆盖已装备164×160/[82,120]和空装备160×160/[80,120]，没有把这些数字写死为渲染参数。

参考图在浏览器将实际PNG完整无缩放解码到独立canvas，再以 typed-array 行复制提取选择tile到有7px空边的预期RGBA缓冲。它不重复生产 `drawImage` 源/目标坐标调用。逐字节比较实际 renderer canvas（包括空边），同时要求非零不透明像素；每clip记录所选step、tile、不透明像素数量和不同字节数。每组合生成一张72格 contact screenshot，图片自身带 `T198 OFFLINE / SYNTHETIC`、组合key、版本和 `NO LIVE SERVER` 标识。

负向检查使用全新renderer，以临时 Image constructor 计数并禁止src加载；finally恢复原Image。11例涵盖缺inventory、缺equipment、缺pocket、partial/missing完成标记、null/array装备、无效0记录、部分装备记录、旧profile及缺profile。必须 `current/image=null` 且**构造图片次数=0**，否则失败；不凭图片最终404冒充门禁。这里只构造离线输入，不制造真实服务器快照。

## 隔离、记录及有限预算

- 请求最多512次；静态文件最多1024个/总计512MiB；每个clip最多64步、tile宽高各≤512、atlas宽≤8192/高≤16384。超过界限明确失败。180秒为阶段/请求和最终检查预算，普通Playwright等待15秒、每次图片选择12秒；没有无限重试或轮询。180秒不是操作系统级强杀计时器，浏览器/驱动故障仍需root管理本次自有运行。
- 最多三张成功contact图，每张限16MiB；报告限2MiB，超限写简短失败记录；不输出原请求URL/error文本、DOM、配置或服务返回内容。
- 报告包含工具、harness、两builder及所有可安全服务web文件的开始/结束SHA256，要求源稳定；记录Chrome版本、随机origin、允许请求、正常map脚本/纹理/演示actor资源实际请求、选中avatar.json/atlas哈希、三个完整像素测量、负向结果、截图哈希和清理状态。
- 所有API/外部/WS尝试、pageerror、console error、HTTP错误、预算超限均使成功门禁失败；正常map的四个脚本及实际贴图必须已请求，不能只打开自制空页加载avatar。
- finally关闭本次Chrome/Playwright和随机静态服务。工具不调用git、构建器或生产网关；不会清理他人进程。网页请求隔离不等于操作系统全部流量审计。

## 已执行的纯 harness 检查

```sh
python3 -B -m unittest discover -s tests/unit -p test_hair_avatar_browser_harness.py
```

exit0，**9 tests passed，0 skip**（最后一轮0.009秒）。覆盖import无副作用、静态同源GET、所有API/外部/WS/18800拒绝、非法origin、fresh输出/覆盖/逃逸拒绝、三组输入/空装备完整标记及独立对象、sourcehash覆盖/symlink排除、文件数量/字节预算、无live/URL运行入口。命令行负测产生的三条argparse错误为预期结果。仅测试临时目录与mock，不启动socket、Chrome或网关。

## 仍未验收

本任务准备阶段没有运行实际Chrome，因此未宣称216次浏览器像素比较或三张截图已通过。root运行完成后应保留独立结果目录，并复核source稳定、hash、三张有标签图片及全部拒绝计数；本任务单保留准备阶段事实。

PNG字节比较仅证明生产renderer对导出atlas的选择/裁切/锚点；原AN/RLE独立合成由T197 assets检查覆盖。本工具每clip选一个中点，不等于浏览器逐步覆盖全部1224step。默认动画时长不是实服速度验收。头发RGB565与未染色层legacy RGB555混合输出、Windows显示模式与整画面像素、坐骑/变身/隐形/额外外观和真实初始装备仍不在此结果范围；合成空装备不是新角色的真实首次Zone装备证明。

有限交付完成，agent停写；root独占后续实际执行和证据归档。

## root 实际Chrome离线01通过
Chrome159.0.8154.58，三组×72clip中点，共216次canvas/atlas逐字节比较差异0，11负向图像构造前拒绝。65535冻结PNG校验通过，零API/外部/WS/页面/console错误，服务及浏览器正常关闭。root复算全部源码/三截图hash并查看已装备染发及未装备两图。归档docs/evidence/t198-hair-avatar-browser-01；仍不是实服/原Windows完整像素验收。
