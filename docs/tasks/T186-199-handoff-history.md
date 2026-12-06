# T186–199 承接历史快照

以下是T193首次入图后整理前的CURRENT历史内容，不代表当前操作权。当前事实见../CURRENT.md。

# 当前持续任务
完整复现1707原客户端并交付可长期使用的猎人MM网页客户端；整体未完成，不报百分比。PROGRESS为历史入口、FEATURES为矩阵、CONTRACTS为公共契约。

## 仓库与运行
- /Users/jun/Repos/lrmm-web，codex/1707-complete-client；无remote/适用AGENTS。旧Documents只研究，不维护第二实现。
- 最近实测冻结665360d8fee599ce5571038166ea30fa6fc9047c，证据185978c；地图130实现冻结4e08ee6。后续工具与当前记录以git实际状态为准，不覆盖。
- 自有网关PID31196、session64741，127.0.0.1:18800，加载665360d。旧26654/26647在offline4完整关闭后只终止自有子进程，session73188退出143，五端口释放后重启。
- 当前实际offline4/retry0/connectedfalse/readyfalse，last_close epoch3 complete=true roles login+manager。所有游戏与SQL操作权释放，子agent无实服权。重启或下一操作前仍核实际进程/状态。
- 可玩入口http://127.0.0.1:18800，LRMM_PYTHON=.venv/bin/python sh scripts/start.sh；本地配置/缓存可用，不公开服务，不依赖原Windows启动。

## 本批最新真实结果
- T186首次创建已成功执行且不可重跑首次创建工具：新slot1/name1707120701/type0/level1，head8569、提交属性6/5/5/5。单次05结果0→真实02新列表；实际SSE listed与新selection_id，旧HTTP409被换代守卫拒绝。正常cancel后独立登录仅02仍listed，再完整cancel。offline0→selecting1→offline2→selecting3→offline4；无retry/04/06/Zone。
- 生产var/character-creation-journal.json现为created_unverified/listed/sent/completed，request_id deb012e1-81f9-43d5-80d6-5fa6cd480fe1。保留记录，禁止删除/修改以重发；listed不是SQL保存证明。
- docs/evidence/t186-character-creation-live-01，源码665360d、Chrome159.0.8154.58。root复算全部源码与4截图hash并查看创建/重登图；旧slot0完整公开02行不变。首次创建前fresh T167第五轮uid1/slot1六表全0，console正常退出、offline0，归档t167-creation-slot-readonly-05.json；此空槽已被创建使用，不再是当前空槽。
- T187配置只读：S_Data.s_hero四type出生地图130/层254/速度4/四base4/点5/三bonus item0；源5639e83，console退出、旧gateway offline4/retry0未变。证据t187-creation-profile-values-01.json。层254不是坐标；配置不证明运行Manager内存或首次Zone奖励/金币/宠物。
- 默认sh scripts/test.sh 1286Python+全部配置JS通过，无资源/地图跳过，var/t186-prelive-default.log；T186/T188共35离线mock root重跑通过。不是实服拒绝/中断/全名称域验收。

## 角色与资产保护
- 旧arlen1707最新实际入图仍T175：map111/(176,116)，gold4172224835；8宠，active0/1/2=1318/2035/2034，pocket0/1/2=543、3/4=419。
- 31item=20袋+11装备；3704槽18×986，79空；806槽17×1未用/未卖、6162槽5×1、107槽6×3、170槽10×1。稳定摘要58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4。T186只核完整02公开行，不冒充旧资产SQL重验。
- 旧角色最新SQL仍历史T128 merged。唯一806×1/100游戏GP授权已在T099执行并保存，T115独审；不重复购买。旧806 serial7716259040861298689。
- 新1707120701从未06/Zone；初始金币/宠物/物品/技能与持久化待查。不得使用旧重要三宠腾位验证，不消费不明价值资产。

## 当前短任务归属
- root：公共接口、顺序集成、真实操作、证据复核与总状态。当前归档T186，准备T190核对和130支持。
- T189已交付停止，独占docs/tasks/T189-map130-readiness.md：实际精确130.xmp及66依赖解码/466对象引用通过；现有代码仅057/111/112，130尚无缓存/注册/页面脚本，不可直接首次入图。
- T190准备只读新存档工具：tools/check_created_character_save.py、tests/unit/test_created_character_save.py、docs/tasks/T190-created-character-save.md。只允许固定uid1/slot1，metadata门禁/名字布尔比对/数字字段/六表计数；未联网、root审查后执行。
- T191已交付/root集成4e08ee6，130定向构建/8unit+14assets/四图导航通过，五缓存已记manifest；浏览器与实服待验。原修改归属：tools/build_world.py、tools/build_preview.py、tests/assets/test_world.py、tests/unit/test_map_registry.py、docs/tasks/T191-map130-build.md。不构建共享缓存、不改web；root接页面入口并独占构建。预览点只离线演示，真实cell只认66。
- T178–188均已交付停写。各agent不得改公共文件/运行服务/接管操作权，禁止自动提交；产物由root复核后进入相应状态。

## 下一步直接推进
1. 归档并冻结当前T186真实证据，审查T190固定只读保存工具/负向测试，登记rootSQL权后执行，保存对应源码/环境/查询/退出证据。不用listed冒充存档。
2. 集成T191和页面130载入，root独占定向构建/缓存清单，明确覆盖130资源/通行/前端异步/离线浏览器；新人物世界外观可能尚无组合缓存，需核实际首次记录。
3. 准备新角色首次明确选择/06/实际端点/66地图位置/完整初始屏障/69及正常退出；现端点只映射20167/20168，未知端点不猜转发。必须先有130资源支持，再root操作，原角色资产保持。
4. 接T145纯召唤意图到会话/UI，新增专用角色自然取得普通测试核心；继续全矩阵技能成长/装备经济/NPC任务/多自有会话/资源/长时兼容与原Windows对照。任何单里程碑不代表总体完成。

## 保留缺陷与范围
- T154首次Manager返回0→既有自动重试1原因未证；后续正常会话不消除问题，不接受0/固定sleep/放宽验收。
- 创建实际拒绝、取消在途/断网、未知恢复核对、全部类型/非ASCII原名策略、Windows视觉尚未验；journal只是单条本地耐久记录，非SQL事务或完整恢复。
- T145 PetSummon仅纯双证模型，未接API/UI/实服；生命周期/代际移动已有回归，但召唤收回交换仍待。
- 静态地图对象动画/尾部、装备坐骑全外观及世界资源覆盖仍未完成。

## 授权与秘密
- 可自主本地开发/普通移动切图战斗拾取/关闭自有连接；不可删除重置存档、消费转移稀有或不明资产、DB写入/改概率、影响共享服务/无关玩家、付费或公开发布。
- T102旧system.dat误读泄露事件已披露。严禁重读/复述；旧资料仅精确白名单EXE/既知ASM/SCT/过滤文件，镜像仅固定Manager可执行成员。凭据仅既有helper内存，绝不stdout/argv/截图/提交。
- 新证据区分静态/离线/合成/真实及源码指纹；历史报告/路径/hash保持，不改写过去。

T192准备离线Chrome四图切换/130显示工具，独占tests/browser/test_map130_offline.py、tests/unit/test_map130_browser_harness.py、docs/tasks/T192-map130-browser.md；无启动权限。T193准备新角色单次06/Zone64+69/只读初始快照/退出工具，独占tests/browser/test_created_character_entry_live.py、tests/unit/test_created_character_entry_harness.py、docs/tasks/T193-created-character-entry.md；需T190存档证据和root审查后才可执行。三agent均禁止真实操作。

T192实际Chrome159离线01通过，3截图/全部web+工具hash已root复核；四次切图、代际隔离、合成零宠位置覆盖/取消和缺图拒绝通过，零API/外部/WS/页面错误。归档docs/evidence/t192-map130-browser-01。T190工具主审与24mock通过，整合默认1323Python+全部JS通过，无资源跳过（var/t191-integrated-default.log）。下一root独占SQL执行T190；目前未查询。T194仅调查未装备type0原外观条件映射，独占任务单/固定研究工具，不推定新角色实际装备。

## 当前操作权 T190
root独占只读SQL，固定uid1/slot1新角色；冻结ea2739a，digest41e868309acaee18d28de49d4e2dc36df4e00aa259fd7792aebe89de7e47595b。网关仍PID31196/session64741加载665360d，全部gateway源码与当时实测hash相同，web为4e08ee6动态静态文件；查询前后要求offline4/retry0/fullclose3 login+manager。只读11短SELECT，不入图、不触碰journal/旧资产；结束验证console退出并释放。

## T190失败与当前控制台状态
真实01在11条查询最后hero_count_after初始login_or_shell等待超时；工具未发布部分hero/count，不标保存通过。前10条已完成正常退出由流程位置旁证，不作为单项SQL数据验收。独占控制台仅发送换行的inspection01为unrecognized；随后只清自有输入Ctrl-C、条件root_shell才exit的recovery01仍unrecognized，未停止服务/发SQL/读凭据。两次HTTP仍offline4/retry0/fullclose3不变。失败/检查/恢复已归档，root仍保留控制台操作权，待重新确认login提示后才读SQL，不重发创建。
T195仅离线缩短T190重复console登录次数：六固定count分两组3条UNION ALL、保持短命令/精确marker与域/逐queryoffline/source/退出检查，不加sleep/重试或延长超时；实际getty/串口原因未证。独占T190 tool/unit及T195任务单，禁止联网。

T190 inspection03已实际观察login/console_logged_out=true，93字节仅分类未存原文；无knownnotice，不能确认getty限流假设。HTTP前后offline4/retry0/fullclose3不变。T195两组三count使总查询7条，29mock/root33相关通过；root继续独占SQL，准备新报告重做，不重发创建。

## T190第二轮已通过、操作权释放
f8d20c2，digest a088a54eba4a2468068fbf7bd4670ebfb9db951917f20696d7c4f060dbeb177e：stored_creation_observed。固定uid1/slot1/name匹配/type0/head8569/level1/6,5,5,5/skill_point0，serial7716319698333339649；now_zone130/init_layer254/revive130/speed4。六表计数hero1，其余guild/item/pet/quest/skill均0。每次console正常退出、前后offline4/retry0/完整close3不变，root复算全sourcehash；证据t190-created-character-save-02.json。当前游戏与SQL权均释放。只证明此时存档，不证明首入资产/崩溃事务耐久。
T194+T196已独立确认既有tint错层：动画+0x40层表、+0x50为layer4头发；当前bodylayer1染色错误。旧T002/T010/T012保留并将新增纠正引用。T197独占avatar两个builder、对应assets两测试及unit空装备测试/任务单，修hair-layer4-v2与显式0装备，不写web缓存。root负责前端版本/完整快照门禁、原资源重建与验收。

T197 root已接web profile/完整68空槽门禁，三组资源重建、4项全clip原word像素/17JS通过。默认首次因纯unit导入Pillow失败，修lazy依赖后第二次1367Python+全部JS通过无skip，日志t197-default-02；assets-manifest仅导出正确profile。T198准备独立Chrome三组72clip展示工具，无联网权。T193 root已审29mock，但实际未执行；当前T19002存档报告仅后端/SQLhelper需同源，当前页面/地图由T193独立钉住，不因纯外观修复盲目重复SQL。

当前网关仍加载665360d且gateway代码零改动；静态页面/资源已更新hair-layer4-v2，不存在在线会话。T197第二次重建输出hash与更新manifest一致；旧explicit染body包留在ignored缓存历史但catalog/manifest拒绝。完整Windows显示格式仍单独未验。

T198实际离线Chrome159通过：216clip中点canvas逐字节差异0、11拒绝构造前门禁、零API/外部/WS/页面错误、全部hash稳定；root复算/查看两组图，证据t198-hair-avatar-browser-01。T197修复满足已确认错层及条件空装备支持的离线验收；Windows全格式/全帧、实服显示仍待。下一步冻结本批后root独占T193新角色首次入图，无asset动作。

## 当前操作权 T193（首次入图）
root独占现有配置uid1/slot1/name1707120701，冻结92b0b11，source digest e686a70d2a1de95b178264b62ece5c9264f838e9b34a1e29e8f657252dde9317。PID31196/parent31190/session64741，cwd本仓库，46个gateway文件与实际T186加载665360d完全一致；静态页面为当前92b0b11。2026-12-06T22:49Z核HTTP offline4/retry0/connectedfalse/readyfalse。T19002结束22:35:53Z，字节SHA1ea91ea557f34a2adf37c54a3f8ff2e391c3db74e296d242eb3494e0749e7cc4；工具再次核完整close及freshness。仅正常选新角一次06、自然首次初始化、读取实际状态和正常退出；无NPC/移动/资产操作。结束核同轮完整关闭后释放。T199静态交付已停写；所有子agent无操作权。
