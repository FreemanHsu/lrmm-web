# T648：宠物合成只读查询玩家界面

2026-12-08，基线 c727011，独立 worktree `/Users/jun/.codex/worktrees/t648/lrmm-web` / `codex/t648-pet-synthesis-ui`。本任务仅离线界面、接线和 Node 验证；待 root 集成与实服验收，不表示完整合成完成。

## 可操作范围

正常工具栏新增“宠物合成查询”，复用 play-shell 的展开/收起与焦点处理，不改整体视觉。玩家选择附近服务，打开合成服务，再按方向选择不同主/副口袋宠，点击“查询合成条件”。取消未发送选择零 POST；窗口关闭走本地服务 close，已发送查询继续等待服务器消化；无执行入口、A0、客户端抽签或资产写入。

DOM 前缀为 `pet-synthesis-`：`list/open/close/window/tax/main/sub/preview/query/cancel/result/status`；正常面板 ID `pet-synthesis-panel`，全局 `window.petSynthesisUI`。空结果 result 文本为空；恢复快照清主/副选择，但当前有效服务器结果仍显示，绝不自动 open/query。

服务以 capability 的 map/open/query/read_only 和当前 NPC id/resource 校验。NPC同 key 被新资源复用时清除旧选择。两源提交完整 world.pets 记录，绑定 generation、当前完整源与 service revision。与 T647 对齐首范围：口袋槽0–19、不同槽、variant0、stats_current、完整14属性与原120B、packet projection、两宠 equipment_slots0/items与durations全0、角色无装备；不以 HP 是否大于0推断存活形态。当前六宠同性并不阻止只读查询，提示已知普通性别条件，不把所有0结果唯一归因为同性。

结果只由 SSE/snapshot 决定，HTTP仅为发送回执。0显示“当前组合无法合成（0%）”；255显示“未满足配方门槛”；1–100显示服务器率；其它值明确暂无法解释，不clamp。原五字段留在 state；正常界面不展示实现术语。失败扣级仅跨度大于0显示 minLoss 到 minLoss+span−1；跨度0不推算范围。没有金币报价或本地估价，说明“查询不消耗宠物或金币；合成执行暂未开放”。

## 生命周期与互斥

open/query以安全 UUID 单flight发送，close绑定当前intent/pending优先于service。在线pending关闭不释放忙锁；旧回复不重新展开窗口。服务revision、完整源（包括同generation的属性变动）或入图变化都会清选择和旧结果。查询发送后源变化会锁存该request的结果失效，不将晚到结果绑定到新源。旧epoch与旧revision SSE丢弃；迟到HTTP不覆盖较新的SSE或恢复快照。网络未知只刷新状态一次，无后台重查/重发。

公共传输仅新增通用 beforePost hook；服务特定busy门禁在 world-player 创建 LiveConnection 后一次安装。其他面板经济/移动POST在查询未决时被挡，模块自身open/query/close仍由其单flight校验；logout/resync/fault保留正常退出/显式恢复。原post调用绑定未变。clear/非online释放旧本地flight与closeFlight，serial隔离迟到HTTP，避免旧请求悬挂永久阻断新login；同代在线pending仍保留服务锁。

live-connection 两处 SSE allowlist 加当前epoch隔离，world-player 补sync/event/clear、移动/共享角色gate和统一paint列表。旧面板部分按钮可能仍可见可点，但公共发送门禁先于fetch拒绝并显示提示；后端独占互斥仍为权威，不把前端门禁当安全边界。

## 离线验证

- `node tests/js/test_pet_synthesis_ui.js`：19组通过，覆盖完整两源请求体、取消零发送、0/255/正常/未知率、失败扣级、同源选择拒绝、在线pending关闭、完整源变化、旧epoch/revision、HTTP/SSE竞争、同代快照、未知无重发、恢复不重复刷新、离线悬挂HTTP后logout/login、正常导航接线、其他面板经济/移动发送拦截及退出恢复放行。
- `node tests/js/test_play_shell.js`：通过；仅按 root 追加授权更新面板清单一行。
- `node tests/js/test_live_connection.js`：通过。
- `node tests/js/test_pet_revive_ui.js`：10组通过。
- `node tests/js/test_pet_revive_payment_ui.js`：21组通过。
- `node --check web/world-player.js`、`node --check web/pet-synthesis-ui.js`、`git diff --check`：通过。

未运行实服/API/SQL/Chrome、进程/配置/凭据/共享生成缓存操作；未新增实服driver。Node使用合成state与DOM，不能冒充浏览器或真实C2证据。`scripts/test.sh` 未改，需 root 将新测试纳入默认检查。T649 已收到DOM与最终正常玩家文案合同，浏览器/恢复验证由root统一操作。

## 交付与清理

交付后停止修改，等待root验收。全部必要源码、测试和本文均入提交，不依赖本工作树var产物；临时编辑脚本仅在/private/tmp，不是验收证据。root里程碑验收、核补丁集成/无独有成果后可按CONTRACTS清理本任务树和分支。本任务不自行删除工作树、不动main、不对外推送。

## T647交叉审查后的ready时序补正

首提交856d63c已由root集成7df6e5c。T647离线交叉发现：生产LiveConnection先将ready=false，再await hydrateLive/UI.sync，最后置ready=true并发送不含epoch的本地ready事件；首版始终ready=true的fixture掩盖了恢复结果不绑定、入口未重绘的问题。此次增量在UI中处理该本地ready，仅在当前boundEpoch/world且连接已ready时重新核对保存flow并重绘，不发送请求；仍拒绝旧epoch事件、未就绪或已清空状态。

新增测试直接执行生产LiveConnection.sync，断言hydrate内ready=false、结果为空且入口禁用，随后无epoch ready解锁首次入图、在新页面恢复0/255结果，并验证同页旧选择在快照后清空、当前50%结果恢复；全程禁止fetch/POST。另验证ready不能复活已清空/不匹配epoch的快照。专项现21组通过；生产连接和play-shell回归及语法/diff检查通过。修复仅UI、专项测试和本文三文件，未改root正在处理的默认测试发现规则或其它字段。仍为离线验证，真实硬刷新由root/T649执行。

## root集成验收
本任务已停止并顺序集成。T649冻结aee2f58真实正常UI查询/取消/刷新/显式恢复/退出通过，44非认证原包、全资产与截图根审见evidence/t649-root-verification-01.json。实际C2=0000000304五字段，GP1717867及六宠/背包/成长/任务保持，offline270/retry1/close269。仅查询子范围，无A0/随机成功失败/本次SQL/原始出站C1声明。公共默认回归失败与修复边界见evidence/t647-t648-regression-01.json，不改原failed日志。
