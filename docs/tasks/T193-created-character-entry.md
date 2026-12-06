# T193 · 新角色首次明确选角入图工具准备

2026-12-07，分派基线 HEAD185978c 加 root/T191 地图130工作树。**仅准备，未运行真实入口。** 只新增本任务三个分派文件；未访问配置、HTTP、游戏、SQL、Chrome、进程、生成缓存或 Git。读 CURRENT/CONTRACTS、T186/T158/T142、真实入口/页面源码与已归档脱敏 T186；运行的只是 bounded offline mocks。

## 首次进入的边界

固定新角色 slot1/name1707120701/type0/level1，原 slot0 受保护。真实流程只有正常 `#character-login` → 实际02恰旧/新两行 → 原生 radio 明确选1 → 正常确认发一次06 → 实际完整入图 → 本地只读技能面板 → 正常退出。首次进入可自然初始化奖励或存档，root 已单独授权此测试角色的自然初始化；工具没有任何移动、攻击、拾取、物品、技能施放、NPC、商店、创建、模板、删除、默认登录、第二次登录或自动重试入口。

初始 map/cell/金币/物品/宠物/技能均来自真实状态，绝不套用旧角色资产。T187配置只作为地图130的预期；观察其它地图即记录脱敏 actual-map 并失败，不猜端点或地图。生产 `client.py` 的未知端点拒绝原样保留，本工具不创建隧道、不改转发。130必须已有 world.json/world-data.js 和纹理指纹；浏览器实际地图/cell、注册表及加载资源必须匹配真实状态。

正常69屏障必须由实际完整 pets/skills 和 production readiness 到达。零物品、零宠、零技能都是合法完整结果，不要求旧八宠；实际非零宠则验证 origin120B/hash/地址、代际及 active motion/sim 对应。原始宠物 record_hex 只在内存验算，不进报告。金币/技能点/公开玩家字段、14项stats、全部袋/装备白名单、本人宠物公开字段与origin hash、skills白名单保留为初始快照；不保留 foreign entities、guild 名称、opaque initial_sections、认证或config。

初始快照先落盘，再检查正常页面HUD、背包/装备DOM及真实物品图标、技能行、实际出战宠物纹理/口袋核心canvas、实际头像精确装备/颜色key、supported与加载完成。角色占位不能通过；若实际外观缺失，保留已取得初始证据并仅退出自有连接，后续补资源/再次入图必须另立明确任务，不能重跑“首次”。报告 `first_entry_may_have_initialized` 在select发送前置true，即使之后失败也保留。

截图只裁剪本人status、纯坐标HUD、金币、只读技能、背包；不截canvas/全页/周边玩家/配置，不改UI遮名字。页面状态只读取真实 LiveConnection/gameplay/sim，无假SSE、页面状态注入或直接调用游戏动作。正常 Chrome executable 固定；真实成功要求正常SSE GET/200和实际页面状态。

## 启动门禁和前置报告

未来 root 审查冻结、核实加载源码并持独占操作权之后，必须同时提供：

```text
--exclusive-root-lease
--allow-first-entry-natural-initialization
--loaded-source-digest <root确认已加载的精确源码摘要>
--save-preflight <repository var下新鲜成功T190 JSON>
--save-preflight-sha256 <root审查固定的该报告字节SHA256>
--output <repository var下从未存在的目录>
```

`--print-source-digest` 是单独离线模式，不接受执行参数；准备阶段没有运行真实摘要模式。源码指纹含全部gateway Python、顶层web JS/CSS/index、全部实际导入T186→T175/T158/T142 helper、T190及SQL API/helper、固定T186报告，以及已导出的地图130全部缓存文件。真正执行前每次正常POST和结束复核源/HEAD。另记录正常页面实际200资源的文件hash并结束复核。root关于loaded source与独占权是外部核实声明，不是数据库/游戏原子锁。

T186报告固定 `docs/evidence/t186-character-creation-live-01/report.json`，SHA256 `a7805fb183e21708bbc9841cbe0574345eb30c7cc2f02baa09467c775b75c168`；必须actual_game_server/passed/relogin_listed/ended_offline/source stable，读取其完整旧02公开行SHA，在本次实际02中再次保护。

T190必须 `stored_creation_observed`、complete/read_only/console_logged_out、uid1/slot1、固定名字布尔/创建字段/正serial、唯一hero及六表计数，固定T186引用；不复制serial进T193。起止观察距当前≤30分钟，不可未来。全部offline观察必须和首次GET state的epoch/retry0/current last_close一致；runtime和SQL helper源子集必须与当前T193指纹一致。报告同时root显式字节pin。首次GET和每次login派发前重复核对；既有连接不启动Chrome、不清理。T190源变更/重启epoch变化/时效过期须另做只读核对，不绕过门禁。

## 所有权、一次预算与失败

固定 `http://127.0.0.1:18800`，拒绝远程、重定向、代理、WebSocket、query（包括空`?`）/fragment及非白名单API。GET仅config/state/events与现有静态文件；POST按阶段、owner epoch/retry0、完整selection_id/body匹配。login和select各只有一次发送预算，cancel/logout共用一次close预算，派发前消费，异常也不补发。

Manager00/02收发各1；只有选中新角色后06收发各1，03/04/05和其它Manager游戏操作全拒绝。Zone send只有64、69各1和无游戏opcode的空heartbeat；所有动作opcode拒绝。等待过程核epoch/retry，原offline计数在本轮epoch尚未开始前不误作本轮通信。

正常退出必须同轮 `last_close.epoch`、complete=true、精确login+manager+zone roles及offline epoch+1/retry0；还等待页面最终“已退出在线预览并释放独立游戏会话”，才完成正常关闭。失败cleanup先看当前所有权：waiting lobby优先同identity cancel，否则只logout自有epoch/retry；读取token后再核一次owner，lobby变化也拒绝。已经offline仍须同轮完整last_close；不因offline就伪称清理成功。waiting/online cleanup分别要求精确login+manager / login+manager+zone；若尚未达到这两阶段而部分连接失败，cleanup允许本轮实际已连接role子集，仍要求精确epoch/complete及白名单角色。身份换代/重试增长/已消费close时停止，不关闭未知会话，报告root_action_required。

运行期异常保存白名单partial report，外部异常仅类型、不留异常文本/console/trace；请求只保存固定path/method/stage、HTTP状态及opcode计数。不删除journal、不补偿资产、不重登。初始公开观察不是SQL持久化、原Windows对照或完整初始奖励逻辑证明。

## 离线验证

```sh
python3 -B -m unittest discover -s tests/unit -p test_created_character_entry_harness.py -v
```

27项通过。覆盖inert import、全部opt-in、独立digest、源/HEAD漂移、固定slot/name/类型及完整body、URL/API/阶段守卫、单login/select和共享close、T186字节pin、T190成功/过期/未来/源/epoch/名字/字段/计数门禁、旧02完整保护、完整空集合与实际非零宠/物品、readiness与代际、禁止opcode、地图/外观/HUD资产缺失、同轮完整关闭、cleanup owner换代/读token中变化/close已消费、秘密脱敏。

四个完整main纯内存mock分别证明：成功仅login/select/logout并等待最终断开文案；lobby异常只cancel；外观失败先保留initial_public再logout；owner丢失只login/select且不cleanup POST。mock截图为临时目录测试字节，**不是浏览器图像或实服证据**。测试mock替换所有HTTP、Chrome、源码/cache读取和commit调用，没有执行真实main模式。没有全仓或资源构建检查。

交付后停止写入，等待root审查；T193真实首次入图仍未验收。

## root 主审补充
root阅读完整入口、所有权/请求白名单/退出及截图逻辑，修正两项工具假设并29mock通过。SQL证据绑定当前gateway/SQLhelper与固定报告，不强求历史SQL时的网页文件与当前页面相同；本次入口工具另外钉住全部当前网页与地图源/资源、每POST复核，允许经审查的纯展示修复不重查无关SQL。0x66有原stats，但命名hp/max_hp仅后续0xBC才有且不是REQUIRED屏障，报告仅保存实际出现的这两个派生字段，不伪造也不因未到BC误判入图失败。
T190第二轮存档通过已归档；未执行T193。首次执行前仍需root确认新外观资源/源摘要及30分钟内同offline身份前置。

## root实际首次入图验收（2026-12-07）
冻结92b0b1169bdc849297f2cf2d39322581ed738b53，源摘要e686a70d2a1de95b178264b62ece5c9264f838e9b34a1e29e8f657252dde9317；加载后端665360d且46文件相同。Chrome159.0.8154.58，T19002新鲜13分钟且原offline4身份匹配。唯一正常login/select/logout，06及Zone64/69各一次，零重试。实际130/(134,157)、gold0、hp16/max16、空item/equipment/pet/skills，完整屏障、skill_points0；当前外观0:0:0:8569确切hair-layer4-v2 atlas加载并80/20槽HUD同步。初始资产摘要ff4103795673f4a800c26d609eaf32d0a51eacf4b517e595a9a934914e4bb02c，退出前相同。正常offline6，close5完整login/manager/zone。无移动/NPC/资产动作。
归档../evidence/t193-created-character-entry-live-01/report.json（SHA9b815deda1b8f59b938add894b1e7c2d19a87e8dac573589f683e23bffc8fc9a）与5裁剪图。root复算85源码和46实际加载资源、5截图，查看status/bag。此为真实首次入图/本人界面/空装备资源加载证据，不含Windows完整画面比对或退出后SQL。root操作权已释放；首次工具严禁重跑。T200准备后置存档观察。
