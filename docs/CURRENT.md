# 当前持续任务 · 2026-12-07
完整复现本项目1707原客户端在现有测试服上的功能，交付可长期使用的猎人MM网页新客户端。整体未完成，矩阵继续扩充，不报整体百分比。主agent统筹/集成/最终验收及唯一实服调度；短期agent独占文件有限交付。

## 仓库和最近代码
- 主仓库 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`，无remote/适用AGENTS.md。旧目录只读研究，不重新迁移；配置和资源缓存可用，不输出秘密。
- 本批之前提交0f9a1c6：T053/T054自疗原代码确认与纯codec、T056当前只读配置。此前ae229b9真实技能只读证据，67b4ae0技能快照/UI，a40d11c原核心实服显示，0aa3fa3原核心资源和被动装备。
- 已提交c100530保存T057–T062固定自疗整合；以git HEAD/status为准，不覆盖未提交改动。主已审client/状态机/会话/界面、测试和证据。
- 全默认334Python+全部JS通过，无地图跳过；15私有client、27集成会话、21纯意图、44前端组覆盖并通过。T062真实Chrome离线API网络0、JS错误0；主最后修正过时选择说明后重新跑44组/Chrome，源SHA稳定。证据t061/t062。

## 当前已验子范围与差异
- 核心T031：自然419→单81→新67+自己87；完整确认后恢复/重登，六旧serial保留+新slot1:3。
- 核心T036：首轮失败非partial通过，原证据保留；第二轮fe51664真实12杀自然419，单81后新67 storage1/slot4已应用、own87未应用处切自己连接，重连/旧epoch拒绝/重登不重发，八宠和30物品只读SQL一致。真实86/满20等仍未验。
- T039临时差异：75 tick为移动起始不是到达；角色攻击污染位置只由新66清除。核心/NPC战斗后首次点击仅同步、恢复后重选；不能当原版完整交互。NPC长段放行有原native整圈范围证明，核心不增加远段放行。
- T038/T040/T044：1545原monster引用，it00124帧、fi001567帧全覆盖，原尺寸/颜色/透明/锚点；原RGB565普通G5→2G5与tint分离。全部43资源测试通过。T047新网关真实Chrome口袋/肖像/实际角色造型通过；Windows同场景与随机色全局时序未验。
- T037/T043/T046：被动8A/B own/known remote与BC完整属性、时效删除不回袋、外观同epoch竞态修复，离线全链通过。没有真实穿脱8A/B新样本，现装备未操作。
- T048–T055：4A/46技能完整屏障、31项原文字目录、I只读窗口与MP权威投影；非online冻结缓冲技能输入至新66；47/49暂失效重同步。真实18技能/90SP/MP915、6治愈术lv5，SSE同epoch刷新与正常重登技能/资产一致。初次characters阶段LoginRejected一次自动恢复，具体原因未细分，证据保留。
- T057–T062自疗：固定6/lv5给自己，私有身份仅当前client/zone，HP+MP+99三证、终态锁存、256ID、共享操作锁、未知/超时/发送异常重同步不重发；2/4/6明确拒绝，其余结果不猜退款；BD03严格5B。选择/取消不发请求，满HP消费提示，HTTP/SSE及旧world保护。T063正常实服通过：HP39543同值、MP915→845、单98后HP/MP/99依次确认、同ID不重发/旧epoch拒绝/正常重登资产一致；T067 HP-only恢复已验，真实拒绝及其他切点待验。技能动画/声音、其他技能、学习升级、宠物页/快捷栏均未完成。

## 运行、角色资产与操作权
- 自有HTTP网关PID84068，cwd主仓库，scripts/start.sh，127.0.0.1:18800，加载c100530，最近确认epoch4/offline/connected=false，工具86764只作线索，操作前重新确认。不能把磁盘新代码视为运行版本。
- 所有实服/SQL租约已释放；无活跃游戏或独立Probe。T056两次只读控制台操作都已退出login提示。远端ZoneServer4894/4895未重启。
- arlen1707最后112/(78,89)，正常离线。8宠：原6+自然419 storage1/slot3、slot4；19背包+11装备，3704槽18×986、6162槽5×1、107槽6×3；原宠/装备未转移或消耗。
- 八宠serial基线`t036-core-partial-sql.json`，30物品基线`t036-core-partial-inventory-sql.json`；T047/T055实时登录均匹配其槽位/种类/数量。不得用旧七宠基线。
- T056固定SQL现表6/lv5=[70MP,距离8,范围0,requireSP70,持续0,冷却4000]；运行两ZoneServer与磁盘SHA都5746dc0f…cf58bb匹配研究。当前DB/EXE非进程内存采样，T063实际扣MP70与该数据一致。

## 当前批次、归属与下一步
- 最新HEAD715e079：T066普通商店源码研究与T071四个纯codec已主审并保存。默认/完整源研究复验、17codec测试通过；没有真实目录或购买、无生产发送入口。
- T068：自疗ef140原pack builder与源像素测试，独占tools/selfheal_effect.py、build_selfheal_assets.py、tests/assets/test_selfheal_assets.py及任务单，构建仅var/t068-selfheal-assets。
- T069：独立SelfHealPresentation与Node测试，独占web/selfheal-presentation.js、tests/js/test_selfheal_presentation.js及任务单。
- T070/root：公共world-player/avatar/index、构建入口、总文档、离线Chrome整合；成功SSE触发，快照不重播，旧context清理，实际装备动作3/dir0，原特效与一次音效。已完成离线整合，待保存提交和T074实服新视觉验证。
- T072：被动66/BE金币投影，基线715e079，独占gateway/entry.py、standalone.py、tests/unit/test_gold_state.py及任务单；无买卖发送入口。root稍后接浏览器。
- 子agent没有任何实服/SQL权限。所有租约已释放；主后续若需要视觉实服才重新登记和核对自有网关。
- 下一步顺序：审T068/T069，主构建web/selfheal并运行像素/Node/实际Chrome离线；整合/默认回归/证据提交；核对运行版本和资产后做唯一必要真实表现观察。T072独立推进，普通商店目录和购买继续按证据分批实施。

## 最近真实证据与边界
T063正常固定自疗已通过09e8d5a：唯一98、满HP同值→MP915至845→99成功、同ID不重发/旧epoch拒绝/重登资产一致。
T067真实HP-only切点已通过35cb170：独立Probe单98，epoch1只应用HP后中断自己的连接，恢复epoch2/正常重登4均保留旧unconfirmed，不倒填成功；最终offline5。HTTP84068/c100530全程offline4。最新HP39543/MP819，八宠30物品不变。867至819的快照差含自然恢复，不能解释成48MP费用。T064原动作/特效/声音源研究主审/full-source复验通过，Windows运行表现未测。
默认整合376Python+全部JS通过，无地图跳过；11自疗资产+5es017回归PASS；两套真实Chrome离线PASS，证据t070。T073两项发现及旧client闭包已修复。T074准备唯一主实服租约，其他agent全部无操作权。

## 仍保留范围
进展入口PROGRESS、矩阵FEATURES、公共接口CONTRACTS、独立任务tasks。核心t031/t036、原图t038/t040/t047、装备t043/t046、技能只读t050/t052/t055、自疗t061/t062/t063/t067各有独立证据，不能互相代替。
真实86/满容量、多自有账号多人玩法、经济/任务社交、全地图、外观组合、原Windows表现、长期与跨浏览器均未完成。无外部阻塞需用户介入，未推送/发布/暴露公网。
