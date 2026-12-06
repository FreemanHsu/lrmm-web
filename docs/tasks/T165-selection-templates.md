# T165 同一选角连接的只读模板读取
基线49792d8，root实施中，未加载或实服测试。已有HTTP20959仍加载6bfbd65，offline4，游戏/SQL操作权无。

新增ManagerTemplateRequest只协调一个03请求、共享future/只读缓存、HTTP取消不取消底层future；GameClient._select_on_manager仍为唯一收包者，新selection_templates()不重认证、不建第二Manager、不入Zone。循环仅消费有请求的完整03和严格有界09，未知/重复/未请求03拒绝；03发送与响应分别15秒边界；取消/失效撤销所有自有任务，选择完成继续移交同一未完成帧读取，不能中途cancel后复用流。

新POST /api/characters/templates严格{epoch,selection_id}；当前desired/client/selecting/未提交future且对应身份才允许。共享request_lock只用于开始/发布，不跨网络等待；loading阻止选择且取消仍可取得锁，成功状态以SSE和state.character_selection.creation_templates={status:ready,templates}发布。缓存同lobby共享，不重复03；失败为unavailable，需取消当前会话，不盲目再请求。旧等待结果在新lobby不得发布。原无03的选择路径保持。

当前只实现读取基础设施，尚未创建玩家UI或编码/发送05。T162纯draft另主审，T163资源和T164宽度研究并行；T166独审仅离线。相关新增11测试覆盖实际fake渠道收发/同连接03→06、取消waiter/close、旧会话、HTTP形状和状态，原37选角回归通过。没有将这些写成实服通过。

T166独审三缺陷均已修：HTTP waiter取消不再毒化会话模板状态（独立会话task+shield）；03 send/drain与close竞态即时取消，保留15秒发送/响应界限；HTTP恢复后重新核context和task，已完成旧结果也不能在换代后报告成功。同lobby loading重复请求共享task，不重复03。invalidate取消会话task但不让旧任务抹去新状态。当前独立13+root11模板测试PASS，原选角/draft邻接69通过，默认全量运行中；实服尚未加载新代码。

T166最终16独审测试交付，root主审已阅读；默认首次991项因T163顶层Pillow依赖失败，root修惰性导入，原资源4项复测通过，重跑默认中。未用改测试期望掩盖依赖问题，失败日志var/t165-default-tests.log保留。

最终默认996 Python+全部JS通过，无资源跳过，指纹与失败日志摘要入docs/evidence/t165-creation-foundations-offline.json。root主审通过该有限基础设施；真正玩家创建继续实施。
