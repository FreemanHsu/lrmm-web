# T248 — 首次奖励实服 UI 工具准备（尚未执行）

2026-12-07，root；共同基线a2f5466，新增工具工作树待独立复核/冻结。工具 `tests/browser/test_starter_reward_live.py` 明确授权参数齐备才允许运行，help/import/digest不连接。仅操作专用已存在角色1707120701，绝不重跑创建或首次入图工具main。

目标顺序：手动选角登录→核当前完整空前态→NPC383原菜单→本地预览/取消零POST→唯一确认专属奖励POST→实际完整目的态→正常退出→再次手动选角被动重登→完整重登后态→正常退出。正常8POST，无移动、战斗、拾取、交易、物品使用、复活、召唤或SQL。来源和实际加载资源固定摘要，原slot0完整02行保护摘要来自归档，只核当前原行不变而非旧全部资产重验。

前置必须由root重新核当前进程来源、独占操作权和offline epoch；工具不发现/重启进程。当前运行网关仍历史c4aaff5，不能直接运行此工具。T245业务独审已由root核6个文件SHA并复跑7项通过；T246 Chrome暴露传送按钮共享锁缺口，root已修，尚待重跑。T247只读存档模型与T249工具审查进行中。

固定同源请求白名单、按登录周期的一次性预算、UI UUID绑定当前candidate、旧/超出一个自然交接epoch禁止操作。失败只在仍证明属于本工具的会话中尝试一次正常退出，不重新领取。不确定已经转移的owner需root核验，不关闭替代会话。所有截图仅自身奖励DOM，不截图世界其他玩家。

正常退出后只读固定 `var/starter-reward-journal.json`，不构造journal/store、不加锁、不写；使用现有纯`_validate`重算完整证据，核永久墓碑和唯一request_id、API两个postcondition digest、当前完整重登public一致，导出单个operation及文件SHA供T247后置SQL比较。报告显式区分delivery、可见目标、未知复活点与未核存档；不会将JSON落盘当游戏SQL保存。

当前9项工具离线检查通过：严格意图/方法域路径/首轮限定、预算消耗、Zone包白名单、仅自身public投影、完整journal/API/public交叉核对、无参数拒绝、digest惰性、一次自然handoff及owner保护。全部临时/合成，未实际启动Chrome或连接本机18800；独立T249复核后继续修正，不能按此准备报告宣称真实领取已验。

T249独立复核发现工具两处确定缺陷：异常清理原实现没有Bridge认证头；journal核对原只比digest，未核API意图身份。root修为复用既有内存token/ownership重核/guarded选角取消的cleanup helper，并从落盘操作重建公开意图/源/发送状态及完整postcondition投影，实际调用另外核两个stage各自public与原提交意图。T2493项复验通过，root新增双stage及保留digest但改字段的反例，工具现10项+独审3项+存档模型17项=30项定向通过。修复前未执行本工具，未留下真实在线会话。

冻结前全默认1911Python（28.683秒）+全部JS通过，无资源跳过（var/t245-249-integrated-default-01.log），包括root对T24717项的再执行。真实运行仍须固定SQL后置driver及异常仅观察流程准备完备、当前网关源/离线/独占权重新核实。

root依据T245“完整post先于69 drain”的已验事实继续修工具读取竞态：目的态轮询必须同时ready/online及三个完整资产标志，再取得public；截图前等待实际页面epoch/map/收据digest一致，不能在后态刚落盘但69未完成时把其当UI就绪。新增反例后工具11项+T2493项通过；未实际运行。
