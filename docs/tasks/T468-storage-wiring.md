# T468 原地图仓库正常入口与集成（实施中）

root负责公共生产接线，基于T461/T462/T463/T464/T465/T466/T467，子任务只维护独立模块。当前未发送任何真实F7仓库请求，游戏仍offline100；不把离线模型和页面当作功能验收。

只读API open/quote/detail/close接独立StorageSession，F8由当前连接真实RX序号分发，新66换代、NPC移除及phase失效；storage_capabilities仅T461配置057/resource84、111/resource89，实际kind5 index仍从当前实体取。普通地图点选/面板入口可打开目录、查看完整详情、查询费用和本地关闭。目录摘要不补零，close不发游戏取消。

物品API /api/storage/item接T467，root首资格按T469只5904普通一件；真实85应用背包后观察，F8独立库归约后观察，跨域双证确认。新68不是ACK，未决即恢复；每包末核GP/装备，并额外冻结宠物代次/origin/归属/variant/装备稳定字段，HP/MP自然增长不误判。共享动作门禁含仓库，预览取消零POST，确认唯一意图，HTTP不当经济ACK。

T466纯开通模型已集成1f782b6，T470经济会话隔离实施；正常UI预览/确认已编写，API未接前不得宣称可购买。成功回包容量为旧值；必须重新08读取新容量。

验证：首批72storage离线通过；加入生产dispatch后6项通过，经济接线后10项生产集成通过（包括真实codec F8/85双证、关闭迟回、新68未知、GP变化冲突）。T468实际Chrome159离线四组通过（合成authority、无游戏连接），报告/图已归档evidence/t468-storage-offline-01，按当时工作树源SHA识别，后续增加经济UI尚需新版浏览器验证。

首次默认检查3804Python中1失败：新storage_session失效事件提前于旧pet_operation终结，root调整顺序，使旧宠物操作先封存再清上下文，未修改测试期望；相关10项通过。其余3803通过。随后Node首次发现两处isolated paint fixture缺storageUI桩，补无行为paint桩；第二次发现play-shell固定面板集合未含新增storage-panel，补实际新面板并保留全部原检查。第三次Node/资源/地图/轨迹完整通过；首两次失败日志保留var/t468-storage-wiring-js*.log。最终经济接线完成后仍须回归，不称首次默认整体通过。

保留T461/462/464/465/466/467/470任务树待完整仓库里程碑验收与归档后清理，无推送或main变更。


T470开通会话8417e2f→d2685be已主审集成，正常API、BE observer及每包连续性已接；生产组合验证11项通过，仓库总130项（随后加1项生产购买路径）。原容量0的F803成功后+BE9000→8000才confirmed，旧目录仍容量0且complete=false，显式open后新F8目录才容量20，没有自动购买/刷新。

T470审阅指出T467旧read timer可能先终结较新的item操作再被基类拒绝，root在_recover_storage入口先核pending对象，新增针对性回归通过；不改变协议/重试策略。

浏览器02在goto等待load超时，03在等待页面初始化超时，均零API操作；失败原报告保留，不据此断言游戏代码缺陷或确切根因。验证器改为静态服务记录实际传输SHA并直接继续GET，增加页面捕获错误诊断；04实际Chrome通过5组，包含正常取回预览取消零POST/唯一确认/合成权威收据；仍是离线合成，不是实服。当前没有实际仓库交易。


最终集成默认3857Python中1项失败：没有仓库操作的新entry发送了storage_purchase_operation:null，使普通余额测试观察到不应出现的操作事件。root改为只发布真实非空收据；新entry空值通过snapshot同步，未修改原测试期望。其余3856通过，定向及后续默认结果另记。有效非认证F8加入既有capture_packets可选采集，仍不含认证包。

最终默认检查sh scripts/test.sh已完整退出0：3857 Python/112.606秒及全部默认Node、资源、地图、轨迹通过，无资源跳过；见evidence/t468-regression.json。实际Chrome04的5源与75实际静态响应逐字核到728016e，截图已主审，见evidence/t468-root-browser-verification.json。只证明离线实现及回归，实服仓库尚待T471。
