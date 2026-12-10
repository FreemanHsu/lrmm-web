# T1427 · 实际单7独立离线审计

结论：`independent_single7_actual_verified`。原actual报告passed未改，返城前件已绑定；这是学习与完成态恢复的有限验收，**本审计没有所选SQL保存、技能施放或活动宠生命修复结论**。

## 独立证据与实际结果

- 原report SHA `0cfc4546f1f465da8fc4b58a3cb6eb2c6d854770c744d05ecdf691bfa2253204`，raw SHA `9c4175b83c8ba0f51da1886b9cd1cdf1f30dc0fb3a7571c91ef66427e6fccc6b`，源码tar SHA `1ea35a87179b44c4fffe9cd4ecdc4fbbc63196c972201e100c36dac9e74b6641`。
- 60原捕获行，46的规定双捕获严格核对后才作为逻辑单事件；5个菜单A7逐项解码并与对应完整dialog/options/revision匹配。当前NPC实例30/resource267，路径1(open)→53→72→88→121，唯一201学习意图，未以资源号代替实例号。
- 唯一学习四证按原时间为46 `460800`、BE `be80be7900`、49 `490700000000000000`、A7当前NPC30。49尾部为既有脱敏捕获，不推断其未定义内容。真实SkillLearningIntent重放得到7/level0/allocated_sp0；root写前快照和flow写前快照分别重建完整proof，均与各自原保存对象一致。
- GP7982624→7978624，SP8→8；原3/4/8等技能保持。11份完整在线快照按原序重放CounterLearningAssets，包括所有菜单、学习前后、硬刷新、恢复前和872恢复；完整owner66/BD/75、68库存、六原67及装备、44、技能/任务/金币等通过。此流程零move，请求列表无返城/购买/分配/施放。
- 11POST全部200，独立精确zone发送计数为fresh64+69、学习前5次A6、学习后6次A6、硬刷新同计数，872仅64+69；原raw全程只有一个49，恢复没有补旧学习ACK。取消与硬刷新动作存在性依原执行报告，但其零额外POST/发送结果由完整请求表/快照计数交叉验证，没有借截图或状态字符串替代。
- 871初始认证metadata与selection绑定；872恢复proof的完整close871、manager1/current transport和latest观察核同，原终态873完整offline/lastclose872/空world/latest/pending/transport一致。认证秘密原字节刻意未采集；本审计检查保留metadata与transport边界，不虚称独立重放凭据握手。872最后完整在线后原raw尾包0。
- 原active lease、runtime、wrapper源SHA、released lease的report/raw/rootaudit引用和offline873核同。先前返城报告/raw/rootaudit/released四SHA及最终869完整前像，通过归档wrapper中仅纯prior_reference/prior_fresh/predecessor_offline函数重核；未导入或执行wrapper顶层/main。

## 来源和可复现边界

源码tar全部583个成员逐项检查唯一/regular/路径范围/大小/SHA，与原report/runtime源map及members清单相等；其中564个tracked文件逐Git blob与执行commit `5837d730a4ef11da2632ed02d9d2cc8f0e4681a3`对应，19个归档专有源由原SHA闭包证明，不冒称Git tracked。用于纯重放的当前模块与归档指纹核同，没有要求未来主盘开发永远不变。

`audit.py` 不调用root审计脚本，独立校验原包、生产模型、全资产、源码归档和闭环绑定。root-audit仅作为末尾交叉引用及lease绑定检查，非独立结论来源。`audit01.log`首轮通过，无原失败可造；`check_send_counts.py`/send-counts01为额外精确计数核验。replayed-proofs保留11份独立完整证明与解码菜单，audit.json提供所选保存所需固定字段。

未查看或改变浏览器、未运行网络/SQL/游戏/服务；原报告、源码、归档和租约均只读。当前结果不证明学习7可施放/收益/Windows，也不关闭全局活动宠HPMP保存欠项。完成停止。
