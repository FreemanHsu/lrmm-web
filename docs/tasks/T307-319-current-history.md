# 当前持续任务

完整复现1707原客户端，交付长期可用的猎人MM网页客户端。总目标仍未完成，不报整体百分比。范围见FEATURES，公共约定见CONTRACTS，进展历史见PROGRESS；本次压缩前状态完整保存于tasks/T304-315-current-history.md。

## 当前代码与操作权

- 主库 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`，无remote/适用AGENTS。最新已提交3fec7bd（T315主库Chrome验收）、33f9960（T307原资源及T311模型审查）、33efd2a（T307实现）、185d7fd（失败重登/关闭桥接）、cb128af（T308/T309工具）。未提交文件必须以Git事实核对，不覆盖。
- T314三个代码/测试/任务文件已暂存，源自隔离f6334a8；var日志留本机并排除Git。root45项/1.488秒与128历史blobs通过，T316独审已主审、19纯unit+1历史assets通过，尚未用于真实登录。
- root持唯一实服/SQL/console/进程/共享cache操作权；未给任何agent实际角色操作权。不得重跑T186创建、T193首次入图、T248首领奖励、T292空槽移动、T304交换、T312关闭。
- 当前自有网关PID5061/父5054/session76513，cwd主库；loaded ccb2f2c21d13cdfa33b93c6b254b965837dad84b（64 gateway文件）。旧PID83716/session46143已正常退出130，五端口证实释放后启动。主库静态renderer已更新；不能混淆运行进程与工作树commit。
- 最新root只读复核见evidence/t308-pet-pocket-swap-reentry-live-02/after-closed.json：offline28/retry0/worldnull/selectionnull，close27 complete ordered roles login+manager+zone；原reward operation未变。进程/cwd及18800归属已核，四SSH回环端口属于自有5059。没有游戏或console会话。
- 入口 http://127.0.0.1:18800 ，启动 `LRMM_PYTHON=.venv/bin/python sh scripts/start.sh`。配置和缓存可用，仅回环服务；不能停未知进程或争抢端口。

## 当前角色与重要资产

- 专用uid1/slot1/type0/name1707120701，hero serial7716319698333339649。最后实际游戏观察T304after：057/(107,108)、level1、HP16/16、gold0、称号1，无active宠。
- 12物品：槽0=8326×1(duration10800)，1=8593×99，2=8115×10，3..6=5904..5907各1，7/8=5908各1，9/10=5909各1，11=5910×1。
- 六宠storage1/variant1/equipment_slots0，槽1/2/3=208 lv16 sex1，4=327 lv38 sex1，5=278 lv35 sex1，19=341 lv38 sex0。variant1不等于零HP；实际交换两宠HP为136/136和689/689。hash/generation不是永久身份。
- T304唯一19↔3已正常确认，两67/双方118非地址字节与其余资产全等；取消预览零POST。正常offline20/close19。工具367c3fd、loaded f002；报告evidence/t304-pet-pocket-swap-live-01/report.json，SHA6fdb8336bbe6da8dd87629c325b28dfc5412800f03f6eb80a645517f45fa2cf1。不得反向恢复凑重复证据。
- 最新实际SQL为T310-01：hero1/item12/pet6/quest0/skill0；内部serial7716366045677772801已order3，7716366045677772804已order19，其余选定字段与交换前T300严格一致。九SELECT/20离线采样、console正常退出，仅partial_field_observation，不是原子/崩溃持久性。报告evidence/t310-pet-pocket-swap-save-01.json，SHA5e02ab1f23900ff0c4c782bb3237f63215f9fb5a41dd9dfdeb0aeadf55e9e991；旧T300证据保留。
- 原T248 operation UUID b3162d4e-a9ee-4fa7-85f2-18b4a65e124f、SHA704a1dcb3dedcc3f9d47034fef8627876ead173c0ee0e9b37cf7bd27a0cfdb43，必须永久保持，不重复领取。
- 旧arlen1707未操作：历史T175为111/(176,116)、gold4172224835、8宠31items；806槽17×1未用未卖、3704槽18×986、6162槽5×1、107槽6×3、170槽10×1。旧SQL最新T128，资产SHA58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4。
- 用户延迟的806×1/100GP授权已在T099使用、T115独审，禁止重复购买。

## 失败证据与恢复约束

- T308-01仅login失败：首管理服auth0/LoginRejected，自动retry至22/23/24选角；后两次等待90秒超时。没有select/Zone/任何游戏动作，不算交换后重登通过。原报告evidence/t308-pet-pocket-swap-reentry-live-01/report.json，SHA2fcbacb9a8501b2fa2188c22fa07de279fcff067c03330594b3dfaa110df8776。
- T312唯一cancel(epoch24/selection7)实际成功offline25/close24；旧validator错误要求retry0，原报告保留failed，SHA8faf63db14a69e25b7340351a9b68297a62537341cd91f8845bea39fa869dfd7。零POST独立关闭观察SHA1d5e0113a1cf304c622fe14d9ffe97ef9893402733f491821cd50d69ca32d685。文件见evidence/t312-retry-lobby-close。
- retry是累计值，Standalone仅构造时初始化；不能改state或抹retry骗过旧门禁。T314新入口必须明确fresh-after-retry-close+root新自有进程声明、三固定报告/128历史blobs、实际GET epoch>25/retry0/closeNone/零Zone和原journal watermark；不硬写26。成功仅login/select/logout三POST。
- 新清理只限本次login后、尚未捕获selection/Zone/资产的有限retry链；完整两角色/包白名单/config后重核，一次identity-bound cancel，未知不重发。失败不能变成功；原normal门禁不放宽。

## 本批已主验收与边界

- T307原loader初始action上限投影已集成：五图025/055/056/061/062共70固定对象，68引用原有效像素，2个056 ob016对象533/534保留frame7/尺寸查询frame5而无像素；不补帧、不宽泛skip。37源稳定，四原正式地图8输出不变。root94unit、5assets/50.139秒、70对象420Node绘制通过，证据evidence/t307-root-verification。
- T315主库root01 Chrome159.0.8154.58独立复跑退出0：53正常world场景覆盖70目标实际派发，68atlas原RGBA、33普通像素case+15全canvas no-write、66响应、109输入/9源码稳定，4截图已目视。报告evidence/t315-map-initial-reference-root01/report.json，SHAad1f88bef1687df4ed737c2e795d9b2770478929715903150efb02d9a65975c1。
- 五张图仅var/t307/preview，未加入正式MAPS、不覆盖web缓存；没有Windows或实服入图验收。其余tail/secondary、ob362等缺口仍保留。
- T309纯交换SQL比较模型root20项/8.338秒，T311独立8项root0.727秒通过；347实际selected列值+20传输marker/name单元，只两内部serial的order允许互换。所有新SQL/会话向量都是合成，不能写成存档通过。
- 最近默认var/t307-312-integrated-default-01.log：2555 Python/62.544秒OK与全部配置JS输出至末项，无资源跳过；不含随后T314/T316/T317。T307实际world专项单独执行，不冒称默认包含。
- 历史已主验收T292空槽移动→T296被动重登→T300选定SQL、T297/T303 ob138有限投影/浏览器、T286 marked绘制，详见PROGRESS及对应evidence。不得冒充当前代码的新实测。

## 活跃任务与下一步

- T314实现已交付停写，隔离worktree保留；root与T316独立审查完后冻结代码，再协调停止唯一已证实自有离线进程、确认端口释放，启动并记录新loaded commit/PID/实际epoch，然后一次被动重登。不得直接重跑旧offline20参数。
- T316仅主库新独立单测、任务记录、var/t316，审查fresh/清理门禁；无实服权限。
- T310仅自身SQL driver/unit/task与var/t310，正在准备fresh桥接适配；成功T308 pin仍None，默认拒绝。必须等真实成功重登报告及新进程/原operation桥接，才能冻结九SELECT计划；不伪造Zone1、旧journal连续SHA或loaded来源。
- T317仅新XMP tail研究工具/unit/fixture/task/var，复用T085/T281；有限确认176的矩形与客户端消费路径、按需全228分类，不改生产或注册MAPS。
- root维护公共接口、文档、集成/回归与真实操作。T315已交付停写。新agent任务边界/文件归属见各自tasks。
- D09复活精确FPU/舍入尚未闭合，T266只读tax100不等于可报价或9F；召回/召唤、技能/经济/任务/多人/全部资源与长期兼容仍在完整目标内，不以阻塞排除。

## 授权边界

本地开发、解析、离线测试和普通移动/切图/战斗/拾取、自有连接恢复已授权。不得删重置角色/存档、消费重要或不明价值资产、改DB/规则/概率、GM、共享中断、无关玩家交互、付费或对外发布。凭据仅既有helper内存使用，不进stdout/argv/报告/截图；不重读T102旧system.dat。任何子任务交付均待主验收，未验证项继续保留。

## 最新实际T308-02（优先于上方准备状态）

冻结工具/loaded均ccb2f2c21d13cdfa33b93c6b254b965837dad84b；新进程实际fresh offline26/closeNone/Zone0，独立fresh-before真实watermark归档；仅login/select/logout三POST，online27，正常offline28/close27/retry0。全部六宠120B与T304after、其他资产严格一致，仅三个会话字段归一，原receipt/operation不变。root298源/129当前Git blobs/64loaded/54实际静态body与比较器重新复核通过。报告evidence/t308-pet-pocket-swap-reentry-live-02/report.json SHA2b4f27217198bd70da49a48ce7820a6bb0624fa95c5a45bd5b74ac5b3f1a6def。原01失败保留；本次不证明原auth0根因解决。交换后SQL仍待，T310正在钉真实新报告，不重复重登或交换。

T310实际成功pins已冻结、root31unit/5.646秒通过；T318独立历史/fresh/执行流程审查无阻断，尚待当前提交后的无mock来源门禁及唯一九SELECT。T319继续独立EE区域更新与176配置研究，无实服权。

## 最新实际T310-01与接续

工具4ef010c71daf4264850aa00f93e6aaa5bb01768d、loaded仍ccb2f2c；2026-12-07T05:22:12.728348–05:22:43.475175UTC完成九SELECT。root无mock320源/151Git blobs门禁先通过，实际结果source start/end逐项重核，20离线28/close27样本一致，唯一两处order交换，计数1/12/6/0/0不变，console正常退出。报告SHA5e02ab1f…e991，evidence/t310-pet-pocket-swap-save-01.json；after-closed与freeze另归档。实际操作权已释放，无需重复重登/交换/SQL。T318独审已停写。下一优先T319区域更新证据主审与有限生产实现，随后本批默认回归；完整客户端仍未完成。

## 本批闭合与下一实现基线

最新实服/SQL均已正常关闭，网关PID5061/session76513保持offline28/retry0/close27，loaded ccb2f2c。本批默认2636 Python/64.937秒+全部配置JS退出0，无资源跳过，日志var/t307-319-integrated-default-01.log。T317/T319研究已root原源独立复验；EE生产接线仍未实现。下一批：纯区域计数/属性引擎与严格EE解码落地；并行调查NPC/第二计数和原54反应，之后root协调会话投影/完整地图资源/前端契约。不得等待EE才发69，不把空表无包当已确认空。完整客户端仍未完成。

## 活跃T320–322（当前归属）

- T320主库仅新碰撞/反应研究工具、fixture、unit、任务及var/t320，核NPC与EE共享计数及54构造/发送区别。新发现T319“EE后发送54 00”过度：原handler仅构造并call451910，真实发送待核；没有实现任何54自动发包。
- T321独立worktree /Users/jun/.codex/worktrees/t321-map-region-core/lrmm-web，branchcodex/t321-map-region-core，基线6b0f2e1，已附chat；仅纯gateway/map_regions新模块/unit/任务，原语义计数与属性，不接导航/NPC/会话/54，var不入Git。
- T322独立worktree /Users/jun/.codex/worktrees/t322-map176-regions/lrmm-web，branchcodex/t322-map176-regions，基线6b0f2e1，已附chat；仅固定176有序region/静态标签元数据构建，独立output，不注册MAPS或覆盖缓存。
- 所有子agent无实服/SQL/进程权限。root已完成且释放T308-02/T310-01真实操作，当前offline28/close27与专用资产以上述归档为准。
