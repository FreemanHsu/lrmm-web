# T647：宠物合成真实只读查询后端

2026-12-08；基线 c727011；分支 codex/t647-pet-synthesis-query。仅实现已核 T646 协议与生产接线，未重新研究原版。无实服/API/SQL/Chrome/配置/凭据/共享缓存操作；下面所有包均为离线归档入图加合成测试包，不是新实服结果。

## 已实现范围

- 新 pet_synthesis.py 仅编码 9B mode1 与 C1 两口袋槽+固定无材料80/80；严格解析4B 9C mode1与6B C2。没有A0编码、发送或经济执行入口。
- 新 PetSynthesisService 保存独立service/pending/result/uncertain/revision及本entry最多256个请求回执。相同ID/相同完整意图回旧收据，不重发；不同意图拒绝。C2五u8字段完整保留，包括0、255和未知范围；不推断可执行、随机结果或服务器金币报价。
- 新 PetSynthesisSession 接 /api/pets/synthesis/open、query、close。open精确epoch/request_id/npc_key/expected_resource；query精确epoch/request_id/expected_service/main_slot/sub_slot/expected_main/expected_sub；close精确epoch/request_id。期望服务和两源均为当前公开完整对象，不能传子集。完成query后的close使用service的open request_id；pending query关闭使用query request_id。
- 顶层state.pet_synthesis_service及同名SSE的state为完整view。service含service:'pet_synthesis'/npc/resource/mode:1/tax_ratio_raw/request_id/revision；pending含kind/status/request_id/closed/npc/resource/mode及查询两槽/两代/service_revision；result仅C2真实接收后产生，含request_id/main_slot/sub_slot/main_generation/sub_generation/service_revision及effective_rate/skill_level/base_rate/min_loss/loss_span。HTTP回执有status/request_id，不能作资产结果。
- state.pet_synthesis_capabilities资源16/17/28，map057，open/query/read_only true。复用type4政策、完整ready/owner、活着角色、权威16格距离；不以NPC资源代替网络索引。两源不同口袋0..19、variant0、stats_current、原120B可核且projection完全等于原67重解；源generation/完整owner记录冻结。双方宠物equipment_slots/items/durations全0，角色equipment空。同性可查询，以真实C2为准；没有死亡宠物、材料或装备修饰扩展。

## 并发、失效与恢复

request_lock及共享gate双向互斥。除公共check_shop_idle外，在storage、pet summon/revive和绕过公共gate的新手奖励other-idle入口补合成检查，避免新功能只依赖前端禁用。查询不能越过既有技能/移动/战斗/背包/拾取/NPC/复活/商店/仓库未决。

9C共享分派计数包含新pending，只有唯一合成open接收mode1；不会被售卖mode1先抢。实际写guard冻结RX floor、绑定epoch/client/world/zone/entry/owner context、实体对象/格子、当前服务及完整两源；写前C2不能充结果。每包末核连续性，源变更清结果，pending源变更恢复；NPC移除/同key替换/52、非online及新66清旧上下文。关闭仅隐藏service/result、pending标closed仍持锁；迟回复只消化旧pending，不重开窗口。超时/发送不明/未知回复中断自有zone恢复，不重发、不补结果；旧client发送异常不能中断新连接。正常logout可关闭未决操作。

沿capture_packets既有非认证归档：合成9C仅唯一open pending接受后写一次transition-packets.ndjson；C2在现有非认证opcode列表归档，保留epoch/received_ms/data。无pending C2仅发pet_synthesis_ignored诊断，不归旧result。

协议本身C2没有请求ID/槽位/NPC；唯一pending和写屏障排除已知旧上下文及写前包，不能从字节本身识别一份在后续新write后才到达的旧重复C2。关闭不释放未决窗口、异常强制新连接、防止自动重查是本实现采用的边界，不宣称存在服务器事务ID。

## 验证

最终执行：

`PYTHONPATH=tests/unit python3 -B -m unittest test_pet_synthesis test_pet_synthesis_dispatch test_pet_revive_dispatch test_pet_revive_session test_storage_pet_integration test_shop_sale_session test_shop_purchase_session test_standalone -q`

98项通过，1.400s；git diff --check通过。其中24项新专项覆盖codec边界/五字节0与255保留、生产Standalone API+owner归约open/query/close、原始只读payload、无A0/无资产变化、重复ID不重发、错误mode/NPC/畸形C2、写前包、两源变化、旧epoch/旧client、新66、共享锁、新手奖励旁路锁、未决关窗迟包、timeout/drain异常与正常logout。其余74项为被接线影响的复活/售卖/购买/仓库宠物/Standalone回归。首轮16项有1项测试错误引用sale view不存在的service键，改用真实offer键后通过，未改生产行为来迁就该断言。

未运行整个默认回归、真实查询、浏览器操作、恢复实服或SQL；root计划集成后统一完整离线回归和实际验收。未实现真实合成、随机成功/失败、经济恢复、保存或有效异性组合；本任务不是完整合成功能完成。

仅修改授权的三个新gateway模块、standalone接线、两个test_pet_synthesis文件与本任务单。无必要独有var产物，交付停工后可由root按每里程碑规则核集成、归档与清理工作树/临时分支。

## root集成验收
本任务已停止并顺序集成。T649冻结aee2f58真实正常UI查询/取消/刷新/显式恢复/退出通过，44非认证原包、全资产与截图根审见evidence/t649-root-verification-01.json。实际C2=0000000304五字段，GP1717867及六宠/背包/成长/任务保持，offline270/retry1/close269。仅查询子范围，无A0/随机成功失败/本次SQL/原始出站C1声明。公共默认回归失败与修复边界见evidence/t647-t648-regression-01.json，不改原failed日志。
