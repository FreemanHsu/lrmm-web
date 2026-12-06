# T156 · 同Manager连接角色选择会话

状态：独占文件实现及合成离线验证完成，待root接线验收；2026-12-07，分派基线 `0c491d3`。本任务没有提交。

## 交付与接口

- `gateway/character_selection_session.py` 提供 `CharacterSelectionSession` mixin；仅依赖asyncio/copy，无配置、网络或GameClient导入。
- `init_character_selection()` 只在对象初始化调用，建立公开 `character_selection=None`、私有manual标志/已选身份、单调serial、future/context。手动logout或新login由owner显式清manual标志和已选身份，不能重调init使serial倒退。
- `choose_character(client, rows)` 先核当前client/desired/严格epoch及完整原02公开记录；有缓存身份时只接受新列表中原slot/name精确匹配，返回独立 `{slot,name}`。否则创建选择context，先set_phase(selecting)，后发布waiting并await；future返回后再次核epoch/client/desired/phase/context才固定身份。
- `select_character(obj)` 持共享request_lock，严格接收 `{epoch,selection_id,slot,name}`，只原context列表匹配且future未完成时提交一次，并发布submitted。返回 `{selected:true,epoch,selection_id,slot}`；重复提交拒绝，不重复发布。
- `invalidate_character_selection()` 取消当前未完成future、撤销context并清公开lobby；仅原有公开lobby时发布null。不清已选身份和manual标志。旧回调finally只有仍拥有同context才能清理，不能取消替代会话。

列表完整保留原02的slot/name/type/level/stats/status/status_time/pets字段，额外字段不会公开；私有列表、公开状态和每个事件分别复制。名称禁止空/NUL/替代字符/非法Unicode，要求GB18030严格往返且不超过12字节。slot限严格整数0..2且互异，type/level等按原wire范围保留，不猜职业语义。空列表保持可取消waiting，没有默认角色或入图副作用。

## Owner接线要求

root负责StandaloneBridge mixin、state/SSE/API、login/logout/run_session接线，以及GameClient同Manager连接选择与06发送。所有非selecting phase和客户端替换必须invalidate；每次新GameClient回调捕获对应client及epoch，入口拒绝旧attempt，不能让闭包沿重试循环漂移。API提交以后到future恢复前若上下文变化，不固定身份。正常接受后的身份跨自动恢复保留，logout/新login清空。

本模块的严格错误统一ValueError，取消沿CancelledError传播；没有读取Manager、发06、创建05、删除、Zone或资产操作。

## 验证

`python3 -B -m unittest discover -s tests/unit -p test_character_selection_session.py -v`：22项PASS。仅合成FakeBridge/本地构造02 parser数据，无网络、配置、实服、进程或缓存操作。

覆盖等待/提交事件顺序、旧callback/旧finally、epoch/client/phase/desired换代、锁等待后复验、提交后await前换代、双提交、原槽同名恢复与同名异槽拒绝、注销重登serial、任务取消、空列表、输入/公开/事件/返回值mutation隔离、额外身份字段投影、名称/类型/数值边界、原parser完整公开形状。`git diff --check --`限定本任务三个文件通过。

仍待root集成验证HTTP/SSE、Manager断线及09有界读取、旧配置角色路径、浏览器刷新/取消；没有真实选角或入图证据，不把离线通过视为实服验收。


Root集成进展（待实服）：已将同Manager异步selector接client/standalone API、SSE及网页面板；保留配置角色旧入口，新选角请求固定slot/name，自动恢复不得回退默认角色。root新增6个bridge集成tests、6个实际Connection合成选角tests及JS transport checks。T159独审找出半帧取消/迟到退出/旧hydrate/取消null绕过，均已修复并独立3Python+4JS通过；默认首次941 Python+全JS通过（T158最终新增测试另复验，后续整批冻结再跑）。未有新选角实服，旧backend仍7e50d57。
