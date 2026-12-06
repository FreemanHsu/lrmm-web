# T020 宠物核心掉落/拾取协议的有限调查
主仓库基线081fe82；纯静态研究，独占 docs/research/core-pickup.md、tools/research_core_pickup.py、docs/tasks/T020-core-delivery.md，共享目录其余禁止修改，不需提交。必读CURRENT/CONTRACTS/FEATURES D01-D03、gateway/gameplay.py/entry.py/standalone.py及相关旧报告。二进制/反汇编入口参考tools/research_inventory.py，服务端SHA已现服核验5746dc0f...。
目标仅确认地面kind1核心的拾取请求、成功/失败消息及宠物记录容器更新、容量/归属/距离/死亡条件、与普通物品拾取差别、随机掉落路径；给出可实施的有限契约和真实验收所需样本，不能把核心误当普通背包item。不要顺带承担整个宠物系统/合成。
现有ordinary pickup81 id16→87/85；kind1当前UI明确禁用；原始pet_entry67含storage/slot/resource，初始6只重要宠物禁止消耗/转移/召回/更改。没有新核心随机样本，不得宣称验证。当前药水986、角色offline但后续主agent将做NPC实服；你无任何实服/控制台/登录/攻击/拾取/缓存/DB写操作权。
调查原EXE调用、ZoneServer带符号处理与可用非认证样本；范围清晰记录地址/SHA/字段和未知，不输出凭据。需要只读现服配置由主agent后续安排。复验工具可接受显式路径且静态，不依赖/tmp唯一证据；关键摘录归档报告。有限完成即交付待审查。
