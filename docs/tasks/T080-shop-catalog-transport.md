# T080 · 只读商店目录会话网关mixin
基线4bdf922，T078纯state已主验提交，T077当前NPC90配置已核对。有限任务只读mode0目录，不开放9D/卖出/消费。必读CURRENT/CONTRACTS、T066/T075报告、gateway/standalone.py/dialogs.py/skill_session.py/shop_catalog_session.py/movement_guard.py。root拥有所有公共文件；你只写gateway/shop_session.py、tests/unit/test_shop_session.py、本任务单。无网络/SQL/游戏/缓存/原项目权限。

实现class ShopSession（mixin），init_shop_session()/reset_shop_entry()、invalidate_shop_phase()、check_shop_idle()、async shop_action(path,obj)、observe_shop_catalog(body,t)、observe_shop_notice(body,t)、invalidate_shop_npc(key)。self.shop_session为ShopCatalogSession。root负责新66/phase/9C/52/实体变更/API/其它操作互斥接线；无需改standalone或skill_session。state view由root加shop_session，publish emit shop_session state/result（event的epoch/id由emit加）。

API仅/api/shop/open（严格keys epoch/request_id/npc_key/expected_resource）与/api/shop/close（epoch/request_id）。锁内ready/world/client/严格整数epoch、当前可见kind5身份/resource90与已知map057、id0..63、活着、无pending移动/战斗/物品拾取/背包/NPC/技能，motion_proof+reported_near16；使用现flags/width/height，防战斗污染。固定9B mode0；资源90仅依据批准策略，机制不能硬编码目录或槽14/3704/价格。可在本文件只读POLICY描述中记录service=ordinary_shop/menu_type2/server_type2/map057/evidence t077，不扩其他资源。

同ID先取缓存同身份并不发送；缓存不复活目录。新pending在await前保存并publish；send捕获epoch/client/world/flow并wait_for3s。只在matching current context解析9C、当前可见同resource、pending唯一时receive；无pending只元数据diagnostic不建窗口。pending close隐藏保锁且匹配active request_id；旧close不能清新窗口，close不发送游戏包。expire/发送异常/CancelledError：仅该context仍当前且该请求pending时标unconfirmed并关闭自己的zone取新epoch，不重发；不能迟到覆盖已received或关闭新client。invalidate_shop_phase清目录/未决→unconfirmed且锁存直到新66；root正常phase无须这里再abort。NPC移除/复用使已收目录失效，pending则unknown+resync，不能清NPC阻挡。

52仅支持严格mode0(3B)/mode1(4B)、npc0..63；保留未知mode诊断，不假定status业务。匹配当前目标的52作为保守目录失效（与原UI差异），不是购买ACK。没有pending且无catalog时不创建状态。所有输出deepcopy，私有context不暴露。

测试使用纯mixin harness/fake transport，不调用实际Standalone新增接口。覆盖正常9B/9C空/多项、严格输入/范围/权威位置、shared locks、同ID不发、旧epoch/client/world/flow发送返回/超时/取消隔离、close晚到不重开、NPC/52失效、结果先于send异常不降级、坏包不半更新。不得导入buy_one_request或发9D。交付测试/集成hooks清单/未验边界，不提交待主验。

## 交付 · 2026-12-07 · 待主验

分派基线 `4bdf922`。独占新增 `gateway/shop_session.py`、`tests/unit/test_shop_session.py` 并更新本任务单；未提交。没有网络、游戏、SQL、服务控制、缓存或原项目操作。共享目录中其它公共修改属于主流程，不纳入本交付。

`ShopSession` 仅发送 `shop_catalog_request` 的9B mode0；不存在购买/卖出入口。资源批准记录仅含90、ordinary_shop、menu_type2、server_type2、057和T077证据；目录商品、顺序、基础价与税率全部来自当次9C，不预设商品或价格。API精确字段、严格整数epoch/资源、ASCII请求ID、规范kind5 key、0..63索引、可见身份、当前地图、生命、共有未决锁和权威位置门禁在request_lock内完成。已缓存同ID先核对同身份再返回，不复活目录、不受随后位置/可见/技能锁变化影响、不重发。

私有context绑定epoch/client/world/flow及具体zone；新66才重建。新pending与事件先于send的第一个await。发送以wait_for 3秒界定；发送成功仍pending时再设3秒回复期限，沿现有NPC有限等待模式。结果收到后的发送异常/取消不降级；unknown只expire自身仍pending的ID，发布unconfirmed、进入reconnecting并abort捕获zone。普通phase失效只清目录并锁存uncertain，不另abort；不能由ready切回true或缓冲9C解除。旧context、旧ID计时器均不能改新状态或中断新连接。

close必须匹配active request_id，只隐藏窗口；pending保锁，晚到回复终态closed且不重开。NPC移除/复用和匹配目标52保守失效：已有目录只隐藏，pending则unconfirmed并同步；世界NPC阻挡、背包、金币均不修改。52严格mode0=3B、mode1=4B及npc0..63，status只作原始元数据，不推断业务ACK；未知mode只诊断mode/字节数，不输出正文。无pending的9C只诊断opcode/字节数，不建目录。

## 主流程集成hooks

- `StandaloneBridge(ShopSession, ...)` 并在构造中调用 `init_shop_session()`。
- 新66安装完整world后调用 `reset_shop_entry()`；它发布空目录视图并绑定本次owner。每个非online `set_phase` 调用 `invalidate_shop_phase()`，新66前不得自行更换或解锁flow。
- `state()` 增加 `shop_session: self.shop_session.view()`；`emit('shop_session', state=..., result=...)` 内不带epoch/id，由公共emit添加。state/result都是deepcopy；私有context和请求历史不公开。
- 当前packet owner回调内9C调用 `observe_shop_catalog(body,t)`，52调用 `observe_shop_notice(body,t)`；这些方法不接收网络owner参数，因此必须保留公共旧client回调隔离，不能把旧包作为新owner包转交。诊断事件是 `shop_ignored`、`shop_notice`。
- 可见NPC删除及同key资源复用调用 `invalidate_shop_npc(key)`；它不清NPC放置阻挡。
- HTTP精确路由open/close到 `await shop_action(path,obj)`。移动、战斗、拾取、背包、NPC、技能、手动resync等其它意图在共有request_lock内调用 `check_shop_idle()`；该方法阻止pending/uncertain，已收到且可见目录不占用未决锁。关闭操作本身仅需当前会话与active ID。

## 离线证据与限制

- `python3 -B -m unittest discover -s tests/unit -p 'test_shop*.py'`：59 tests PASS，包括21个独立transport tests、21个纯状态测试和17个codec测试。
- transport测试不导入Standalone，真实调用mixin+codec+纯flow，只替换网络为FakeClient。覆盖空/多项/未知kind/高位u32、严格输入和错误包原子性、全部共有锁、flags与权威两端点/16格边界/战斗污染、缓存与deepcopy、close迟到、52与NPC失效、phase锁存、旧请求计时器、每个context坐标独立替换，以及新66后的25组return/error/timeout/cancel/timer组合。
- 使用真实asyncio task取消与缩短到1毫秒的真实wait_for超时，另检查生产调用传入3秒；确认结果先于异常/取消仍received、仅一次9B、捕获zone只abort一次、锁正确释放。
- 不含主流程公共接线回归、浏览器或真实9C目录/营业/税率验收；当前任务只证明离线传输状态边界。没有消费或购买验收，也没有任何9D发送。
