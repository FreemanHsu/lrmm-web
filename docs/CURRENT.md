# 当前持续任务
完整复现1707原客户端并交付可长期使用的猎人MM网页客户端。整体未完成，不报百分比。统一历史入口PROGRESS，范围FEATURES，接口CONTRACTS。阶段历史已移至tasks/T186-199-handoff-history.md及各任务单。

## 仓库、运行和操作权
- /Users/jun/Repos/lrmm-web，codex/1707-complete-client，无remote/适用AGENTS；只维护此实现。当前冻结92b0b11，之后文档/短任务改动以git为准。
- 自有网关PID31196/parent31190/session64741，cwd本仓库，127.0.0.1:18800；后端加载665360d，46个gateway文件在T193前与该实际基线完全相同，静态web为92b0b11。不擅停未知进程。
- T193结束实际offline6/retry0/connectedfalse/readyfalse，last_close epoch5 complete=true、login+manager+zone。游戏及SQL操作权均已释放；下次操作先核当前事实。所有子agent无实服权。
- 入口http://127.0.0.1:18800；启动LRMM_PYTHON=.venv/bin/python sh scripts/start.sh。本地配置/缓存可用，不公开、不依赖Windows客户端启动。

## 最新实际结果与资产
- T186单次05成功创建新slot1/name1707120701/type0/level1/head8569/6,5,5,5；独立重登仅02仍listed，旧slot0公开行不变。生产journal已created_unverified/listed/sent/completed，UUID deb012e1-81f9-43d5-80d6-5fa6cd480fe1。禁止删除/改写/重跑首次创建。
- T19002只读存档已验：uid1/slot1、serial7716319698333339649，hero1、其它guild/item/pet/quest/skill五表0；now_zone130/init_layer254/revive130/speed4/skill_point0，console已退出。此证据在首次入图前，不冒充入图后SQL。
- T193首次真实入图通过，源码92b0b11/Chrome159.0.8154.58，2026-12-06T22:49:37–40Z：offline4→选择/online5→offline6；唯一06、Zone64/69各1，零重试，真实SSE与正常页面。地图130/(134,157)，gold0、hp16/max16、空背包/装备/宠物/skills、完整pet/skill屏障、skill_points0。初始与退出前资产SHA ff4103795673f4a800c26d609eaf32d0a51eacf4b517e595a9a934914e4bb02c。未移动/攻击/NPC/资产操作。
- 新角实际外观key0:0:0:8569，hair-layer4-v2 atlas成功加载、80背包/20宠物槽与零金币HUD通过。root复算85源文件、46实际资源及5截图hash，查看status/bag裁剪。证据evidence/t193-created-character-entry-live-01。这不是Windows完整视觉对照或入图后存档；首次入图工具不可重跑。
- 旧arlen1707最后实际入图仍T175：111/(176,116)、gold4172224835、8宠、31item；active0/1/2=1318/2035/2034，pocket0/1/2=543、3/4=419。3704槽18×986，79空；806槽17×1未用未卖、6162槽5×1、107槽6×3、170槽10×1。稳定资产SHA58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4。T193只核旧02公开行，不是资产SQL重验。
- 用户806×1/100GP许可已于T099执行并T115独审，不再购买。旧806 serial7716259040861298689；旧最新SQL历史T128merged。

## 已集成与边界
- T191/192地图130全引用/像素/四图导航及离线Chrome通过，现T193有实际首次加载。预览点127/128只离线，不是出生点；当前真实134/157。
- T194/T196纠正显式颜色目标layer4头发；T197支持条件空装备与版本profile拒绝旧错层缓存；1367Python+全部JS无跳过，T198另9unit及Chrome216clip逐像素对比通过。报告evidence/t197-avatar-hair-offline.json与t198-hair-avatar-browser-01。
- 完整Windows显示格式仍待：未染层旧RGB555与染发RGB565混合。其它type/装备/坐骑/特殊外观及全资源覆盖未完成。
- T199静态140条原gate无130关联；NPC383/(134,151)choice2包含任务、负物品8423×999、礼物、六次AddHench、称号、传送057/254与复活点写入。不是普通免费传送，不得按283策略放行。当前部署/同名覆盖/完整后置条件待验。
- T154首次Manager结果0→重试1根因未证；创建实服拒绝/断线/全名称域、多类型及永久未知恢复仍待。T145只有纯召唤双证模型，尚未API/UI/实服。

## 活跃短任务与下一步
- root：公共接口、审查集成、真实操作、证据验收、当前状态。优先新角退出后只读存档，再推进383打开/奖励完整契约与召唤API/UI。
- T200：tools/check_created_character_entry_save.py、tests/unit/test_created_character_entry_save.py、tasks/T200-created-character-entry-save.md；准备固定新角色入图后SQL核验，仅离线。没有SQL操作权。
- T201：tasks/T201-starter-grant-semantics.md、可选tools/research_starter_grant.py；静态审核383负物品/正奖励/宠物添加的前置、容量、失败与通知。
- T202：tasks/T202-pet-summon-adapter-review.md、可选独占review测试；审查T145生产接线位置、共享锁与代际/取消，禁止公共改动。
- T186–199均已交付停写；当前共享checkout独占路径，不自动提交、不共享写缓存。真实测试仅root登记单一权。
- 后续仍保留完整矩阵：成长技能、宠物经济、任务多人、原版视觉、全资源、长时兼容；任何单次闭环不等于总体完成。

## 授权与秘密
本地实现和普通移动/切图/战斗/拾取/关闭自有连接已获授权；不得删除重置、消费重要或不明资产、DB写入、改概率、影响共享服务或无关玩家、付费或公开发布。T102旧system.dat误读已披露，禁止重读/复述；只读精确已知EXE/ASM/SCT/固定镜像成员。凭据仅现有helper内存，绝不stdout/argv/报告/截图。旧证据保留原路径/hash，新记录严格区分静态/离线/合成/真实。

## T200实际存档通过，操作权释放
已完成root独占console只读SQL，固定uid1/slot1新角，98181f2/digest94bd6ed0c81501f836eacfc774c00845a5362ce5f9d73d683517a902c3287f73。gateway未改仍PID31196加载665360d，必须offline6/retry0/fullclose5三连接。仅7短SELECT；无游戏动作、写库或首次入口重跑。每query核退出，结束释放。T204只写独占tools/tests/task与私有var资源；不改gateway/web/cache/HEAD。T201/T202已交付停写。

T200实际01/98181f2通过：同serial/创建字段、now_zone130/x134/y157/gold0、init_pos_layer已为0、revive130/speed4；六表hero1其余0，全部console退出，HTTP仍offline6/fullclose5。root复算source、归档evidence/t200-created-character-entry-save-01.json，SQL权释放。后端磁盘T205正在改，运行31196仍旧665360d，下一实服必须重新核加载版本。
活跃：T205独占pet_summon_session.py/standalone.py及session测试任务单，接独立pet_operation/API；T206静态奖励variant1研究；T207独占前端review回归测试任务单；root独占web与总文档，T204交付资源已root重建5unit+5assets通过。当前未提交召唤/UI/NPC资源不冒充实服验证。

T205/T207/T209已冻结交付并root审查：后端22+独审10/前端15，默认修复历史fixture后1434Python+全部JS通过；T204/208 NPC383像素/28实际离线Chrome通过，共享cache已root构建与manifest登记。当前唯一执行子任务T210准备实际离线Chrome召唤操作工具，无启动权；root统筹归档/冻结，实服仍offline6，尚未部署新backend。T206确认奖励variant1须先type4 NPC 9F→BE/A4复活，不能放宽variant0召唤门禁。完整记录见tasks/T205-208-integration.md。
