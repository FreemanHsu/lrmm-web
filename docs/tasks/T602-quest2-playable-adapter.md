# T602：任务2正常入口、会话与017公共接线（root）
实现中，当前尚未实服验收。基线7de9b7d加root工作树；T599地图与T600纯模型分别集成9b7eee4/7de9b7d。

root以NPC profile复用任务1原adapter：resource210/057/quest1及251/017/quest2，不增加可伪造任务ID参数。真实菜单revision/当前entity、连接/entry/owner、共享锁/写前guard、UUID缓存/旧历史保持；42只允许当前profile目标变化；除任务/库存外完整资产在确认前先核。251由ConsumptionQuestIntent针对每个已投影真实85验证完整库存及精确首堆-1，只有42+A7+全部85才确认；快照只恢复状态，不补ACK。缺357真实原文可拒绝。异步发送前重核实际完整前像。

NPC251完成后open会写隐藏switch10，所以普通open当前仅完整task1=2及task2未领/进行中可操作；完成后的继续进度另留待实现，不宣称任务链全完成。每次仍需玩家明确打开，刷新只GET/SSE。普通选择101/32禁用旧select，转入任务预览与单次经济API；2/33只限真实当前菜单，不虚构33存在。UI显示任务2状态、原米格瑞塔南部草原寻找恢复之叶提示及明确消耗预览/本地取消/旧会话历史。T603独审指出装饰珠数量文案错配，已改任务2包含所有匹配物品并说明首槽消费；任务1原普通珠显示不变，新增非零option/synergy实例回归。

017公共collision manifestSHA/前端白名单与index资源接入，root重建六图与九NPC缓存，24条manifest缓存项更新；原产物名objects-atlas.png，首次维护命令误写单数object-atlas.png在写清单前断言停止，已按实际文件修正，没有修改不存在缓存或弱化检验。T599子树专属产物还需在里程碑归档。

已有root专项：旧quest_action59/0.672s、T600纯22/0.066s、新consumption session8/0.055s、扩展JS19组完整最终输出。session涵盖双动作/消息顺序、逐证删失超时、旧收据恢复不补、非目标金币/宠物/库存冲突、真实A7归属/85投影、阶段限制、写前漂移、迟到矛盾42。Node测试补逐组5s未完成失败门禁；先前仅部分输出没有算全通过，最终19组完整通过。全默认与真实Chrome/游戏仍待。

完整默认在冻结732e685通过：4908 Python/160.508s、全部默认Node（任务UI19组完整输出）、核心图标源像素/已有五图轨迹均通过，零阶段skip。独立017/NPC251源像素/全引用/网格10项1.045s通过。evidence/t602-default-regression.json保日志SHA；不是实服/Chrome验收。T599独有31文件已按archive-manifest逐哈希复制到var/milestone-archives/t599/delivery，两树仍保至实服里程碑。
