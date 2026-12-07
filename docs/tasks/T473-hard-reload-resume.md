# T473 硬刷新后的只读连接恢复

基线 `ff876f586acba61ae6ac8d65abec959d96c4eccf`；任务仅修改 LiveConnection、新增离线回归及本文档。复用 T471 已有存取 confirmed 证据，不重跑经济动作；未访问网络、API、SQL，未启动/停止进程，未改资源缓存或浏览器驱动。

## 行为

`LiveConnection.resumeIfRequested()` 在本页面尚无连接操作、且同源同标签页 `sessionStorage['lrmm.resume.1707.v1'] === '1'` 时调用现有 `attach()`：GET config、打开 SSE、GET state。不会发送 POST、登录、选角、移动或重发经济意图。返回 `Promise<boolean>`；true 仅表示 attach 已建立当前 generation 的流，实际 ready 仍由后续权威快照及 UI hydrate 完成。重复调用复用第一次 Promise；配置失败保留同一 rejected Promise，不自动另开流；用户仍可显式同步。没有准确标记或存储读取不可用时返回 false，零 API/SSE 请求。已有手动连接/关闭 generation 的实例不会被迟到启动调用覆盖。

用户 connect 只有配置已确认 standalone、即将发送登录时才写入 marker；未知/拒绝登录结果也只保留只读恢复能力。显式 attach 在 standalone 配置确认后设置。唯一持久值为布尔字符串 `1`，不保存 token、账号、角色或资产，不访问 localStorage。存储访问或写删抛错不会破坏手动连接。

成功且仍属当前 generation 的 disconnect（包括取消选角）清标记；有效当前 offline 快照清标记。未知/失败注销、旧 generation 迟回、失效流状态和旧 epoch 快照不会清掉当前标记。close、refresh、重连中/切图中/选择中等非 offline 快照保留标记。配置、SSE、快照与 hydrate 的已有 generation/stream 防护保持生效。

## root 接线

本子任务不修改 `web/world-player.js`。root 在所有 UI 对象初始化、事件绑定和页面初始化完成后调用一次：

```js
live.resumeIfRequested().catch(e=>networkStatus('同步尚未完成：'+e.message));
```

不得调用 connect 代替 resume；不能把 resolve true 当作 ready 或资产恢复验收。原 BFCache pageshow/refresh 与手动同步入口保持原职责。部署前已有页面若从未执行新版 connect/attach，不具备 marker，需要一次明确手动同步建立标记；不可自动探测无标记静态页面。

## 离线验证

以下均通过：

- `node tests/js/test_hard_reload_resume.js`：18 组回归，覆盖准确标记范围、无 marker 零请求、标记写入时点、仅 GET/SSE 恢复、重复调用、未知/拒绝登录与注销、成功取消选角、迟回 generation/config/state、旧 epoch、存储 getter/方法抛错、配置失败及手动恢复、attach/close/refresh 和 legacy 兼容。
- `node tests/js/test_live_connection.js`：已有完整连接、SSE 失败重试、hydrate 竞态、owner 稀疏槽位与 generation 隔离通过。
- `node tests/js/test_character_selection_transport.js`：已有显式登录、只读 attach、取消选角、旧 epoch 隔离与重复注销通过。
- `git diff --check` 通过。

未验：真实 Chrome 硬刷新、真实存储策略、现有地图及 UI 的最终接线、真实服务 ready/移动/资产恢复、重登持久性及 SQL。单测使用 VM 中独立 sessionStorage mock，仅证明模块逻辑；不冒充浏览器实测。root 继续已有玩家功能闭环，用只读恢复与必要正常移动完成验收，不重复存取。

## 里程碑清理

提交交付后本子任务停止写入。无独有 var 实服材料。root 在里程碑验收后统一核对 agent 停用、补丁等价/实际集成、无未保存独有成果并归档必要材料后清理本任务 worktree/临时分支；保留主集成、main、用户及活跃/未验收分支，不重写历史或推送。

## root 集成追加

16ef758→f2a9ded，root接线f6f09f5；全部默认Node/资源/地图/轨迹通过，无资源跳过，证据evidence/t473-root-integration.json。实际Chrome离线01捕获3个ERR_CONNECTION_RESET导致SkillAllocationUI缺失，报告failed原件保留；测试server沿已有音频/回避术测试扩大backlog到128，初始化门禁改为最终selfEvasionUI且零错误，02五组通过，页面无意图标记零API启动。此测试仅合成权威状态，不能证明实服硬刷新。两轮报告/截图见evidence/t473-storage-offline-01/02；root逐字核5个源和全部HTTP响应。

root追加旧startup config迟到失败隔离：当generation已改变，resume promise返回false，不把旧异常交给页面catch覆盖当前网络提示。原18组中新增reject竞态分支，与LiveConnection和选角transport回归再次通过，var/t473-late-config.log。
