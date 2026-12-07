# T337 — 单只宠物复活可玩闭环（root统筹）

基线45c3033；上一轮T330实际移动/恢复和T334正常页面已验收，属于有效进展。当前D09是D04专用角色召唤前置：六宠variant1/HP非0不能直接召唤，已有服务9B/9C和A4生命周期，缺主动单只9F、费用与确认/UI。

T335工具读取已取得libm/libgcc；T277已证powf落binary32、转换条件，不再重复其全部静态调查。只对真正影响报价的超越运算和CW推进有界验证。T336先做纯BE→A4确认，与生产API隔离。两工作树base45c3033，只有自己新文件，无真实操作权。root仍唯一实服/console/cache/进程操作者，当前未新增登录/付费/console。

公共模型约定：PetReviveIntent(request_id,pocket_slot,lifecycle,expected_source,service,expected_service,fee,gold,sequence)。完整当前源projection/generation和服务身份冻结，可信fee由适配器计算不接受用户指定；已有完整origin且stats_current的合法派生variant1可支持，不人为限制revision0。9F复用严格codec；实际BE前像连续，等值未扣BE不推进、扣款后重复同值不重复记账、回退冲突；fee0也需实际BE再实际A4。A4必须重演原生命周期且来源/序号/epoch吻合。部分/冲突/超时不认拒绝，不重发、不退款。完整经济锁、NPC距离/type4、服务失效及恢复由root适配。

资产约束：专用gold0，不能通过出售/丢弃奖励物品或转移旧角色资产筹资。需要实际收费前完成代码/离线与明确可审查的必要操作，再判断是否存在授权资金/材料；阻塞单列，继续其它范围。原型模型不是D09完成，待正常UI、真实结果、异常、重登存档。

## 税阶段已收束

T335第一提交acdf2acd→主库1528e93，root逐行读新116行工具和测试，复跑8tests/1.933秒及归档认证/768组合分类，结果与固定fixture一致（var/t335-root-tax-modes.json SHA58c637e5969037e3616f11ac962b4dd6a3b6310618b97dedd70d0944db804178）。结论仅在基础B已另证前提下，1024/7247/8901三个B×256税×12初始化CW×12处理CW均一致；其他B存在反例。不是当前已证报价。

T335继续固定原kernel指令探针，T338在base45c3033独立树准备root运行器。计划输出64B头+786432条16B记录、约12MiB，仅独占/tmp自有目录/自身子进程，固定原库哈希、CPU/墙钟/文件上限和退出清理；报告有限结构/摘要及36关注记录。不附加或修改任何服务进程、DB、游戏状态；需要root审查冻结后才执行，当前仍零实际console/9F。

## 纯复活确认已集成

T336子提交d567e2e→主库86d8f65，root逐行读模型、25项新测试独立复跑通过（0.042秒）。使用T266真实脱敏六宠67前像，BE/A4/fee是明确合成离线事件。完整源/服务绑定、fee0实际BE要求、重复绝对余额、未扣款/不明不认拒绝、部分与旧epoch隔离、来源变化/revision缺口及其他资产不变均覆盖。agent的176定向组合为其执行结果，root没有冒称再次跑176。

没有人为新增packet/revision0限制；但当前公开生命周期没有stats_current=true且variant1的派生口袋正例，记录此事实而非私有造链。仍未接9F发送API或支付界面，不能标D09已实现/已验收；数学执行与实际资金前置仍保留。

## 原数学指令探针主审

T335第二提交f08c275d→主库e148f34。root逐行审生成器、适配器汇编、原kernel反汇编/PIC/常量和6项测试；主库复跑6tests/0.823秒、实际离线构建通过，输出var/t335-root-math-probe。ELF163840B SHA5b68569692aad9598499ceacd0c74f3bf6df10673ff8e6faae8640fcfc3a5f9e；292B适配器SHA45488bfb21d2317f1a4c4c1cf8765bab76d46fadf5cf23cdd744ca1e42536068；681个原数学字节、12模式×65536输入。每case FNINIT、实际CW回读、f32位型与64位截断保存。仅write/exit syscalls，无loader/网络/游戏程序。此时未执行，6tests里的全输出是明确parser合成输入，不当数学结果。

## T338执行冻结前主审

已主读613行运行器及13项测试。初版69c8c24的shell ulimit文件块单位歧义由root指出，修复9024d23使用child resource按字节设CORE0/CPU20/FSIZE13631488后直接exec固定probe，并记录自有nonce目录方便失败接续；主库18f5b23/f56f478。root13tests/1.431秒通过。来源只有固定T335 profile；前后仅GET离线，无服务进程/DB读取，完整12MiB在guest校验，只返回摘要/36样本。

06:52:53.974664UTC root独立GET与ps/lsof核自有PID28996/父28978、主库cwd、18800唯一监听，loaded f18b30a的65个Python源全部相同；现场仍offline32/retry1/worldnull/close31完整。var/t337-math-preflight.json。root保留唯一console/数学probe执行权，其它agent只离线。下一步冻结当前源后执行一次，尚无实际数学结果。

## 2026-12-07 实际探针失败与支付接线集成

T338-01在06:56:57–06:57:23UTC实际运行，工具0de921d/source digest b6d31b31a8d4a2859cefebb21d63b07fafed8c9647d6e7bf3bf2025309716b0e，网关loaded f18b30a/PID28996。child正常exit0，但guest_stage=output校验失败，原工具未保留细分原因，不能断言为数学差异或限时。临时目录清理与自有console退出已确认，前后offline32/retry1/close31且worldnull。原报告完整归档evidence/t338-revive-math-probe-01.json；无新游戏动作/DB/服务进程访问。T338 agent仅离线细分诊断，禁止自动重放。

root已读T339 UI差异和T340全部300行付款适配/Standalone接线，顺序集成c25ca0b/dc1930f。报价默认None、不启用支付；API/UI是中间进展，非真实复活验收。222项复活相关Python/0.870秒、17组新支付UI、10组旧查询UI、live_connection通过。Python日志末尾failed launch_chrome JSON来自单元fixture的故意失败路径，不是本次启动真实Chrome。scripts/test.sh加入新支付UI检查。T341独立复核经济接线与恢复，T342实际Chrome离线支付场景。

整批默认检查在补收据列表前通过：2846 Python/75.039秒 +全部配置JS，无资源跳过，var/t337-integrated-default-01.log。T341独审实际复现P2：A完成事件丢失且另一标签页接续B，同epoch刷新只含B时本页仍卡A pending。root补snapshot当前entry最多256公开result列表，UI先匹配A完整身份恢复其终态再接B；未放宽SSE/未重发/未暴露intent。新增真实Standalone离线A/B序列及JS有效/缺失/重复/旧epoch/坏元数据列表检查，30会话tests与19支付UI组/10查询组通过。T342继续最终Chrome版本检查，T341复核该修复。

T341修复独审已集成6610de9，root追加251相关tests/3.754秒通过。T342工具3bef386→dc3407b：root读308行隔离静态server/内存transport/正常DOM场景代码，独立核对58源及7截图SHA并目视桌面预览/窄屏历史预览。最终03 Chrome159.0.8154.58、10场景、3.546秒、6内存POST/1内存GET、零外联/API请求及页面错误；实际浏览器/自有server均关闭。报告SHA5f450c25fcb8d6920c12536b0e9a2e80b58a0b067375dd9dec8ecf7e8213282c，evidence/t342-pet-revive-browser-03。原01因合成夹具漏map_collision失败、02原版9场景通过亦原样保留。此为实际Chrome与合成状态，不是实服复活、原客户端视觉对照或持久化证明，不重复实际执行同一Chrome凑验收。

## T338-02实际原数学与T343生产价格

0730f11诊断修复root14tests/1.567秒通过，未延长原上限。07:10:58UTC再核自有28996/父28978/cwd/listener，offline32/retry1/close31稳定；该进程仍loaded f18b30a，与已变化磁盘区别记录。T338-02于07:11:17.598762–07:11:44.510863UTC实际成功，guest786432条/12582976B校验、36行主机再校验，解析19027ms，outputSHA35ca8644ad7223b577742b83da283b5f2d37d2f540134695a1f83db33c59bd6c。临时目录清理、自有console正常退出、前后offline32均确认。源码10文件起止及root现时SHA一致。报告完整SHA32230f31c96b8b537b3b67a5d86d290290600d1b99993f095b6175ebf2024f69；前置报告SHA4d927d2829f1a557888a09a942fcf5aa23a583038533b25a5dfe2f55923fd6f4，已e14ba35冻结。01缺少细分诊断，02成功不倒推01必然超时，保留未知根因。

三当前等级16/35/38的12模式基础分别1024/7247/8901一致；全raw_u16只有164一致、65372不一致，首个差异9，不能外推三等级。T343 agent独立核profile/libm/36位型与税证据，689d685→14cd121提供无外部依赖有界quote；root读全模块/6tests，64价格+适配+dispatch+Standalone定向tests/1.315秒通过。Standalone绑定当前level/tax，capability标single_revive/read_only=false；基础mixin仍默认None。专用gold0报价affordable=false/零9F门禁另test通过。此为原规则计算支持，不是当前服务器实际扣款/GOT/CW/完整等级支持。

T345仅工具离线准备下一次新加载下的六宠真实报价与余额不足正常UI验证，根不允许9F；T344仅读自然金币取得证据。root将按现有流程确认旧自有网关离线再更新，不重跑旧奖励/购买或动重要资产。

T345工具显式当前quotes模式已交付，root审查新增报价/DOM检查、原POST allowlist和导航接线，复跑58harness tests通过（var/t345-root-harness.log）；实际root执行仍待。T344已收束直接GP来源：原主角solo击杀可SetAsyncGold→BE，但现有四图/目录缺低级出生配置、112已知高等级，不宣称新角色可安全筹足1024GP；普通玩法授权有效，暂未认定需要新资产授权。

root再次核旧PID28996离线32/retry1后正常SIGTERM，父28978及五端口完整退出；scripts/start.sh启动新PID38181/父38175/session12646，loaded8eb385d，68Python与Git提交逐项一致。07:17:56UTC新fresh offline32/retry0/worldnull、last_close=null/zone0已核，var/t345-loaded-runtime.json；与旧相同数值epoch但不同进程/空历史明确区分。准备唯一正常报价观察，不允许9F或任何消费。

## T345真实当前报价、余额不足门禁通过

工具14d8c5d/source digest f5d80891949f368819293b14438a43d92011bbfdef0e86a6ff41bec4f0f07e66，loaded8eb385d/PID38181。2026-12-07T07:22:10.074004–07:22:14.308395UTC实际Chrome159.0.8154.58，fresh32→online33→正常offline34/retry0/close33完整login+manager+zone。唯一NPC28当前index6、税100、一次9B/9C，五POST login/select/open/close/logout，无移动、零9F/付款。六宠槽1/2/3=1024GP、4/19=8901GP、5=7247GP，与当前等级/代次和原规则provider一致；gold0且全affordablefalse/选项与确认禁用。不是实际收费/BE→A4/SQL或原Windows对照。

root逐项核288源码、57实际静态响应、69加载来源条目（含68Python与辅助来源）、两截图SHA，四步完整公共资产及原reward一致；目视实际服务截图。evidence/t345-revive-quotes-live-01/report.json SHA85abec118c7f112f9f26ec895486d8d9456ecfbdf4ca3a7477d47f245a5a1062，原报告/截图/loaded-runtime/旧自有停止前记录/最终只读GET均归档。07:23:38UTC再次确认offline34/worldnull/close33完整。角色057/(107,108)、level1 HP16、gold0、12items/六variant1宠保持当前实测；旧角色未动。

## T346常显费用反馈

实际T345截图暴露费用只藏在禁用select中，不可直接阅读。T346仅给正常窗口加只读当前金币/每宠费用列表，仍由当前quoteFor与源身份生成，未报价明确显示、关闭/失效清空；未变更请求/确认/支付门禁。root审三文件逻辑并复跑21支付UI组/10查询组；增加既有T342工具的实际DOM可见性断言与截图，rootChrome离线11场景/3.565秒通过，源稳定、零实际API，evidence/t346-revive-cost-display-offline。已目视桌面0GP费用与390px布局。该显示修改晚于T345真实验收，不冒称新列表已实服展示，也不为此重跑同一查询。

T347准备一个有界只读当前四图低级出生配置观察，用于确认自然筹资候选；只这一未知点，不扩展完整伤害/全域怪物研究，不操作角色。

## 优先核对已有8115复活卷轴入口

root检查当前原物品目录：专用奖励槽2的8115×10为“宠物复活卷轴”、type4/max_stack999（T345实际记录slot2/count10、所有普通附加字段0）；8593为回城卷轴(活动)，8326勇士徽章，5904..5910奇卡装备。中文名不证明目标适用性或消耗授权，尚未使用任何奖励物品。T348有限确认原卷轴入口/请求/条件/消耗/返回，足够证据后直接接玩家可操作流程；不先为0GP无限筹资研究。

T347只读四图低级配置工具已交付，root读完整薄wrapper/固定SELECT/已有REMOTE复用并复跑6tests/0.146秒通过；尚未执行或获得任何当前配置结论。保留作为NPC付费路径备用，不把暂停查询当本环境不可用。真实消费8115须在实现、适用性与资产价值明确后按授权边界判断，不凭名称消耗。
