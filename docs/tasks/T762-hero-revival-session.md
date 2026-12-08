# T762 · hero-revival-session

目标：将T761确认的普通角色死亡回城变成可操作流程，按CONTRACTS末尾T762/T763契约实施。基线为root冻结分派提交；必读README、CURRENT、CONTRACTS末节、T761研究及已有同类会话/UI。已确认C0单字节、own6E/status1、B0→完整新入图、重登自动复活不证明旧请求成功；30秒不是新增门禁。

独立worktree离线实施，仅允许gateway/hero_revival_session.py、gateway/standalone.py（仅本功能接线）、tests/unit/test_hero_revival_session.py和本任务记录；不得改其它公共文件/契约/index/world-player/配置/缓存，不得实服/SQL/Chrome/网关/原目录操作或递归分派。输入既有权威state/生命周期，输出契约规定的模块与必要生产接线/针对性离线测试。接口未知点立即向root反馈，不自行扩API。禁止假HP、假地图、自动重发和将重新登录归因为旧请求成功。

测试覆盖存活/不完整/旧epoch/旧revision拒绝、取消零发送、重复请求单发、真实发送锁guard、B0同图/跨服新entry、重连未确认、迟HTTP/事件隔离及超时；按负责层写有意义测试，非本层仅列root接线要求。完整产出提交、测试结果、未验证边界，本任务仅待验收，不能称实服通过。独有输出var/t762，交付列清单；完成后停止，root审查集成再有限里程碑清理。

## 离线实现交付 · 2026-12-09

基线cfc7247；仅本任务三个代码/测试文件与本记录。已读主库T761研究，公共接口严格沿CONTRACTS的`/api/player/revive`、`hero_revive`和SSE `emit('hero_revival',state=...)`，没有采用研究中的未冻结接口建议。

- 独立HeroRevivalSession：当前完整online本人11B6E状态1创建死亡边沿，revision全桥单调递增，切图/重连不归零；HP/stats10与真实死亡cell同步，MP等待真实零值，清本地pending/combat计划，无自动发送。101/102特殊分支禁用。
- 严格epoch/request_id/death_revision，request_id仅1–80个ASCII字母数字/下划线/连字符，request_lock内保留请求，真实Connection写锁guard重核操作对象、死亡对象/revision/cell、client/world/zone/entry和pending资产，单字节C0只写一次，无30秒门禁。复活自身不调用存活前置，不用本地移动/普通战斗阻塞；其它共享动作经既有check_shop_idle阻挡复活未决。
- 仅实际write barrier之后B0，同GameClient允许更换zone，完整新66/69屏障、同名、满HP/MP确认；同地图合法，B1/旧6E0/HP变化/单66不足。B0中间world=null仍显示同client过渡收据。超时/不明发送/断线保持unconfirmed并按当前owner恢复，不自动重发；新登录同名仅prior_session旧历史，跨角色不显示。迟HTTP/旧timer不会改新operation或中止替换连接。
- 生产接线包括初始化、状态/SSE、phase、B0/B1、66、own6E、69完成、API及共享锁；root负责T763/index/world-player和完整实服验收。

验证全部离线、无配置/共享缓存依赖：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest test_hero_revival_session -q
# 23 tests / 0.240s / OK，含真实Connection写锁、生产API/完整归档入图回放。
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest test_hero_revival_session test_standalone test_pet_entry_session test_hp_session test_chat_session test_owner_move_session test_pet_stat_session test_pet_heal_session -q
# 232 tests / 9.893s / OK；root要求的最后死亡cell同步/请求编号收紧后仅重跑上述23项，不重复全套。
git diff --check
```

SHA256：

- gateway/hero_revival_session.py：`6ca1642817dae9b38e1421d34a4db2e95d07ba43e5f41a5e7059e342859f8b7b`
- gateway/standalone.py：`bde2fdc03d029eadefd76fd3b59e6b575d3b940275a47bf8e7b6f84b83724e9d`
- tests/unit/test_hero_revival_session.py：`6c05132c721e3e543bca0b72606471bc645e85133f01b6d218cfeb4efa92c82a`

无独有var产物；测试仅使用自动清理的临时合成WEB/runtime，不创建配置/cache，不访问网络/游戏/SQL/Chrome/原目录。未声称实服通过；真实自然死亡/C0/移动/退出与恢复资产核对由root有限验收，特殊地图、原地复活、拒绝和其它断线切点仍欠项。交付后停止，等待root验收集成再安全清理工作树/分支。
