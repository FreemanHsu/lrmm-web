# T556 · 服务 NPC 原外观离线浏览器验收工具

2026-12-08；分派基线 `1148754`，独立树 `/Users/jun/.codex/worktrees/t556/lrmm-web`，分支 `codex/t556-service-npc-browser`。仅新增浏览器驱动、纯单元检查和本任务文档。agent 没有启动静态服务器、Chrome、实服、API、SQL，没有读取账号配置、registry、root 缓存或操作其进程。root 已另行构建正常 web 缓存；本任务不要求 root 停留在分派提交。

## 交付与证据边界

`tests/browser/test_service_npc_art_offline.py` 使用正常 `web/index.html`、合并的 `GAMEPLAY_ASSETS/NPC_ASSETS` 和生产 `GameplayUI.sprite` 方法，合成 NPC84/90 的绘制输入。只复用旧静态隔离 helper 的 `static_files`、`request_kind` 和预算，不改旧工具、不猴补常量；不重新解码已由 T555 验收的原文件。

原始 oracle 固定为 `docs/evidence/t555-service-npc-source.json` SHA256 `5fa3da6053e7f0d4a17b497c9288d1305c2834cf38451a8a5ff6679918e7be6b`。预检要求两个 PNG 与该证据完全相同；浏览器逐帧 RGBA SHA256 也必须匹配 T555 独立原资源像素证据。原 INA 步序列、单层方向、逐帧边界、`y-7`、anchor、透明和不透明像素数均检查。不会只用导出 clip 自证时钟，也不把 NPC90 补为24步。

NPC84 为4帧16步、800ms播放+3000ms停顿=3800ms；NPC90 为8帧23步、首帧100ms其余150ms、1150ms播放+3000ms停顿=4150ms。三个周期每个50ms INA边界前/当时/后、reset/hold/wrap和停顿中点都通过生产 sprite 逐字节比较；84共162个elapsed/324次绘制，90共225个elapsed/450次绘制。方向0使用整数位置，方向7验证单方向fallback及分数相机坐标取整。截图明确标记 `OFFLINE / SYNTHETIC / NO LIVE SERVER`，84含8格、90含16格，所有原帧均入图。

这是固定 elapsed 的离线合成 Chrome 验收；不证明当前地图NPC存在、实际移动反馈、交互授权、经济结果、断线恢复、Windows完整显示、初始墙钟相位或停顿补步。后续真实地图/移动/恢复仍由root完成，本工具不取代这些玩家闭环。

## root 执行

先在 root 树完成正常缓存构建，保持该树源码和静态文件在运行期间不变。无需复制本任务 var 或重跑 T555 解码研究。

```sh
.venv/bin/python -B tests/browser/test_service_npc_art_offline.py --help
.venv/bin/python -B tests/browser/test_service_npc_art_offline.py --output var/t556-service-npc-browser-01
```

仅接受新建的 `var/t556-service-npc-browser-*` 目录；拒绝已有输出、跨树路径与symlink逃逸。import/help没有读资源、写输出、服务器或浏览器副作用。实际执行绑定随机loopback端口且禁止18800，只放行同源规范白名单静态GET；API、外部、非GET、WS、service worker均拦截。复用原有限预算：512请求、180秒、1024静态文件/512MiB、2MiB报告和单截图16MiB；不是操作系统网络审计。

`report.json` 保存开始/结束UTC、全部静态与相关源码开始/结束SHA、白名单SHA、两atlas SHA、逐帧RGBA与逐采样差异、所有截图SHA、浏览器版本、请求/错误及清理结果。异常原消息/栈保留，清理或来源稳定性失败追加记录、不覆盖首个失败；任意失败返回1。缺少本地构建缓存只会在preflight报告缺失，不能解释为实现回归。成功报告必须由root实际运行后归档，本任务文档不提前宣称Chrome通过。

## agent 离线验证与交接

纯单元检查验证惰性import/help、固定原证据、两时钟与所有INA边界/三周期hold、fresh输出路径、静态隔离机制复用、禁止live/URL参数、预检原失败保留、开始/结束来源变化追加失败。检查不会启动网络、Chrome或读取原游戏资源。

10项单元已通过，包含模拟Playwright启动失败后静态server/thread清理（均fake，无socket/process）。实际命令：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p test_service_npc_browser_driver.py -v
```

唯一独有产物目录 `var/t556-unit-01/`，包含 `tests.log` 和 `archive-manifest.json`；manifest记录日志字节数/SHA，临时单元目录自动清除。首次普通sandbox写日志因任务树不在可写root被拒，未启动检查；随后按分派授权提升该离线写入并执行成功，未调整环境或读取主树缓存。root验收集成后按里程碑规则归档必要日志，再统一核对补丁等价和无独有成果、清理本任务worktree/分支；agent提交后停工。

## root 实际离线验收

原e33991b集成为e06b942；root10单元0.013s通过。该提交实际Chrome var/t556-service-npc-browser-01 exit0，84/90分别324/450生产sprite检查，12帧RGBA/锚点/时钟及774次绘制像素零差；root检查两张截图，227来源完整当前一致、42 tracked与Git一致，browser/Playwright/staticserver全关闭。报告截图原样归档evidence/t556-service-npc-browser-01，主核evidence/t556-root-verification.json。未登录服务器，不等于实图/Windows原客户端视觉验收。
