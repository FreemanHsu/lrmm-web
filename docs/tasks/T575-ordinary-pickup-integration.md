# T575 root：普通拾取完整玩家闭环集成

基线a5e6602。root拥有gateway/standalone.py、inventory_history.py、默认测试入口及实际Standalone集成测试；T573仅新模型/mixin，T574仅gameplay-ui.js及专用测试；T572仅只读SQL工具，无文件冲突。三agent均无实服权。当前实际offline168/057[169,89]/任务1进行中，见CURRENT；未开始采集。

待root接线点：Standalone MRO添加OrdinaryPickupSession；init及入图/断线/close/invalidate生命周期清旧watch；当前on_packet归约后observe_ordinary_pickup(body)+continuity，保持85/87等世界权威不被receipt阻断。observe_inventory跳过OrdinaryPickup以避免普通转移模型错误调用；finish_inventory调用OrdinaryPickup.finish并清pending；movement/attack/stop锁加入当前ordinary意图；/api/pickup改走exact请求方法并移除旧drop_id-only路径。history扩展已确定的owner/epoch普通旧收据，重连新68不补ACK。

复核77/71提前移除pickup_pending的旧恢复分支应交新模型而非提前恢复；86已有else不要同时发旧错误事件。70同槽复用需冲突；终态迟到矛盾仍权威应用并只恢复当前自有zone。初始68不能被当旧85确认。发送写锁guard期间无await前像/代次复核，未知发送不重发；guard拒绝未发与发送不明区分。

先真实Standalone/Connection合成包/共锁集成测试及现有核心/拆合/背包回归，再正常离线Chrome校验；这些不是实服样本。完整默认只在生产变更集成后一次。真实采集另建有限driver，复用T560导航/新66/75与T415正常战斗，角色能力未知先有界实测；随机三珠不保证产生，若没出不能冒充完成。需包含实际目标代次、单次81、85+本人87和资产保存恢复。

root下一采集路线离线试算：只复用T560实际003 active collision，Navigation.find禁止metadata>=100，旧入口附近26,183到layer2候选143,154路径140格，到157,105为153格；到layer5的165,39/183,38为205/206格。仅旧静态图可达性，不含当前动态实体/新位置/安全战力或新实服移动证明。优先layer2近区寻找当前resource252，driver须实时重算双native及实体范围，不能把这些规划坐标写成当前事实。

root已完成生产接线：T573b84a371/626ccc8→6a4bfce/72582d9，T574cc0d651/285cbc6→552899a/7a3b867；新的/api/pickup与真实Standalone packet-tail、single inventory lock/history、生命周期、目标复用/86/71/77/87、movement/combat共锁已接。history保持原envelope并保留已确认后矛盾的recovery_required。readiness五坐标与写guard由新mixin处理；通用submit_economic退役旧watch，独立经济域由持久request ID集合识别。

root45 ordinary专项（39子任务+6真实Standalone合成分发）0.086s、16core session、5历史gameplay、5真实Connection写锁取消/迟到通过。旧弱pickup fixture已升级明确完整合成前态和expected；广播单证不再作terminal，取消测试先历史85再本人87。原他人拾取测试旧assert intent=None不适用新不明锁，现断言原conflict intent/receipt保持且迟到86不改变，不仅删除断言。首次文本编辑在写文件前因精确替换计数触发停止，无部分生产修改；后续接线完成。完整默认/Chrome/实服仍待，当前无gateway/SQL，offline168保持。

完整默认01（1a79f4f）失败：4795 Python/158.189s，10 failures，未进入后续Node/资源阶段。9项暴露fresh拾取入口先校验shape而未先走共享锁；现恢复fresh check_skill_idle/check_shop_idle优先，旧typed收据仍只读幂等。1项T572 import closure用全进程sys.modules导致discovery污染；改独立子进程禁connect测工具实际闭包，先替换socket类导致ssl继承异常，已改拦截connect/connect_ex，8专项通过。SQL工具本身未变，不重跑SQL。失败日志var/t575-default-regression-01.log保留。

T577独立复核发现confirmed后矛盾标记在正常/历史UI被忽略；root已两处显示recovery_required且保留原status，Node两分支通过。T576实际离线Chrome01已验8组/11图，证据evidence/t576-root-verification-01.json，明确不含本次矛盾提示；driver追加当前/历史两场景，下一次单独02验收。

T578有限采集准备发现公开entity无法区分新entry与78/6E更新。root为每个world的6A/6B/6C递增entity_generation并发布entity.entry_generation，移动/状态保留。仅客户端入场观察代次，非服务端永久身份。真实Standalone专项覆盖三entry opcode、移动/状态保持、删除重入、畸形不改代次；1项通过。所有真实测试仍由root独占。

最终离线集成验收：a02c5ee完整默认02 exit0，4796 Python/152.973s、全部Node/资源/五图轨迹无skip；T576 Chrome03十组合成/13图/7API通过，root核88源/36Git网页/84静态响应及所有图hash，目视新增两处矛盾提示。02十组断言通过但console一次ERR_CONNECTION_RESET，失败报告保留，未追溯到URL，不猜根因；03只补失败资源诊断，无削弱断言且零错误通过。真实新版本普通拾取仍待T578。

T572/573/574/576四停止树已清：六独有提交逐一完整binary diff等价，无独有var/未提交，完整bundle verified于var/milestone-archives/t572-576；四附件移除。保留活跃T578/main/root。当前实际offline168未变，无游戏资产操作。
