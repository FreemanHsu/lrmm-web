# T1144 · 同owner口袋宠物脱下会话

基线e48a3276，独占codex/t1144-pet-unequip-session。按[T1142合同](T1142-pet-unequip-shared-contract.md)仅修改pet_equipment_session.py、新增test_pet_unequip_session.py及本交付；日志和只读依赖加载脚本保留var/t1144。未改公共Standalone/Growth、旧穿装测试或其它树。

## 行为与复用

新增unequip_pocket_pet及三个pet_unequip视图，共用原pending、requests、256ID空间、uncertain、request_lock、同步reservation、实际Connection.send_guarded与observe/continuity/archive/recovery。两个入口只选择各自字段、准入与真实pure模型，发送/3秒超时/封存路径一份。原SSE名不变；旧/新getter分别按pet_equipment/pet_equipment_unequip过滤，内部只保留同owner最后历史，跨方向同ID拒绝。

脱下七字段严格核验；expected_bag_slot仅当前0..79首空竞争guard，不编码到4D。当前完整口袋公开行、49字段可信profile、开放占用3709槽、正actual duration、空槽双零/闭槽零、其它槽未知依赖、完整库存/角色/世界/代次在初始及最终guard重核。不加历史穿装收据要求，不继承穿装require_level门，不预测67未公开aux。85完整实际返还由T1143记录，原样通过共同SSE/HTTP结果返回，hidden_source_fields_verified保持false。

## 有限验证

var/t1144/run_checks.py只读预载T1143真实pet_equipment codec与pet_unequip_intent，其余模块均本树；未复制或提交stub。使用真实Standalone.on_packet、PetLifecycle和Connection锁，writer仅内存fixture，无端口或网络。新11项+原15项，共26项session02通过，依赖源码前后SHA一致。

新测试覆盖fresh已装67且无网页历史、唯一3B4D、真实85→BC→4C→BC两次同值统计分别记序号、非零aux权威返回/输入与输出副本、七字段/首空/能力/未知依赖/闭槽/满包拒绝、两方向共享owner互斥、旧主人装备反向门、同ID异kind/混合数组/最后历史过滤、真实write guard排队后首空/时长/身份/profile/其它owner变化零发送、code2拒绝/code1未知、部分后4B与缺85冲突、超时恢复与迟到旧context隔离、当前RX floor、完整结果先于drain异常仍保留confirmed。旧15项均保持，不修改旧测试。

session01首次40项全通过，但测试文件直接导入旧TestCase使原15被重复发现；已改为模块引用，session02只有唯一26项。两份原日志均保留，不将重复计数当额外覆盖。只读检查T1137原包时一次将hex data误按base64读取，工具抛Incorrect padding；该读取错误记入reading-note.json，随后按原hex确认788的851700/4e05007d0ea08c0000/完整bc0f原文，无原件改动，不是产品失败。

执行示例：`PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python var/t1144/run_checks.py`。集成T1143后可直接运行本树test_pet_unequip_session与test_pet_equipment_session，无临时依赖加载需求。完整源码/依赖/日志指纹见var/t1144/sha256.json。

本交付无实服、HTTP、浏览器、SQL、服务、共享缓存或资产操作。公共API路由/state/UI、正常页面与实际4D由root后续集成验收；本地合成结果不声称真实脱下、保存或Windows一致。

根初审后仅调整共同错误文字：两个共享门为“宠物穿装或脱下”，其它共同提示为“宠物装备操作”，错误语义及旧测试断言不变。session03再次26/26通过。T1143作者随后确认模型/codec已冻结且自本次测试前后未改：model `ca0cf6cd5e8acf06fe6cb1ae7d53e2cdd6a1bac10b7376a95dc3e945735bb7be`，codec `8032f0a17a5da90ac05368a19cc21603abbd7e37a1ae66a8039248a047e7add0`，与session03逐SHA一致，无需重复相同测试。
