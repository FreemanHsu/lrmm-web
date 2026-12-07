# T525 root 宠物仓库公共接线

基线T522原6b1ebb8→d996ad7；root逐段审查纯解码/双证模型，后续接线遵循CONTRACTS T523/T524。root唯一拥有storage_state.py/storage_session.py/standalone.py/live-connection.js/共享busy以及相关新集成测试。

已实现独立pet_details与pet_detail F70603读入口，完整摘要类型/版本冻结、F80708 storage2/内外槽核验、目录重读/失效清缓存；owner entry解析不放宽。86相关Python通过，涵盖16模型、6新详情及既有状态/会话/金币/物品。首轮旧test_storage_state把pet_detail列为永远忽略，现因真实新详情缓存设计改为新6用例验证，其余quote/refusal不作ACK保持；不是修改业务期望掩盖错误。无新实服。

当前仅详情接通不代表可操作宠物存取；T523会话/T524正常界面交付后root顺序集成公共派发、共享互斥、capabilities、SSE/快照/HTTP，再相关回归与真实Chrome/实服。既有真实地图移动和金币证据复用。测试服slot2现offline134，P9100/S4199999900/六口袋宠，原pet raw与T514/T517一致；下一游戏操作前仍须当前入图核对。

root追加：独立详情公共状态变更后完整test_storage*.py 643项/11.417s通过（含新增6详情），web live-connection新增storage_pet_operation旧epoch丢弃和当前转发检查通过。root正在准备5项HTTP/真实owner归约/F8双域集成专项，尚未运行，等待T523生产mixin接线；不得把待执行测试写成通过。
