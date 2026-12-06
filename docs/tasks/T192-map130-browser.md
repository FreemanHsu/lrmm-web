# T192 — map130 离线 Chrome 验收工具

2026-12-07，root 分派。仅新增 `tests/browser/test_map130_offline.py`、`tests/unit/test_map130_browser_harness.py` 与本任务单。已读取 CURRENT、CONTRACTS、T189、T183 及现有生产接口。未改生产文件或缓存，未构建、启动 Chrome/HTTP server、访问18800/游戏/SQL/配置或执行Git。实际浏览器运行由 root 在缓存生成后独占执行。

## 当前结果

工具已准备；5项独立单元守卫通过。**本任务单此时没有实际浏览器截图或运行通过证据。** 后续实际结果以 root 新建输出目录中的 `report.json` 为准；报告通过且截图经查看后才能称离线浏览器验收通过。

```sh
.venv/bin/python -B -m unittest discover -s tests/unit -p test_map130_browser_harness.py -v
.venv/bin/python -B tests/browser/test_map130_offline.py --output var/t192-map130-browser-01
```

每次必须使用新的 `var/t192-map130-browser-*` 目录，不允许覆盖旧证据或符号链接逃逸。若当前沙箱不允许 bind，仅 root 可申请运行该有界工具所需的自有随机 loopback 静态 server/Chrome 权限。工具不用已有18800服务。

## 工具覆盖

- 正常 `index.html`，正常地图下拉依次 057 → 130 → 111 → 130；没有改写生产函数、模拟Image或替换fetch。
- 真实地图renderer与canvas采样、draw order含实际对象；每次核对预览player坐标、可通行player/pet点、空路线、nav flags。130从生成world.json核对flags分布、metadata长度、对象/地砖数量、预览点与“离线演示点”文案。
- 实际图片加载natural尺寸，并检查全部地砖和对象纹理范围；报告记两图集和全部缓存文件SHA-256。
- 通过公开 `worldPreview.switchMap` 的原函数检查 valid=false不提交，以及同一轮111/130竞争时旧generation不覆盖后发130。它不是HTTP切图或游戏传送证明。
- 通过原 `worldPreview.live.sync` 输入完全合成的零宠state：地图130，唯一motion slot0，cell从130网格选择且不同于离线preview spawn。检查实际simulation cell、零宠与无pet draw entry；不替换onState或hydrateLive。
- 在hydration的await期间调用原 `live.close()`，检查generation递增、ready=false、原sim保留；这是本地取消守卫，不点击真实下线按钮（真实按钮会尝试API）。缺失地图999必须拒绝并保持原地图/sim，不回退057。
- 三张预期截图（130首次、130返回、合成零宠）均截取原 `.stage`，其中DOM额外横幅固定写明“OFFLINE / SYNTHETIC · 无实服 · 预览点不是出生点”。未生成截图之前不能将文件名当像素证明。

## 隔离与报告

只允许精确自有 `http://127.0.0.1:随机端口`、无query/fragment/编码绕过、启动前静态白名单中的GET。18800、别名、外部origin、所有 `/api`、非GET以及WebSocket全部拒绝。静态server再查白名单和web目录边界，service worker禁用；不存在任何API fulfill或真实转发。正常通过要求blocked/API/WS/pageerror/console error/static HTTP error计数全0。

报告包含工具自身与全部实际web静态文件起止SHA、缓存SHA、纹理尺寸、实测网格/坐标/draw order、截图SHA、步骤及清理结果。启动/结束源集合必须相同。异常只记录阶段、异常类型、源文件basename/行号，不输出异常原文、URL、请求体/headers或配置。清理只关闭自身Chrome与自身server/thread。网络结论仅限被路由控制的页面请求，不宣称操作系统全流量审计。

5项单元测试覆盖inert import、静态路由全边界/API与18800拒绝、输出目录不可覆盖/符号链接逃逸、合成零宠结构及引用隔离、源哈希集合含工具与全部可安全服务静态文件且排除web外符号链接；测试不启动浏览器或网络。

## 不能证明

真实首次入图的出生cell、实际Zone端点、0x66/0x69、宠物/技能协议屏障、账号/角色/存档、认证、游戏HTTP/SSE、Windows画面一致性均不属本工具。合成state把完整零宠/技能标记作为输入，不证明网关如何获得完整屏障。合成裸装type0/color0可能显示明确外观占位；地图支持不等于人物外观已经导出。

## root 实际离线Chrome验收
在4e08ee6及当前工具工作树运行01通过，Chrome159.0.8154.58。零API/external/WS请求、pageerror/consoleerror，全部web+工具起止hash一致；root复算源码和3截图hash并查看地图/零宠两图。四次正常地图切换、取消/旧代结果隔离、合成零宠位置覆盖和缺地图拒绝通过；独立静态server/browser正常关闭。证据docs/evidence/t192-map130-browser-01。合成截图中的正常产品HUD写“真实服务器”，已由醒目OFFLINE/SYNTHETIC横幅标识；图像只证明离线渲染，角色占位亦非新角色真实外观验收。
