# T762 · hero-revival-session

目标：将T761确认的普通角色死亡回城变成可操作流程，按CONTRACTS末尾T762/T763契约实施。基线为root冻结分派提交；必读README、CURRENT、CONTRACTS末节、T761研究及已有同类会话/UI。已确认C0单字节、own6E/status1、B0→完整新入图、重登自动复活不证明旧请求成功；30秒不是新增门禁。

独立worktree离线实施，仅允许gateway/hero_revival_session.py、gateway/standalone.py（仅本功能接线）、tests/unit/test_hero_revival_session.py和本任务记录；不得改其它公共文件/契约/index/world-player/配置/缓存，不得实服/SQL/Chrome/网关/原目录操作或递归分派。输入既有权威state/生命周期，输出契约规定的模块与必要生产接线/针对性离线测试。接口未知点立即向root反馈，不自行扩API。禁止假HP、假地图、自动重发和将重新登录归因为旧请求成功。

测试覆盖存活/不完整/旧epoch/旧revision拒绝、取消零发送、重复请求单发、真实发送锁guard、B0同图/跨服新entry、重连未确认、迟HTTP/事件隔离及超时；按负责层写有意义测试，非本层仅列root接线要求。完整产出提交、测试结果、未验证边界，本任务仅待验收，不能称实服通过。独有输出var/t762，交付列清单；完成后停止，root审查集成再有限里程碑清理。
