# T014 通用NPC对话协议与安全入口调查
基线790c3f9；主agent当前集成染色、特效和普通HP药水。本任务仅静态研究，无实服操作权。
目标：针对通用A6→A7对话，确认初次联系choice、继续/选项/关闭、距离/可见/状态条件、无响应及F3拒绝；区分9B特殊服务入口。形成可直接实现的请求/解析/会话约束及无经济副作用的安全NPC样本候选。
必读 docs/CURRENT.md、CONTRACTS.md、research/feature-audit.md、inventory-operations.md、npc-dispatch-evidence.txt、gateway/entry.py、standalone.py。按需读原目录二进制及服务脚本；不要全量转储。
已确认：当前服ZoneServer SHA与研究副本一致5746dc0f...；A6→HZC_Request_NPC_Quest@080dcc70，两u16；9B→HZC_Request_Npc_Contact，两u8。先前错关联结论已在报告纠正。现有057teleporter专用入口不能冒充通用NPC。
修改范围仅 docs/research/npc-dialog.md、docs/tasks/T014-npc-delivery.md、tools/research_npc_dialog.py。共享目录文件独占，不改公共代码/缓存/总状态。所有新证据标静态，记录文件SHA、地址和可复现命令；不要臆测取消包或未确认业务名。
交付：精确协议、服务器启用脚本分类与范围、解析边界、拒绝/取消/断线约束、可安全读对话候选、已知未知。有限目标完成即交付，不长期负责NPC系统。不登录、操作角色、重启、SSH控制台、写DB或输出秘密。不需提交；主agent顺序审查收录。
