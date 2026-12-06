# 当前持续任务
完整复现1707原客户端并交付可长期使用的猎人MM网页客户端。整体未完成，不报百分比。统一历史入口PROGRESS，范围FEATURES，接口CONTRACTS。阶段历史已移至tasks/T186-199-handoff-history.md及各任务单。

## 仓库、运行和操作权
- /Users/jun/Repos/lrmm-web，codex/1707-complete-client，无remote/适用AGENTS；只维护此实现。当前集成48d38eb与c7e0b61静态证据归档，之后短任务改动以git为准。
- 自有网关PID39791/parent39784/session62225，cwd本仓库，127.0.0.1:18800；后端已由root启动加载48d38eb（之后仅研究/工具/文档无生产变化）。旧PID31196在offline6完整关闭后停止，session64741退出143、全部旧端口释放。不擅停未知进程。
- 新进程当前offline1/retry0/connectedfalse/readyfalse、world/selection/last_close为空、packet_counts空、zone_connections0。epoch1来自已完成创建journal watermark（character_creation_session.py），不是登录活动。游戏及SQL权已释放；T212工具修正fresh boot门禁后由root独占执行。所有子agent无实服权。
- 入口http://127.0.0.1:18800；启动LRMM_PYTHON=.venv/bin/python sh scripts/start.sh。本地配置/缓存可用，不公开、不依赖Windows客户端启动。

## 最新实际结果与资产
- T186单次05成功创建新slot1/name1707120701/type0/level1/head8569/6,5,5,5；独立重登仅02仍listed，旧slot0公开行不变。生产journal已created_unverified/listed/sent/completed，UUID deb012e1-81f9-43d5-80d6-5fa6cd480fe1。禁止删除/改写/重跑首次创建。
- T19002首次入图前只读存档已验：uid1/slot1、serial7716319698333339649，hero1、其它guild/item/pet/quest/skill五表0；now_zone130/init_layer254/revive130/speed4/skill_point0，console已退出。此证据在首次入图前，不冒充入图后SQL。T200实际后置SQL另确认同serial/map130/x134/y157/gold0、init_layer0、revive130；六表hero1其余0，全部console正常退出。
- T193首次真实入图通过，源码92b0b11/Chrome159.0.8154.58，2026-12-06T22:49:37–40Z：offline4→选择/online5→offline6；唯一06、Zone64/69各1，零重试，真实SSE与正常页面。地图130/(134,157)，gold0、hp16/max16、空背包/装备/宠物/skills、完整pet/skill屏障、skill_points0。初始与退出前资产SHA ff4103795673f4a800c26d609eaf32d0a51eacf4b517e595a9a934914e4bb02c。未移动/攻击/NPC/资产操作。
- 新角实际外观key0:0:0:8569，hair-layer4-v2 atlas成功加载、80背包/20宠物槽与零金币HUD通过。root复算85源文件、46实际资源及5截图hash，查看status/bag裁剪。证据evidence/t193-created-character-entry-live-01。这不是Windows完整视觉对照或入图后存档；首次入图工具不可重跑。
- 旧arlen1707最后实际入图仍T175：111/(176,116)、gold4172224835、8宠、31item；active0/1/2=1318/2035/2034，pocket0/1/2=543、3/4=419。3704槽18×986，79空；806槽17×1未用未卖、6162槽5×1、107槽6×3、170槽10×1。稳定资产SHA58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4。T193只核旧02公开行，不是资产SQL重验。
- 用户806×1/100GP许可已于T099执行并T115独审，不再购买。旧806 serial7716259040861298689；旧最新SQL历史T128merged。

## 已集成与边界
- T191/192地图130全引用/像素/四图导航及离线Chrome通过，现T193有实际首次加载。预览点127/128只离线，不是出生点；当前真实134/157。
- T194/T196纠正显式颜色目标layer4头发；T197支持条件空装备与版本profile拒绝旧错层缓存；1367Python+全部JS无跳过，T198另9unit及Chrome216clip逐像素对比通过。报告evidence/t197-avatar-hair-offline.json与t198-hair-avatar-browser-01。
- 完整Windows显示格式仍待：未染层旧RGB555与染发RGB565混合。其它type/装备/坐骑/特殊外观及全资源覆盖未完成。
- T199静态140条原gate无130关联；NPC383/(134,151)choice2包含任务、负物品8423×999、礼物、六次AddHench、称号、传送057/254与复活点写入。不是普通免费传送，不得按283策略放行。当前部署/同名覆盖/完整后置条件待验。
- T154首次Manager结果0→重试1根因未证；创建实服拒绝/断线/全名称域、多类型及永久未知恢复仍待。T145纯召唤双证模型已由T205/207接入API/UI，仍无实服召唤证据。

## 活跃短任务与下一步
- root：公共接口、审查集成、单一真实操作及总状态。已集成6168fa8召唤API/UI与NPC383资源，bec7249为T210最终文案/实际离线浏览器报告。
- T211：只读部署工具tools/check_starter_npc_deployment.py、固定Lua绑定研究tools/research_starter_npc_binding.py、unit/task。只准备，不实际console；必须在旧gateway offline6阶段先执行，磁盘新代码与加载665360d分别记录。
- T212：已有新角色被动重登入图工具/对应unit/task。准备normal login/select/退出，禁止重跑首次T193；待T211后核自有网关离线并协调重启加载冻结新代码，再root运行。
- T200–210均已交付停写；T205/207/209独审集成，T210真实Chrome8合成场景/7截图通过两轮，零API/外部/WS错误。root复算192源/47缓存/7截图并查看，不算实服召唤。T200后置存档实际已确认、console退出，证据evidence/t200-created-character-entry-save-01.json。
- 召唤仍仅variant0存活三装备槽；T206确认383奖励variant1须NPC type4单只9F复活→BE/A4，再单独召唤；复活尚未接线。不消费旧重要资产，不放宽状态校验。
- 当前所有实服操作权释放；唯一下一真实安排为root T211只读console，随后T212新代码被动重登。不可在检查前擅自重启丢失offline6基线。
- 全范围仍保留：成长技能、宠物复活/收回/交换、经济任务多人、原版视觉、全资源与长时兼容。部分新增静态研究仍用精确临时原exe/Lua副本，后续将关键窗口/脚本归档为可追踪有限证据，不能让接续仅依赖临时目录。

## 授权与秘密
本地实现和普通移动/切图/战斗/拾取/关闭自有连接已获授权；不得删除重置、消费重要或不明资产、DB写入、改概率、影响共享服务或无关玩家、付费或公开发布。T102旧system.dat误读已披露，禁止重读/复述；只读精确已知EXE/ASM/SCT/固定镜像成员。凭据仅现有helper内存，绝不stdout/argv/报告/截图。旧证据保留原路径/hash，新记录严格区分静态/离线/合成/真实。


## T211 操作权（已释放）
root独占只读console，目的核对两Zone脚本、NPC383配置及映像；不登录游戏、不改资产。2026-12-07执行前核实PID31196/parent31190/cwd本仓库，offline6/retry0/完整close5。工具冻结1f0ce564f1e5891ce6ede10312937df41d76733a；加载665360d。结束条件三次读取各退出、离线身份不变、报告复核；未结束前其他执行者不得console或游戏。

T211三次真实只读核验已完成并每次console退出；两Zone各125Lua、NPC383=[383,51,130,134,151]及实际映像一致。8次HTTP离线采样保持offline6/close5。root复算12来源hash并归档evidence/t211-starter-npc-deployment-01.json与static-binding-01.json；不证明VM绑定，不启用choice2。T212已审查23mock通过，待冻结并加载新版。

T213有限原字节归档已集成c7e0b61；root archive-only和显式full-source复验及8unit均通过。59窗口/10,984B+1975B Lua，后续复验不需临时原源；不包括T199地图/gate/NPC表。T214只读审查383菜单接入；T215准备A4纯状态归约，真实T212期间不得修改生产源。
