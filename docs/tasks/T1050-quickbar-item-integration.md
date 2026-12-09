# T1050 · 原F键单成员用药集成

T1047建议，T1048来源66bdde2a/2c0dad1b、T1049适配2de6278c已主审顺序集成。root拥有GameplayUI/PetStatItemUI sender、world-player共享门与生命周期、正常页面验收。

原T708的F恰一对象直接用与鼠标预览区别，仅扩已有十项zero-delay普通HP/MP；skill/延迟物品仍选原入口。移动slot0→主人药品actor3，1..3→当前active0..2。当前成员snapshot与memberContext的epoch/entry/revision/slot/generation、完整源八字段/首堆对象、owner/world/stream/五属性/profile在选源/paint后及最终派发再次冻结核同。none/零/多选不默认为主人。原文与既有原表证据直接复用T708/T743，不借其它版本。

## 公共sender

useStat(beforeDispatch=null)和PetStatItemUI.confirm(beforeDispatch=null)新增可选同步严格true门；原普通入口无参数行为保持。回调后重核自身上下文/当前源/能力/未决门。宠路径将最终guard之后的paint移到live.post发起之后，flight仍在发送前同步保留；拒绝不创造pending。

仅新guarded主人用药保存statItemFlight（本地token，绝非服务器收据）。statItemBusy在当前epoch保持，HTTP200/pending、超时或transport未知不能释放；只有匹配request_id、owner、源八字段、profile/stat及当前confirmed/source+stat双证释放。新epoch不借旧锁阻塞，也不补旧成功。其他Gameplay.post路径拒绝绕过，正常库存按钮及allocationSharedGate纳入busy；旧不同ID confirmed不阻止本请求明确serverRejected释放。mayHaveSent只在原post最终live.post调用前设；本地前置门拒绝为已知零发送并释放。旧world/epoch/stream/generation错误不进入新提示。

QuickbarIntegration directFlight只承担同步重入，精确经济未决归属仍由sender维持；pagehide、非online、正常disconnect及有效新hydration清临时选择，不清服务器经济结果或持久偏好。配方与存储三字段不变。

## 有限检查与失败

T1048组件来源/焦点/两页/MIME与旧宠快捷检查通过；T1049 178项stub路由/ABA/并发等及旧入口通过。root真实生产sender专项、主人/宠延迟药与旧库存/快捷共8套JS通过。独立审查发现并修复：callback后遗漏未决再检查；原主人HTTP先SSE/未知空窗；旧generation错误提示；旧confirmed阻止新明确拒绝释放。首次探针/修后日志保留，不当真实实服失败。

T1051正常隔离Chrome15项、4.587秒通过，root目视主人结果与430宽快捷说明；正常digit→F主人、pointer预览取消、HTTP先SSE再F零重发、合成双证、none/多选零请求、宠路由/未知保锁、焦点/repeat均经过正式页面。原两页/拖放/刷新Chrome通过5.488秒。全部是合成权威与隔离静态HTTP，游戏API/外网被拒绝；**尚无新F键实服用药**。

默认JS/地图/画布原余段在旧宠合成检查发生Node段错误exit139；保留原日志，同源码从该项补跑所有余段exit0，可选资源跳过仍保留。相关检查、独立审查原失败/修后、正常页面与源码映射已归档`docs/evidence/t1050-root`。

首个真实样本仅自有主人，从fresh已有普通源中选择1件，满值也消耗；不为此重复学习、成长或宠物vital实验。slot2上一真实快照没有本批十项源，不能当当前可用条件；可fresh核自有slot0既有普通药。真实84/85/BD、保护资产及正常关闭/必要恢复另由root有限流程验收。宠实际目标、延迟药直用、Windows输入与完整快捷行为仍欠项，总目标不标完成。
