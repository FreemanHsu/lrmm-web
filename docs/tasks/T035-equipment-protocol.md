# T035 基础角色装备穿脱协议（只读有限调查）
基线27a79ff。必读docs/CONTRACTS.md、docs/research/inventory-operations.md、appearance-mapping.md、gateway/gameplay.py/entry.py/standalone.py及既有非认证fixture。原客户端EXE666c.../ZoneServer5746...、本地资源和服务端配置为基准。
目标：只调查角色基础装备穿上/脱下到空背包槽，不含强化/制造/宠物装备/时效购买。确认原入口、操作布局、限制与拒绝、装备和背包同步/属性/外观更新、现有装备记录15槽语义、未知结果恢复契约。不能凭item-use84猜全部equipping，也不能只读一个服务端同名函数。
只新增docs/research/equipment-basic.md、tools/research_equipment_basic.py、docs/tasks/T035-equipment-delivery.md。禁止公共修改/缓存/提交/实服/控制台/SSH/游戏/进程操作；主agent独占实服。机器锚点+有限原包归档可复验，默认archive-only与full-source区分。既有重要装备不做任何操作；给后续无资产破坏的实现/测试输入建议。
静态结论足够即可交付，不做完整经济系统审计；未知前提明确保留，不能把离线PASS当实服。
