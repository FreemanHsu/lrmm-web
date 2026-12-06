# 当前持续任务
完整复现项目1707原客户端在现有测试服的功能，交付可长期使用的猎人MM网页新客户端。整体未完成，不报百分比；范围/历史入口PROGRESS、FEATURES、CONTRACTS。

## 代码与运行事实
- 仓库/分支：/Users/jun/Repos/lrmm-web，codex/1707-complete-client，无remote/适用AGENTS；不回退/覆盖用户改动。旧Documents仅研究。
- 最新冻结提交cab14a3（T178–184创建提交/本地耐久记录/离线Chrome及静态初始配置），此前e545201、f0c75fe；实际git为准。
- 当前T178–182创建提交已冻结cab14a3；默认1190 Python+全部JS通过，无资源地图跳过（var/t182-creation-submit-default.log）。UI末次权威未知终态修正后32创建/26选择JS组通过；3真实名称policy资源测试通过。T175第二轮真实Chrome159准备通过，证据t175-creation-prepare-live-02；首次工具遗漏07失败亦保留。
- 自有HTTP PID26654、父26647 scripts/start.sh、工具session73188（线索需复核），cwd本仓库、127.0.0.1:18800，加载f0c75fe；与e545201生产gateway/web零差异。实际T175结束offline4/retry0/完整close epoch3 login+manager+zone。
- 当前游戏与SQL操作权均释放；T175完成，不曾发送04/05。T178–182已提交cab14a3但未加载网关；agent无实服操作权。当前页面静态资源已更新而网关仍旧，仅离线检查，下一实服须先冻结/重启加载。
- 可玩入口http://127.0.0.1:18800，sh scripts/start.sh。配置/生成缓存已可用且忽略，未公开服务；日常无需原Windows客户端。

## 最新真实证据与资产
- T158（6bfbd65）真实Chrome选角：offline0→selecting1→刷新同身份→cancel/offline2→selecting3→旧select/旧cancel409→online3→logout/offline4，retry0。等待/取消零06/Zone；选择仅一次06，Zone仅64/69；两轮last_close complete真。docs/evidence/t158-character-selection-live-01。
- 最近真实角色arlen1707，地图111/(176,116)，gold4172224835；8宠active0/1/2=1318/2035/2034，pocket0/1/2=543、3/4=419。31item=20袋+11装备，3704槽18×986、79空；806槽17×1未用/未卖、6162槽5×1、107槽6×3、170槽10×1。稳定摘要58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4。
- 原角色最新SQL仍历史T128 merged，不把新空槽计数当原角色重新存档核对。806旧serial7716259040861298689。T158未SQL/无资产动作。
- T167第四轮真实只读SQL：uid1/候选slot1六精确BASE TABLE、12owner整数列核实；u_hero/u_guildmember/u_item/u_hench_1/u_hero_quest/u_HeroSkill计数全0；四次HTTP同offline4、console正常退出、源SHA一致。docs/evidence/t167-creation-slot-readonly-04.json。只证明该次有限取样，不是创建或永久空槽；尚未创建任何新角色。
- T167前三schema只读失败，最后已定位query等待超时，未取得COUNT；root只取消自有前台query/line，recovery02确认login。T173无JOIN两短SELECT方案成功，不证明旧JOIN成本/输入传输哪个导致超时；失败及恢复报告保留t167-creation-slot-readonly-failures。
- T154早先Manager0→既有自动恢复1仍根因未证，T155静态未发现认证字段/顺序回归。后续零retry不消除该问题；不得接受0/固定sleep/放宽验收掩盖。

## 本批集成与未验证边界
- T162纯属性draft；T165同Manager03唯一reader/有限发送响应/取消，T166独审修复HTTP取消毒化状态、阻塞drain关闭、旧完成结果；T175第二轮已实际加载并通过同Manager03准备。
- T164固定38源窗支持原27B正文：服务端多读1B来自对象内残留，不吞下一TCP帧；DB只用前12B名字。静态证据不等于真实05兼容/保存。
- T168固定原词表ASCII字母数字2–12B策略，原三源/canonical校验；中文/标点/WindowsACP仍完整范围待补。生成web/character-name-policy，build_preview整合。
- T169四类×三原完整静态人物，hb/he/hh层、555/565与原锚点验证；不是头像图号。生成web/character-creation，日常用缓存；Windows屏幕/显示模式/动画尚未对照。
- T170/T175历史创建准备已真实验收。当前工作树T182接onCreate，后端T178重建真实02/03请求，T179绑定会话，root唯一reader05→02并刷新selection_id；每Manager一次，拒绝后需新登录才能新建；既有角色可选。T180真实Connection/内存流18测试+相关152通过，尚无实际05。
- T176纯协调器/T177独审；T181本地单条耐久记录接在queue/mark_sending回调，pending fsync后才允许05写；非阻塞文件锁/CAS，未知重启保留、初始epoch/id水位提升，损坏只禁创建。记录不是SQL耐久或完整恢复；未知不得清文件重试。Root全链6测试通过，临时目录/var符号链接导致首轮测试setup禁创建，修canonical测试路径后通过，生产ROOT已canonical。
- T145纯PetSummon仍未接API/UI；旧重要active三宠不得召回腾位，自然419未管理/消费。

## 授权与研究约束
- 唯一806×1/100游戏GP许可已在T099执行并保存，T115独审；不得再次购买。无现实支付。
- 不能删除/重置已有角色或存档、消费/转移重要/未知资产、DB写入改概率、停共享服务或公开服务。当前slot1预检不代替临05前同账号/02空槽/单意图核验。未知结果不得重发或删除补偿。
- T102旧system.dat曾误读泄露凭据，已披露；严禁重读/复述。原资料只精准白名单EXE/既知ASM/SCT/过滤文件，镜像仅固定可执行成员；秘密不进提交/报告/截图。
- 主agent维护共享接口/集成/真实操作；短期agent限定独占文件。提交前按实际git status检查，无强制reset/覆盖/推送。

## 接下来直接执行
1. T175实际准备已验收并归档：offline2→selecting3→单次03→reload GET/SSE缓存恢复→12原预览/分点→本地返回→原slot0单次06→online3→offline4；资产摘要不变/无retry。未创建、未SQL、未Windows视觉对照。
2. 把T171接同Manager05→02、唯一创建意图/共享请求锁/写前与await后守卫/异常锁存与恢复核对，开启正常提交UI；用已核空slot1准备明确专用测试角色。临发送再核前置，原27B/成功拒绝/不明不重发/重登与只读新存档分别验收。
3. 接T145召唤/收回等管理，保护旧三重要宠物；继续全矩阵成长技能/装备经济/NPC任务/多自有账号/完整资源与原Windows对照/长时多浏览器，不将准备功能或单里程碑当整体完成。

## 当前短任务归属
- root负责所有共享接线、协议/状态契约、审查、默认回归、真实操作与证据归档；尚未创建新角色。
- T178请求重建、T179会话、T180唯一reader独审、T181耐久记录、T182提交UI均已交付停止写入。这些交付及root接线已冻结cab14a3；确切未提交文件以git为准。
- T183正常index/onCreate/post的Chrome159离线合成验收第三轮通过，13截图/174源码hash root复核并抽查3图，01/02失败亦归档。零真实API/远程/WS/选角请求；故意HTTP409的1条console错误属预期。前端冻结已解除，非实服证据。
- T184独占tools/research_creation_initial_profile.py、研究/任务单及必要unit：固定1707 Manager二进制静态确认type0初始地图/物品/技能路径；只允许已知单Manager镜像成员，其他配置成员先报root。无实服权。

## 下一步与未验证边界
1. 接收T183浏览器结果/修复，审查T184有限初始配置事实；将当前1190回归、3资源、reader/session/journal证据与源码指纹归档后冻结本批。T175只有历史准备验收，不能用旧no_submit工具验证当前提交UI。
2. root核自有26654 offline4/cwd/父再重启加载新冻结代码。准备有限单次新slot1/name1707120701/type0/head8569/属性6,5,5,5真实创建工具；临发送重新核六表空槽、同账号完整02/03和旧资产保护。工具和后续只读新存档核对先可审查，再单一root执行。无自动重发、无04删除、无稀有资产消费。
3. 实际05成功、原拒绝/取消/断线、刷新/重登/新角色独立入图、SQL存档仍未通过。中文/标点、原Windows外观/动作、完整未知结果自动核对等仍保留范围。
4. 继续T145召唤/收回、成长技能/装备经济/NPC任务/多自有账号/完整资源/长时兼容；不得把创建或一条新角色流程当总目标完成。

## 新短任务（cab14a3后）
- T184已交付/root full-source九窗通过。s_hero与u_hero使用同GameDB连接，真实库名未读；type0出生区/层是0基列3/4，初始物品25/26/27；gold未列入INSERT、skill_point显式0、初始技能+6e来源未证。不能把未读当前数值当默认。
- T185独占固定gamedata.s_hero元数据probe/tool/unit/task，只准备不执行。root要求补总列数查询防helper漏非ASCII尾列；完整列count/ordinal校验，三短只读SELECT、同offline epoch/retry/complete、秘密仅helper内存。待审查后root独占SQL运行。
- T186独占首次创建live工具/unit/task，只准备不执行。固定slot1/name1707120701/type0/head8569/6,5,5,5；同03→单05→02→正常退出，再独立登录只读02确认新角色；两轮都禁06/Zone，SQL/新首入图另验。须fresh<=15min T167六表空槽报告同code/epoch；T167没有retry字段，由T186 firstGET绑定retry0。未知/拒绝不重试，正常及失败均仅清理自有上下文。root最终审查与操作，agent无实服权。

## 当前操作权 T185
root独占只读SQL配置元数据核对；账号/角色无游戏操作，HTTP要求自有26654已完整离线epoch4/retry0。限定gamedata.s_hero的TABLES/COUNT/COLUMNS三短SELECT，工具指纹dec6f2f7f96efdb91b620b242bb9f64be39f38a6a4e2148953f67e08007cdead；成功/失败均记录console退出状态，结束后释放。T186继续只写工具不得联网。

## T185结果与操作权释放
第二目标S_Data.s_hero实际schema_observed：BASE TABLE、总列数30、完整ordinal1..30全varchar；出生区/层birth_zone_idx/birth_zone_layernum，四base属性/点数和三make_bonus_item列与T184位置一致。docs/evidence/t185-creation-profile-schema-02.json；console正常退出、offline4/retry0前后不变、root复算源hash。gamedata not_found保留01。当前SQL权已释放；无角色/资产操作。
T187只准备固定S_Data.s_hero type0..3数值探针（不取name/账号行），root要求varchar原字符串数字有效标志后CAST、分组短SQL/四类型完整性/域检查；agent无实际SQL权。T186仍只准备单次创建工具。当前HEAD9fcd79a，其生产与cab14a3相同；运行网关仍f0c75fe。

## T187 历史操作权（已释放）
root独占只读SQL，固定S_Data.s_hero type0..3数字字段；无游戏操作，前后要求自有旧网关offline4/retry0/完整close。冻结5639e83，工具digest2f0c6b327ea4c20e5086c44ba5dc669108195dbc0a7e86dd0dca89287efc90a2。三次短查询，每次验证console退出，结束记录释放；T186/T188无联网权。

## T187 结果、T186 审查与下一实测
T187 当前只读配置已确认四类型出生地图130、层254、移动速度4、四base属性均4、分配点5、三个bonus item均0。报告 docs/evidence/t187-creation-profile-values-01.json；源码5639e83，console正常退出，前后offline4/retry0及完整关闭不变；SQL操作权释放。层254不是坐标，配置不证明运行Manager已加载或首入图奖励/金币/宠物。
T186 首次创建工具与T188独立审查已交付并停写，root重跑35项mock通过；没有发送05。目标固定slot1/name1707120701/type0/head8569/6,5,5,5，两轮Manager创建/只读重登，禁06/Zone；首次发送前须重新运行T167六表空槽。未知不重发，不删除journal。
T189仅独占docs/tasks/T189-map130-readiness.md，研究已有地图130构建/加载依赖，无网络/缓存写权。root接下来冻结工具、确认自有旧网关离线后重启新代码，再fresh T167和单次T186；当前未持有游戏操作权。
