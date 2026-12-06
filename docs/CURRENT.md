# 当前持续任务
完整复现项目1707原客户端在现有测试服的功能，交付可长期使用的猎人MM网页新客户端。整体未完成，不报百分比；范围/历史入口PROGRESS、FEATURES、CONTRACTS。

## 代码与运行事实
- 仓库/分支：/Users/jun/Repos/lrmm-web，codex/1707-complete-client，无remote/适用AGENTS；不回退/覆盖用户改动。旧Documents仅研究。
- 最新冻结提交5266a31（完整SHA以git为准）：T167–174名称/预览/创建准备UI/纯27B意图与证据；此前6ba1487同Manager03/draft、49792d8归档T158、6bfbd65选角实现。实际未提交状态以git为准。
- 本批默认1068 Python+全部配置JS通过，无地图/资源跳过；6名称+4人物+2真实policy到意图资源测试通过；docs/evidence/t171-creation-preparation-offline.json。T174 Chrome159离线12预览/16合成截图通过，零真实API/WS/remote，源稳定并已清理自有browser/server。
- 自有HTTP PID20959、父20953 scripts/start.sh、工具session38865（仅线索），cwd本仓库、127.0.0.1:18800，仍加载6bfbd65；未加载同Manager03/新创建UI。最新实际GET为T167第四轮offline epoch4、readyfalse/connectedfalse，T158累计retry0。操作前重新核实。
- 当前游戏操作权：root，T175创建准备验收，账号原配置/arlen1707；操作前offline4、retry0，保护资产沿用T158摘要，禁止04/05及资产操作。SQL权空闲。T167第四轮全部console正常退出并释放；T175只准备未来真实验收工具、T176只实现纯命令协调器，均无实服授权。
- 可玩入口http://127.0.0.1:18800，sh scripts/start.sh。配置/生成缓存已可用且忽略，未公开服务；日常无需原Windows客户端。

## 最新真实证据与资产
- T158（6bfbd65）真实Chrome选角：offline0→selecting1→刷新同身份→cancel/offline2→selecting3→旧select/旧cancel409→online3→logout/offline4，retry0。等待/取消零06/Zone；选择仅一次06，Zone仅64/69；两轮last_close complete真。docs/evidence/t158-character-selection-live-01。
- 最近真实角色arlen1707，地图111/(176,116)，gold4172224835；8宠active0/1/2=1318/2035/2034，pocket0/1/2=543、3/4=419。31item=20袋+11装备，3704槽18×986、79空；806槽17×1未用/未卖、6162槽5×1、107槽6×3、170槽10×1。稳定摘要58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4。
- 原角色最新SQL仍历史T128 merged，不把新空槽计数当原角色重新存档核对。806旧serial7716259040861298689。T158未SQL/无资产动作。
- T167第四轮真实只读SQL：uid1/候选slot1六精确BASE TABLE、12owner整数列核实；u_hero/u_guildmember/u_item/u_hench_1/u_hero_quest/u_HeroSkill计数全0；四次HTTP同offline4、console正常退出、源SHA一致。docs/evidence/t167-creation-slot-readonly-04.json。只证明该次有限取样，不是创建或永久空槽；尚未创建任何新角色。
- T167前三schema只读失败，最后已定位query等待超时，未取得COUNT；root只取消自有前台query/line，recovery02确认login。T173无JOIN两短SELECT方案成功，不证明旧JOIN成本/输入传输哪个导致超时；失败及恢复报告保留t167-creation-slot-readonly-failures。
- T154早先Manager0→既有自动恢复1仍根因未证，T155静态未发现认证字段/顺序回归。后续零retry不消除该问题；不得接受0/固定sleep/放宽验收掩盖。

## 本批集成与未验证边界
- T162纯属性draft；T165同Manager03唯一reader/有限发送响应/取消，T166独审修复HTTP取消毒化状态、阻塞drain关闭、旧完成结果；6ba1487已提交但未加载实服。
- T164固定38源窗支持原27B正文：服务端多读1B来自对象内残留，不吞下一TCP帧；DB只用前12B名字。静态证据不等于真实05兼容/保存。
- T168固定原词表ASCII字母数字2–12B策略，原三源/canonical校验；中文/标点/WindowsACP仍完整范围待补。生成web/character-name-policy，build_preview整合。
- T169四类×三原完整静态人物，hb/he/hh层、555/565与原锚点验证；不是头像图号。生成web/character-creation，日常用缓存；Windows屏幕/显示模式/动画尚未对照。
- T170正常创建准备UI接同会话03，可选空槽/类型/外观/属性/名称；onCreate仍未提供，明确禁提交。T174离线第三轮发现loading仍可点选角，root修复，第四轮禁确认且取消可用/零synthetic select；原环境/测试时序/缺口报告分开保留。
- T171纯创建意图27B、05结果锁存、02仅内存旁证；T172独审14与相关71测试通过，root另补真实policy到意图2项assets。尚未接实际05/API、恢复账本或真实拒绝/成功/保存。
- T145纯PetSummon仍未接API/UI；旧重要active三宠不得召回腾位，自然419未管理/消费。

## 授权与研究约束
- 唯一806×1/100游戏GP许可已在T099执行并保存，T115独审；不得再次购买。无现实支付。
- 不能删除/重置已有角色或存档、消费/转移重要/未知资产、DB写入改概率、停共享服务或公开服务。当前slot1预检不代替临05前同账号/02空槽/单意图核验。未知结果不得重发或删除补偿。
- T102旧system.dat曾误读泄露凭据，已披露；严禁重读/复述。原资料只精准白名单EXE/既知ASM/SCT/过滤文件，镜像仅固定可执行成员；秘密不进提交/报告/截图。
- 主agent维护共享接口/集成/真实操作；短期agent限定独占文件。提交前按实际git status检查，无强制reset/覆盖/推送。

## 接下来直接执行
1. 审查归档T174并冻结本批；新独占离线网关加载后验证正常玩家创建准备（同Manager03/原预览/属性UI/取消或现有角色06/完整关闭），严格不发05；保留新源码指纹，不复用T150旧独立模板证据冒充。
2. 把T171接同Manager05→02、唯一创建意图/共享请求锁/写前与await后守卫/异常锁存与恢复核对，开启正常提交UI；用已核空slot1准备明确专用测试角色。临发送再核前置，原27B/成功拒绝/不明不重发/重登与只读新存档分别验收。
3. 接T145召唤/收回等管理，保护旧三重要宠物；继续全矩阵成长技能/装备经济/NPC任务/多自有账号/完整资源与原Windows对照/长时多浏览器，不将准备功能或单里程碑当整体完成。

## 当前短任务归属
- 共同基线5266a31。T175独占tests/browser/test_character_creation_prepare_live.py、tests/unit/test_creation_prepare_live_harness.py、任务单，准备真实03→准备UI→返回→原slot0选角06/完整资产/正常退出的受审工具；禁止05/04，agent不得运行live。
- T176独占gateway/manager_creation_command.py、tests/unit/test_manager_creation_command.py、任务单，纯async单次05→02协调器；无socket/网络。root已要求旧context/错误intent仅拒绝旧调用不毒化当前命令，当前协议错序/未知才fail closed；同Manager仅一个意图，不擅自retry。
- root保留client/selection_session/standalone/所有公共接线及真实测试调度；暂未将05命令接入。下一实际操作仍先验收5266a31同Manager03玩家准备，不抢先创建。

## T175冻结前复核
root独立读取工具与依赖白名单、校验请求/源摘要/资产/清理边界；41新增离线检查及默认检查通过（var/t175-prelive-default.log）。下一步只重启已核实的自有离线20959，不动共享服务。T177独占协调器独立review测试/task；T178纯请求校验先patch，不改冻结生产源。
