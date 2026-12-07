# T561 — 003 正常网页离线浏览器工具

基线 `b4a176c`，隔离树 `/Users/jun/.codex/worktrees/t561/lrmm-web`，分支 `codex/t561-map003-browser`。仅新增本任务说明、`tests/browser/test_map003_offline.py` 与 `tests/unit/test_map003_browser_driver.py`。未修改公共实现、既有测试、CURRENT 或共享缓存。

## 有限交付

新工具导入无副作用；直接复用 T198 的 `static_files`、`request_kind`、SHA 与预算常量，不修改旧模块全局，不调用旧 main 或 T192 hydration。预算沿用：1024 静态文件、512 MiB 输入、512 浏览器请求、180 秒工作阶段、2 MiB report、每张截图 16 MiB；常规 Playwright 操作 timeout 15 秒，清理另计。正常 index 使用随机 127.0.0.1 端口，排除 18800；只放行同源、无 query/fragment、allowlist 静态 GET；API、外部请求、WebSocket 全部拒绝，service worker 禁用。新临时浏览器 context 不继承认证或恢复标记。

通过正常页面展开“调试与验证工具”，从默认 057 经正常 dropdown 切换 `057 → 003 → 111 → 003`。暂停仅固定离线动画采样，不改 renderer、world 数据或在线状态。每一步检查正常 title、角色与首宠 preview 坐标、三宠可通行/静止、全 flags 长度与 nav 逐字节匹配、metadata 长度、canvas 图像及角色/宠物绘制队列。003 两次检查页面内 flags/metadata base64 与原 world.json 完全一致、256² 网格、498 对象、16384 地砖、原 flags 统计、明确 offline preview purpose 和正常“离线演示点”说明。003 图集检查实际解码尺寸及全部地砖/纹理引用边界。

运行前五产物 SHA 必须精确匹配 `docs/evidence/t559-map003-source.json`；工具/依赖/evidence 和全部可服务静态文件前后 SHA 必须一致。只写全新 `var/t561-map003-browser-*`，不覆盖旧目录。四张阶段截图都有 `OFFLINE · 无实服 · 离线演示点不是出生点` 标记；失败保留已取得测量、截图、`failure.txt` 原 traceback，并尝试失败截图。浏览器、Playwright、server 分别清理，任何清理/源稳定性失败均不能 passed。报告超预算则失败并保留精简报告与已有独立文件，不伪造完成。

## 实际验证与运行交接

agent 仅执行：

```sh
PYTHONPATH=tests/unit /Users/jun/Repos/lrmm-web/.venv/bin/python -B \
  -m unittest test_map003_browser_driver -v
```

7 项通过，0.009 秒，无 skip。覆盖导入惯性/复用、fresh 目录、五产物集合与指纹、网格/离线/坐标拒绝、003 专属来源与 preview、atlas 越界、preflight 失败留档且不打开资源。单测末尾打印的 failed JSON 是刻意缺输入的负例，unittest 本身通过。未运行 Chrome、server、网络、API、实服、凭据、registry、共享 cache 或进程管理；未重跑 T559 原像素/源解析、36+17 Python/Node 或48路径4101边既有导航证据。

root 集成提交后在已构建主库运行，不能直接把无 cache 子树的 preflight 失败当视觉结果：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tests/browser/test_map003_offline.py \
  --output var/t561-map003-browser-01
```

以 root 实际 report、四张截图及 source hashes 验收；agent 交付不是浏览器通过。T561 只证明正常网页003离线预览显示，不证明原 Windows 全像素等价、在线入图、真实移动/切图、断线恢复、任务领取/掉落/提交。相关实际闭环由 root/T560 继续；不以本报告设审批节点。

本树无独有 var 产物。验收集成后按里程碑规则核补丁等价和成果归档，再清理停止使用的树/临时分支；保留活跃或待验成果。提交交付后 agent 停工。

## root 实际离线Chrome验收

a30d767→56a576b；root7纯单元0.008s通过（stdout的failed preflight是负例预期输出，不是真实Chrome失败）。56a576b实际工具exit0，正常057→003→111→003四测量/截图，全部五产物指纹及网格/metadata/nav匹配。root核229来源、39Git、四截图hash并目视两003；server/browser/Playwright全关闭。报告截图evidence/t561-map003-browser-01，主核t561-root-verification.json；无新实服/合成在线状态/Windows视觉结论。
