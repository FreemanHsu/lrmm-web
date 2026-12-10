# T1114 · 全体复活首次正常流程（准备合同）

状态：actual03首次正常C7代表流程已通过root与T1125有限原包验收。原actual01/02 failed保留，不改写；下方准备/交付段是当时状态，由本段覆盖“尚无C7”的历史描述。

## actual03 实际结果与前置失败

执行及加载9f74c741：784正常slot2完整入图，当前两只38级口袋3/4、20源与税100/最高费45396严格核同。正常预览取消零POST，唯一C7原发送计数199=1，原RX按BE7995725→A403→BE7986824→A404，两笔各8901GP，共17802；实际SSE seq32..35与每个进度/原包精确绑定。七POST全200、零移动；正常close服务零zone写，硬刷新零POST与同收据，一次785恢复完整66/六67/68/43/44/4A/46，只认证64/69；旧收据prior_session不补ACK，正常offline786/close785完整、操作权released。

六宠完整业务字段及非目标资产保持；两目标原variant1→0，HPMP原已满且不变，不称回血收益。785新67仅槽3/4各offset30从1→0，其余120B所有字节在本次实样均保持（包含旧允许96..99的字节也没变），金币8004626→7986824。545执行源、207加载源、runtime/lease/原report/RX指纹核同；实际预览及confirmed图root已目视，两行实际费与2/2反馈清楚。

actual01因当前两个捕获点写同一9C两行而在付款前停止；4d1e72f1/fff00b28仅接受相邻完整同形同值双行并独立要求9B/9C计数各+1，非通用去重。actual02已提交HTTP意图但7468B正文被旧4095B入口在readexactly/api_post之前阻断，TimeoutError原件保留；T1121冻结真实Bridge.http内存复现与计数/收据/资产证明无游戏C7。T1122将仅all接口限为1..65536B，过限413、其它接口限制不变；T1123安全加载后才新fresh执行actual03。两次失败均零C7/BE/A4/经济变化，完整关闭，不存在重复付款。

证据：`evidence/t1114-bulk-failed01`、`t1119-bulk-first-audit`、`t1114-9c-capture-fix`、`t1114-bulk-failed02`、`t1121-bulk-http-audit`、`t1123-deployment`、`t1114-bulk-actual03`及T1125独审。原始出站C7字节未捕获，发送依据为已审API/codec、唯一POST及真实send计数；wire无事务ID。所选SQL、随机部分/税漂移/未知切点、Windows及低余额兼容/其它等级仍欠；活动宠HPMP回退不因此修复。禁止为补证再次复活这两只宠。


## 复用与范围

复用现有live_owned_session.OwnedSession、navigation/npc、slot2根认证/原包/metadata/完成态resync/正常close外壳。仅新增`tests/browser/pet_revive_all_flow.py`的`run(x, raw, entry_offset)`与实质窄unit；没有CLI、登录、启动浏览器、凭据、服务或独立cleanup。root设置`bulk_revive_boundary(stage,before,after)`，每阶段严格True后执行；原T641单只流程与其旧023起点/固定slot1/金额不改。

fresh角色slot2/1707120702/type0/map057，完整ready/online/66+六67+68+43+44、无活动宠，完整20槽，仅3和4两只variant1/Lv38，其余0/1/2/5存活；这是代表流程的准入，必须fresh核原始来源和全部属性，不直接使用775历史代次。出现其他候选/未知价域/异动即停止，不选择子集。历史最后775前像仅与当次比较，不触发补用药/召唤/施法或重复旧收费。

全程600秒、最多12普通主人移动、单次open/C7/resync/logout、总C7预算45396GP；无切图、学习、物品消费或其它付费。复用真实地图碰撞/已报告路径与当前NPC28近距。不可见时119,108仅既有有界导航提示，见当前NPC后只认fresh对象/实际坐标；最后第12步后再核近距，绝不第13步或重发超时移动。

## 正常入口与结果

正常服务面板选择fresh资源28并open一次，原9C当前NPC/mode0/u8税/当前revision、身份/全路距16核同。当前两只费用与最大值只调用已核provider；网页bulk_quote/20源/原包源逐一相符，gold覆盖45396。保留current quote合计与max分别，税不是线内硬限。

正常DOM全体预览显示两只/预计总费/最高费、取消零POST；重预览后唯一确认，UI产生UUID，body严格T1110。唯一原C7计数199，原9F/C3/普通物品使用计数均0。HTTP200不算确认；当次完整窗口原RX独立BE→A4逐只两对、真实顺序槽3→4、精确原费用/全source/generation/seq及终态public收据全部核同。两只满HP仍按原variant1收费，不称净回复收益。未知、异额、只一对或掉线立即停止后续业务，保留部分行与原包，不用恢复补ACK、不继续第二次C7。

完整成功后正常关闭服务一次（零zone写），硬刷新零POST且当次收据/全资产/写计数不变；一次完成态resync，新完整66/六67/68/43/44，只认证64/69无业务重放，prior_session仅历史。正常logout一次，offline/空world/latest/pending/零zone及完整关闭链；root唯一负责异常cleanup与释放，不因源差异阻止关闭仍可证明自有context。

## 全资产与证据

fresh、每步移动/9C、before_confirm、result、closed、reload、before_resync、recovered、final全部保留。唯一允许经济变化为当次两份BE累计实际fee，六宠中目标3/4原A4对应variant0/HPMP=max；其它身份、等级、经验、装备、synergy、技能/点数、quests、inventory/equipment、主人14stats/GP外成长等全比较。旧原record/hash不是重写后的raw；同entry projection以真实Lifecycle重放归约，恢复新67逐parsed字段与120B保存对照，已知96..99连接字节差单列，不放宽其余未证字节。原timer只按现有已验范围记录，不扩大豁免。

记录原RX完整行与偏移/时间、唯一动作窗口、每只BE/A4与SSE、请求计数、source/deployment/runtime/lease SHA、实际过程和原失败。未裁掉失败或将离线补查改为新实服。所选SQL、随机部分结果/税变、Windows、全局活动宠HPMP回退与其它等级仍欠，不为首次成功而重做旧消费。

## 有限离线验证与交付

先以历史脱敏原66/67等验证源/全20/两死宠识别、当前费/最大费/真类型、逐只BE/A4错序/缺项/旧代、非目标差异、raw恢复及末步接近。正常流用内存页面/OwnedSession边界验证预览取消、唯一POST预算、无未知续发；不写镜像实现测试，不运行浏览器或实服。保存原失败与有限commit，root审后顺序集成、独占执行与独立原包验收。

## 准备交付（仅离线，待root审）

共同基线 `be87d0ac`，仅新增 `tests/browser/pet_revive_all_flow.py`、`tests/unit/test_pet_revive_all_flow.py` 及本task交付段。`run(x, raw, entry_offset)`接受已认证 OwnedSession，entry_offset由root在登录前冻结；返回恢复后的最终online快照，**不自行logout/cleanup**。实际root必须在其预执行与dispatch guard同时落实600秒、12move/一次9B/C7/resync/logout、完整归属/loaded source/lease/runtime，并保存原RX。root加载新公共实现后才能实际运行。

### 组合接口与原证边界

- 复用 OwnedSession.approach/navigation/npc/write/click/wait/snapshot，正常DOM预览/取消/唯一确认；不复制认证、导航算法、transport、恢复归属或异常cleanup。现approach第12次移动后先检查真实近距，测试明确不会走第13次。
- 必须提供 `bulk_revive_boundary(stage,before,after)` 严格返回True；阶段为 `fresh, approach, before_open, after_open, cancelled, before_confirm, confirmed, closed, reloaded, before_resync, recovered, before_close`。approach在原helper每次check调用前后取fresh快照，root dispatch仍负责真正写锁前检查。recovered回调先证明并采用自有新context，随后才做新entry资产核对；任何差异抛错后root仍负责可证明归属的正常关闭。
- `EXTRA`冻结完整browser Python导入集合、历史报告、本合同/T1110和新测试；root构造OwnedSession时加入其extra_sources，最终再次核source_hashes。模块无CLI/发包或浏览器创建入口；静态导入无实服动作。
- 历史基线准确读取 `docs/evidence/t1103-delayed-f-actual01/actual/report.json.gz`，解压SHA `b8b2228c235e571184912a37fd6b1195d16a3a468d3b8f8a7a8c4db9c1868714`，唯一步骤 `quick_item_before_close` /775。未使用不存在的final_assets；历史只作全资产比较，实际完整67与代次全部来自当次。
- 每个当前快照以现有 preparation_lifecycle 严格原RX时间前缀独立重建全部六宠与revision，保留read-after-snapshot后缀但不拿来解释早快照。入图独立核完整66全部owner字段、六67、68、43、44及4A/46；46既有同刻脱敏双捕获只按原已证形状处理。
- 当次body严格公共合同七字段（含UI request_id），全20位置及两目标报价/max45396逐值核同。新原RX恰BE/A4/BE/A4、槽3→4、真实费用/余额、完整Lifecycle和最终收据严格吻合才继续close/reload/resync。raw capture没有skill_rx_seq，**绝对序号不从raw推导**：真int递增/同操作，绑定真实SSE pending_gold及owner_pets.sequence/received_ms/完整pets，同时独立原包顺序核。每个BE/A4后的完整进度SSE和最终SSE逐值相符，不以最终HTTP200替代。
- 被动EventSource仅在原正常页面收集≤4096条SSE；不写状态，finally关闭该观察器。业务失败/部分/异额/缺证/原代次或源变更立即停止后续业务，不重发；原root保留失败steps、RX、SSE与所有请求。
- 同entry保留收到的完整120B/origin/hash和generation；A4保留旧variant1 origin而由真实归约得到variant0，这一点在当前新helper中明确校验revive provenance。恢复新67只在比较副本中对应实际A4的record30与当前HPMP82..85；所有真实before/after完整hex/SHA及offsets原样报告，原helper matches_transfer_record默认readdress=False只额外允许96..99，92..95/地址/其余字节严格。全decoded六宠、技能/点数/quests/44/物品装备/成长及主人14stats严格；仅复用既有明确timer范围，本角色8326的type1 duration不新增豁免。主人原BC/BD的瞬态属性改变不能被相同终值掩盖。
- 每阶段请求计数严格：初始64/69，一次9B/一9C、一次C7/两BE两A4，0次9F/C3/物品写；正常close零zone、hard reload零POST/收据不变，一次新entry只有64/69业务计数且旧收据prior_session、不填旧ACK。最后留给root唯一normal logout及offline验证。

### 验证、原失败和指纹

`python3 -B -m unittest discover -s tests/unit -p test_pet_revive_all_flow.py -v`最新 **10项通过**（`var/t1114/check-04.log`），覆盖真实归档775完整源/两目标/报价真类型、原BE/A4缺失/错序/重复/旧epoch、SSE缺证/元数据漂移、非目标资产/原包变化、恢复96例外与92/地址/HPMP拒绝、原helper12步末到达、内存正常预览取消/唯一C7/close/reload/resync、边界否决/取消意外POST/部分未明/期限超限不续写。新事务全部明确synthetic，仅原历史入图为已有事实，无Chrome/HTTP/实服。

首次 `check-01.log` 2项失败原样保留：旧origin_bytes强制原variant==当前variant，合法A4派生投影仍保留variant1原始120B。修正只在本新增模块接受目标3/4、原1→当前0、明确revive provenance的来源比较副本，原raw/hash和旧helper未改；`check-02/03/04.log`记录后续通过。没有改写失败日志或将修复称实服成功。

复用相关回归：`test_pet_revive_all_intent.py`16项、`test_pet_revive_payment_live_driver.py`13项通过，日志在 `var/t1114/model-regression.log` / `old-one-driver.log`；最新有限共39项。未重做数学/全仓/真实旧9F。交付 `var/t1114/sha256.json`覆盖三个归属文件及全部独占日志；`git diff --check`通过。

仍未发生新的登录、C7、退出或保存验证；实际部分/税漂移/未知切点/Windows/所选SQL和原客户端低余额兼容仍欠。子任务有限提交后停止，root审查公共加载与外壳后再执行。

### actual01 零C7失败后的有限捕获修正

原779执行在9C核验处failed，未发送C7、无本次GP支出；原件与正常780关闭由root归档，状态不改。执行source `09e566751def98117d0e1690c81e0b32807e06af` 的 `StandaloneBridge.on_packet` 通用捕获（514–516）与 `observe_npc_service` 接受复活服务后的捕获（312–317）对同一个body/t各写一次；`Connection.recv` 的trace在真实接收处只计一次。实际capture第43/44行均为779/2287411690.968/`9c060064`，前后9B与9C计数各+1。`skill_capture` 对9C返回None；不是第三个生产者。既有safe_rows不消除此双行，46脱敏双捕获是另一形状，不可套用。

本追加补丁仅将新flow的单行9C要求改为已证接受分支的精确双捕获：严格同entry时间窗口、两条相邻、仅epoch/received_ms/data三字段且类型和值完全一致、当前服务解析核同，独立9B/9C真int计数各+1。完整raw两行和原索引/计数/服务写入 `bulk_service_raw`，不改capture或归约；单行、第三行、异时/异body/异schema/非相邻、第二次真实响应均失败。BE/A4仍原严格两对。后续normal close继续使用已核服务request_id。

`check-07-9c.log` **11项通过**（原10项加779形状/独立计数与反例）；完整内存流程到close/reload/resync通过。`actual779-9c-replay.json`只读原actual01直接复放通过，保存原report/RX及执行commit五份来源SHA；不把离线修正记为actual成功。`check-05-9c.log` 和 `check-06-9c.log` 的首次离线失败保留：原模型_equal不支持float时钟、合成779夹具碰撞epoch/NPC键不一致；已在窄比较保留有限有序时钟校验并逐类型比较，夹具身份修正。未改旧日志或原失败。追加提交，不重写b00543b1历史。独占 `var/t1114/sha256-9c.json` 保留本次指纹。
