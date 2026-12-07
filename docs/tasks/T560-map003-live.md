# T560 — 057↔003真实移动、刷新与自有连接恢复验收驱动

基线b4a176c；仅新增本任务驱动、纯测试和本记录。独立有限工具，无历史经济驱动导入；基本Chrome/持久化守卫沿T557，导航沿T552生产Navigation/Simulation，关闭沿T255 attempt/public/实际有序Zone语义。root唯一实际Chrome/网关/实服执行权。本子任务不接触实服、API、SQL、凭据、registry、进程、root缓存。

当前输入严格pin T557 report `before_normal_close`、terminal和root验收：offline158/retry0，slot2/1707120702/type0，057[86,90]、钱包4100、13槽（12槽3704×3）、六口袋宠且无出战/装备/任务。全量player、inventory、pets（含120B和origin/hash）、skills/SP、quests字段比较，只排除map、player.cell/entity_id。时效/HP/MP/数量无例外；受伤或任一漂移停止正常流程，保存失败证据并只做自有连接清理，不补药或修复资产。

正常UI登录/选角，057当前collision的native分段移至attr101（x179..181/y83..86），以实际B0/B1、66/六67/68/69屏障进入003 layer103（x22..26/y178..186），不得用离线[127,127]。入口附近由当次collision在x22..28/y178..187内选择一个固定相邻目标，一次小段真实移动，同会话页面刷新零POST；生产`/api/resync`一次关闭当前连接，由生产已选角色复用机制重入003，再正常走attr103（x19..21/y179..187）回057 layer101（x173..177/y81..89），正常UI退出。

仅login/select/resync/logout各1 POST、总move≤40；恢复自动复用slot2，不额外select或login。生产`live.move`固定每段target+当前generation/epoch，不直接wire。057规划限x80..181/y65..115；003限x19..30/y176..190；实际metadata按x-major，排除其它attr≥100及当前可见kind4怪物4格以内。A*只选有限路径，生产native从模拟参考点及真实reported cell双验；模拟只规划/节奏，必须有匹配epoch/request_id的实际75及SSE wire_update。gate只由实际新entry完成，未知/超时不补发旧意图。无NPC/战斗/拾取/经济/宠物动作；不能把本范围称完整003玩法。

公开epoch预计159→160；resync attempt161、回057公开162、offline163，但动态按实际B0/B1和连接数验证。last_close匹配attempt161，而不是公开162；同Zone为1个zone，B1则2个有序zone角色，不去重。retry只允许显式resync带来的1次。fresh66/UI collision与新entry_generation核对，运动缓存/旧request清空、恢复新attempt移动发送数为0；不注入旧事件或重放旧请求。刷新仅GET/SSE，保留entry和请求计数，允许无关邻居/心跳被动包。

600秒总正常预算；每步有界等待。固定loopback、GET/API白名单、精准armed POST、来源/静态hash、fresh var目录、root PID/loaded source和独占lease attestation。未知结果立即poison，仍预留唯一logout；不明所有权/多余retry时不碰替代会话，报告root_action_required。失败不因清理成功改为passed；保留report最新terminal和实际截图，后续修复不得重跑旧动作。

root集成后先生成源摘要并冻结commit。运行形式：

```sh
python3 -B tests/browser/test_map003_live.py --print-source-digest
python3 -B tests/browser/test_map003_live.py --preflight-only \
  --source-commit "$T560_COMMIT" --loaded-gateway-commit "$T560_COMMIT" \
  --source-digest "$T560_DIGEST" --before-epoch 158 --gateway-pid "$T560_PID" \
  --exclusive-root-lease --root-lease var/t560-root-lease.json \
  --root-lease-sha256 "$T560_LEASE_SHA" \
  --offline-state docs/evidence/t557-offline-final-state.json \
  --offline-state-sha256 9396ec92cd1a3b384d562d66993b4829da73b8a8495f026afda04a09acfd54e5
```

实际执行将`--preflight-only`替为`--execute-map003-live --output var/t560-map003-live-01`，由root启动fresh158网关后进行。lease字段与T557相同但purpose含T560。import/help/digest/preflight均不连接网关，不读账户配置；无配置/缓存不算产品回归。

纯离线验证：

```sh
python3 -B -m unittest discover -s tests/unit -p test_map003_live_driver.py -v
python3 -B tests/browser/test_map003_live.py --print-source-digest
python3 -B tests/browser/test_map003_live.py --help
```

16项纯测试覆盖实际历史完整资产、duration/HP/MP/六宠raw变异拒绝、B0/B1同Zone/跨Zone屏障、旧75/错误generation/epoch拒绝、40 move/单resync/无恢复select预算、unknown不重试、异常唯一logout、旧attempt和新attempt关闭、额外retry/替代角色隔离、GET零动作、preflight无网络、实际归档057碰撞和合成非对称003 gate/monster路径拒绝。一次初步离线规划发现网格索引误用y-major，已按生产Navigation的x-major修正并增加非对称gate回归；不是实服失败。有限归档057规划8段到出口（仅离线规划可达性，不称真实移动）。实际Chrome/地图画面/实服移动/恢复/原始非认证66资产比对待root执行；截图和既有capture原包由root复核，本工具不读共享运行缓存。完成有限测试与提交后停止；本树无必要独有var产物，里程碑验收/集成后root核补丁等价与干净状态再清树分支。

## root实际01（未验收）
源83ffaf1，16单元0.880s通过后执行Chrome。四次057真实75已匹配；随后下一段native候选为空，未进入003。最新collision离线重现No new bounded native segment，属driver规划假定待修，不能称地图功能失败或验收通过。唯一正常logout完成至offline160/retry0，完整资产不变。docs/evidence/t560-root-failure-01.json与t560-map003-live-01保留原report/两截图，root目视失败截图显示057[134,87]正常画面；保存位置仍需fresh66。自有网关30240及隧道已释放，五端口free。修复后续跑须使用新离线基线，不重用158或重发旧request。

## 实际首轮失败后的有限修复与续跑入口

root在83ffaf1真实执行01：四次75正常且资产保持，后续离线规划失败；未进入003，没有刷新/resync。自有正常cleanup记录attempt159/offline160/retry0，旧失败保持failed，不追加成功解释。已归档证据由root提交cca542c；本补丁依赖其中三个精确JSON，子树仅复制供离线测试，不提交副本。

实际报告SHA `7b0a02e7e65a3c47971bd839f0bec6945c4fe29963a11528f1d99b927c596a0f`。重放before_owned_cleanup完整碰撞revision23：pacing成功，参考点[134,87]；`No new bounded native segment`来自候选集仅为单一A*路径前缀。[135,86]至[146,83]的12候选从参考点均native成功，但从实际75旧起点[122,86]均stalled于[123,84]/[126,86]。相对entry revision0增加115阻挡格，其中NPC207/[128,86]在x127..129/y86..87的六格由0变7；该NPC在第四次发送前已出现，第四段已正确绕行。后来观察的NPC978/1348/1420均在y93，不能归因为第四段突然失效。

最小修复保留全部gate/怪物/边界、旧reported路线和两端native证明；原候选全拒绝时，另试参考点8个相邻格，限不增加距出口的Chebyshev距离、仍排除旧reported路径。真实fixture选[135,87]，参考native为[134,87]→[135,87]，旧reported native仍从[122,86]绕过NPC抵达，不移除任何原安全校验。下一次动作仍要求新的真实75，不重发120或前四个请求。失败摘要仅允许四条固定导航stderr原因，不输出任意stderr/命令参数。

新增显式`--resume-first-failure`只接受上述失败、`docs/evidence/t560-offline-final-state.json` SHA `472966df2d9ccace2299300df5a4bc14fdcf777d3dea9bafda817be89efc7d91`、root失败复核SHA `aca75ff4cc622f156f0e5eb216ae38590729e97550e1929210210af52c73dccb`，三个pin加入源摘要。必须`--before-epoch 160`和对应新root lease，fresh gateway无继承last_close。初始fresh66只能是057且落在上次实际75明确native路径[122,86]→[134,87]之一；不能把target当保存位置。资产仍逐字段对T557。无通用任意resume，不跳过本轮真实登录/移动/003刷新/唯一恢复/回057/退出。

root以原运行命令加`--resume-first-failure`，更换before epoch为160、offline文件及SHA为上述值，使用新的提交/摘要/lease和fresh输出目录。新epoch预期161→162、resync attempt163、回057公开164、offline165，仍按实际动态验证。续跑位置不在固定路径或资产变动即失败并自有清理，不扩大允许坐标。

新增真实fixture回归不使用实服：从root已归档report读取完整collision+75，确认旧候选法必败、修复目标双native通过；验证resume初始fresh66仅接受路径中的起点/中间点/终点、拒绝preview及任意邻点；显式mode、exact160和pin约束。尚未真实执行修复后的移动，不能将离线回归称已解决实服完整闭环。

本补丁实际纯测试命令同上：19项通过（1.180s，无skip），其中3项为首轮真实失败/限定resume新增回归。未执行Chrome、网络、游戏或新资产操作。

## root实际02验收
source552e3f9，root19纯测试1.286s后真实Chrome执行：161新66确认057[134,87]，六move及两B0完成003[25,183]小移动[26,183]、同会话刷新零POST、唯一resync后163新66恢复[26,183]且零旧请求发送，返回057[177,87]/164并正常下线至165/retry1，close attempt163。完整资产保持。root核208源/149Git/85静态、92原非认证包/四66、四主截图；证据evidence/t560-root-verification.json与t560-map003-live-02。自有32179网关及隧道已释放。仅入口通路验收，非全003玩法/任务/Windows或新SQL证明。01失败原样保留。
