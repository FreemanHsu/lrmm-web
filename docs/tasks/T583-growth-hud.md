# T583：真实成长后刷新会话 HUD

共同基线 `18387bc5a99e2194688ffa9458d952187dd4bba7`，独立分支 `codex/t583-growth-hud`。限定修改 `web/world-player.js`、`tests/js/test_growth_hud.js` 和本记录。已阅读 CURRENT、CONTRACTS 的自然成长约定、T581 任务记录及 `evidence/t581-root-verification.json`；复用 T581 已核的 B8 等级 6→7→8 与网页摘要仍 Lv6 的证据，不重新调查协议。

根因是会话摘要仅由 `hydrateLive` 入图时写入，`GameplayUI.event` 已正确将当前 `player_growth` 投影到共享角色对象，摘要未重绘。提取同一个 `paintSessionStatus(epoch)`，首入图仍使用新快照；当前本人、就绪且同 epoch 的成长事件在原 GameplayUI 投影后重绘摘要，只读取已校验的 `liveWorld.player.level`，不直接采用事件等级、不计算派生等级、不新增请求。经验单字段事件继续显示已有等级。旧流、旧 epoch 和事件有效性仍由原 LiveConnection 边界过滤；其它事件业务未修改。

离线验证：

- `node tests/js/test_growth_hud.js` 通过：运行实际 hydrateLive/liveEvent 函数、GameplayUI 投影和 LiveConnection（仅替代无关渲染依赖）；首入图 Lv6、同 epoch 6→7→8、经验更新不清空等级、错误字段/非本人不覆盖、旧/未来/缺失 epoch、旧流、失效回调和未就绪隔离、恢复快照及旧事件不污染新会话、零 POST。
- `node tests/js/test_player_growth_ui.js` 通过，复核现有 u64、等级/属性及边界投影。
- `node tests/js/test_growth_transport.js` 通过，复核现有成长收据传输边界。
- `git diff --check` 通过。

以上仅离线合成测试；未运行 Chrome、实服、API、SQL、服务进程、配置或共享缓存操作。root 负责将新 Node 测试接入默认检查并执行实际网页/实服验收。本任务无 var 产物；交付后停止，待 root 集成验收后按里程碑规则清理工作树和临时分支。

## root实际验收
T586实际931ca2a同会话epoch181从Lv8自然B8升Lv9；03-combat-1.png的HUD与角色面板同步显示9，原BC成长与B6经验不抹掉等级。root目视并核原包，evidence/t586-root-verification.json。HUD修复本子任务已验收，原采集driver仍因核心筛选KeyError失败，不能混淆。树caebfc2已停工，准备按补丁等价/bundle规则清理。

本里程碑已清理T583树/临时分支/附件；完整binary patch等价、clean且零独有ignored/var，完整bundle verified。证据evidence/t583-worktree-cleanup.json。main/root/T578保留。
