# T329 现有地图通行状态与正常移动 UI

基线 `8242af9`；独立分支 `codex/t329-map-collision-ui`。按用户最新推进方向，直接完成现有地图→点击移动→服务器确认→刷新恢复的接线，复用 T320–326 机制证据，不追加原机制研究或重做已完成实服操作。与 T328 的公开合同保持一致。

## 已交付

- `map-collision.js` 严格核当前地图资源 metadata 的 schema/profile/map/XMP SHA、256×256、完整 projection 身份、非负安全整数 revision、固定 scope/complete=false、初始列表布尔值、规范 Base64 与精确 flags/attrs 长度。两数组先完整解析后提交，属性保持原 u16le。无 EE/NPC 计数重放。
- 缺 metadata 的旧缓存保留既有有限路径、状态 unavailable；新资源有 metadata 时缺 projection、unavailable、错 SHA/profile 或坏数组失败并暂停移动，不能静默降级。unavailable 接受 root 确认的 schema/map/epoch/entry_generation/revision0/reason/completefalse 形状。
- LiveConnection 在 hydrate await 前绑定 `world.map_collision.entry_generation`；加载完读取当前完整版本，同入图旧快照不会回滚新 SSE。刷新、SSE 重开、切图、关闭及迟到旧 source 回调均隔离；加载中坏投影也不能被旧 hydrate 再置 ready。
- 导航完整替换，active 时 `npc_blocks` 不再 OR 叠加。动态变化仅重新规划已有服务器目标，不新发或重发动作，不生成服务器坐标；已有在途边仍按原模拟规则完成并等待权威修正。
- 正常点击使用当前 flags；阻挡显示“该目标不可通行”，未同步暂停；悬停仅显示可通行/此处受阻，不暴露 flag/metadata 计数术语。旧会话移动 HTTP 返回不改新世界提示。
- 页面脚本已经接线。新 helper 被既有 `web/*` ignore 规则覆盖，提交时 force-add，仅此源码；root 可登记 `.gitignore` allowlist 和 `scripts/test.sh`。

## 离线验证

以下全部通过；未连接实服、未读取账号、未操作 SQL/SSH、未修改共享缓存或网关进程。

```sh
node tests/js/test_map_collision.js
node tests/js/test_live_connection.js
node tests/js/test_npc_blocks.js
node tests/js/test_owner_move_transport.js
node tests/js/test_owner_pet_review_regressions.js
node --check web/navigation.js
node --check web/world-player.js
git diff --check
/Users/jun/Repos/lrmm-web/.venv/bin/python tests/browser/test_map_collision_offline.py --cache-root /Users/jun/Repos/lrmm-web/web
```

Node 专项覆盖字段与长度/规范 Base64 错误原子拒绝、u16le 属性、revision/entry/epoch、缺资源兼容、完整替换与清除、旧 NPC 覆盖隔离、路径重新规划不发请求、await 期间新投影、坏投影暂停、有效 snapshot 恢复、buffered SSE、同流重开、替换后旧 source 回调以及加载中非法数据不得恢复 ready。

Chrome `159.0.8154.58` 使用当前手写页面源码、只读主库生成图集和明确合成的合同数据。报告 `var/t329-map-collision-browser/report.json`，截图 `offline.png` 带离线合成标记；最终零 JS/console 错误、零真实 API 请求。仅内存 move spy 记录一次正常 `/api/move` 意图。真实鼠标点击当前阻挡格子后显示阻挡文本、请求数不增；解除阻挡时正常 command 只形成一次意图，坐标未擅自移动。另验外观 await 时更新、快照恢复、坏数据后恢复、切图旧结果隔离及 close 清身份。

浏览器 harness 调试曾遇首次资源等待超时（未收集到具体资源错误），以及未滚动到 canvas 导致物理鼠标点击未命中；修正 harness 的错误记录与滚动后最终通过。不是实服故障或实服通过证据。工作树自身无生成 cache，未用缺文件结果判产品回归。

## 剩余边界

T328 网关集成、正常资源构建、真实服务器移动/刷新恢复由 root 继续。上述 Chrome 仅证明真实浏览器中的离线接线；不冒称实际 EE/NPC、完整碰撞或服务器移动验收。仍保留 `complete=false` / `static_regions_and_observed_npc_primary` 范围；不新增玩法或协议动作。

## 主 agent 集成
root逐读helper/LiveConnection/world/nav，集成61b1958，登记默认Node专项与源码ignore白名单。主库完整default2765 Python+全部JS通过；root实际Chrome159离线专项通过，图像已目视，明确离线合成标记，零API/JS/console错误。归档evidence/t329-root-offline；不冒充实服。
