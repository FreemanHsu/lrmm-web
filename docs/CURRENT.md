# 当前持续任务
完整复现1707原客户端并交付可长期使用的猎人MM网页客户端。整体未完成，不报百分比。统一历史入口PROGRESS、功能范围FEATURES、公共接口CONTRACTS。

## 仓库与运行事实
- 仓库 /Users/jun/Repos/lrmm-web，分支 codex/1707-complete-client，无remote/适用AGENTS；不维护旧目录第二份实现。当前已集成3f3821d；T218及root集成正在冻结，其他修改以git为准。
- 自有网关PID39791/parent39784/session62225，cwd本仓库，127.0.0.1:18800；加载48d38eb。磁盘后续383菜单/A4/任务状态改动尚未加载。旧PID31196在offline6完整关闭后由root停止，旧脚本64741退出143、端口释放后启动本进程。
- T212最后正常退出：offline3/retry0/connectedfalse/readyfalse，last_close epoch2 complete=true、login+manager+zone。当前全部实服/SQL操作权释放；再次操作必须先读取实际状态。所有subagent无实服权。
- 入口 http://127.0.0.1:18800；启动 LRMM_PYTHON=.venv/bin/python sh scripts/start.sh。现有本地配置/缓存可用，不公开、不依赖Windows客户端运行。
- 新进程启动offline1/last_close null来自已完成创建journal水位，不是游戏活动；T212严格门禁核固定T186公开record及空packet/transport，不删除或改写journal。

## 测试角色与资产
- 新角色1707120701，uid1/slot1/type0/level1/head8569/属性6,5,5,5，serial7716319698333339649。T186已创建，T193已首次入图；禁止重跑创建/首次入图工具或删除存档。
- T212新版实际重登仍130/(134,157)，gold0/hp16/max16，空背包装备宠物技能、skillpoint0。资产SHA ff4103795673f4a800c26d609eaf32d0a51eacf4b517e595a9a934914e4bb02c。无移动/攻击/NPC/消耗操作。
- 新角最新SQL仍T200（98181f2）后置只读：同serial、130/(134,157)、gold0、init_layer0/revive130/speed4、hero1其余guild/item/pet/quest/skill五表0。不是T212源码重新SQL验证。
- 旧arlen1707最新完整入图仍T175：111/(176,116)、gold4172224835、8宠31items（20bag+11equip）；active1318/2035/2034、pocket0/1/2=543、3/4=419。3704槽18×986、79空；806槽17×1未用未卖、6162槽5×1、107槽6×3、170槽10×1。稳定资产SHA58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4。
- T212只核旧slot0完整02公开行未变（SHA5ea3a42b09fe03ea9259399dfe6191b5336f46d9ef94c5fffb164a25385b80e9），不是旧资产SQL重验；旧最新SQL仍T128merged。
- 用户806×1/100GP许可已在T099执行/T115独审，不再购买。旧806 serial7716259040861298689。

## 已验与重要边界
- T193首次新角入图及T200后置SQL已归档；T212实际Chrome159在a0733cf工具/48d38eb同字节生产下被动重登，1→2→3、正常三POST/三连接关闭、零retry。root复算246源/49资源/6图并查看，evidence/t212-created-character-reentry-live-01。
- T212实际kind5/383/(134,151)映射np028成功加载；截图仅当前renderer孤立帧，非世界合成或Windows视觉。T208为28合成时点像素检查，二者不混称完整视觉验收。
- T211工具1f0ce56在旧665360d/offline6网关下完成3次固定只读console，各自退出。两Zone各125Lua、NPC383配置[383,51,130,134,151]及映像一致；不证明运行Lua VM。证据evidence/t211-starter-npc-deployment-01.json及static-binding-01.json。
- 383 choice1基于部署/原脚本只读取名并返回菜单，仍写Lua全局name/req；3f3821d已含open-only策略和原名下拉显示。choice2是25调用的复合奖励/任务/六宠/称号/传送/复活点写入，无整体ACK/回滚，继续禁用，不能冒充普通免费传送。
- 普通variant0召唤API/UI已接，T210实际离线Chrome8合成场景通过，不是实服召唤；收回/交换主动入口仍待。T215 A4严格口袋variant1→0/HPMP=max接owner投影，原字节证明6E与record30同状态字节，已修死亡variant与A4旧status残留。root75定向tests及alias archive/full-source复验通过；无9F/实际费用/复活/召唤证据。
- T21359原字节窗口+1975B Lua、T215状态别名17窗口均仓库内可复验；默认不依赖临时原源。T217进一步证明43才是任务全量、44是合成技能；42/57/66称号字段已定位，纯状态接线实施中。
- 最近默认1506Python+全部配置JS通过（var/t211-213-default-01.log，无资源跳过）；这是T215/T218生产变更前，当前集成后需新回归。

## 活跃任务与下一步
- root：公共接口/顺序集成/独立验收/全部真实操作。T215/T216/T217交付已审查集成3f3821d。root已写quests/nickname前端严格epoch/stream投影、真实dispatcher hooks及3 integration tests，等待T218冻结与默认回归。
- T218已交付：42/43/57/66字段、五坐标/latch、24unit；root接线/3 dispatcher/JS及T216初态联验。初版phase枚举误约束已修；默认01的召唤封存事件顺序回归已修，原测试不改，默认02进行中。
- T216：固定新角色仅正常login/select/383 open/close/logout工具已交付20mock过，尚未真实执行。待全部生产冻结，root核offline3并仅重启自有39791，登记新PID/加载版本后执行。choice2及其它动作均禁。
- T219：原type4复活服务入口/9B/9C/税原字节/费用UI只读研究，限专属工具/task，不改生产。中间推断不作为事实，等最终源证据；无实时type4/税配置或费用授权操作。
- 下一真实操作只安排T216菜单，连带记录新任务/称号初态；随后复合奖励意图及后置核对、type4单只复活和普通召唤，优先专用新角/自然普通样本，不消费旧重要资产。
- 全范围仍保留：创建拒绝/中断、成长技能、宠物完整管理/合成、经济任务多人、原版视觉、全地图/资源、长期与浏览器兼容。任何单闭环不代表总目标完成。

## 授权与秘密
本地实现及普通移动/切图/战斗/拾取/关闭自有连接实验已获授权；不得删除重置、消耗重要或不明价值旧资产、DB写入、改概率、影响共享服务/无关玩家、付费或公开发布。凭据仅现有helper内存使用，不进入stdout/argv/报告/截图。T102旧system.dat误读已披露，禁止重读/复述；只读精确已知源。历史证据不重写，新增记录区分静态/离线/合成/真实。
