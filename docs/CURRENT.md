# 当前持续任务

完整复现1707原客户端，交付长期可用的猎人MM网页客户端。总目标未完成，不报整体百分比。范围FEATURES，公共契约CONTRACTS，历史PROGRESS；此前完整状态保存在tasks/T307-319-current-history.md及T304-315-current-history.md。

## 代码、运行与单一操作权

- 主库 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`，无remote/适用AGENTS。最新fb4a880（固定只读地区配置工具）/c4c7ea6（唯一卷轴实服工具/清理约定）/60693f5（普通卷轴完整接线、独审修复及Chrome离线证据）/b93f9b8（低级刷怪只读工具备用，未执行）/368cca2（费用常显及真实报价证据）/14d8c5d（当前报价实服工具）/14cd121（有界三等级价格）/e14ba35（原数学实际证据）/0730f11（探针诊断修复）/dc3407b（实际Chrome工具）/6610de9（修复独审）/2bec2df（多标签收据恢复）/dc1930f（复活付款适配）/c25ca0b（复活正常UI）/0de921d（运行冻结）/86d8f65（复活纯确认）/1528e93（有界税阶段模型）/45c3033（正常游玩交付）；f18b30a（实服冻结）、a6b3981（T331审查）、61b1958（网页通行投影）、cd7f916（网关区域状态）、5b56277（正常构建与缓存）、d5666af（四图独审）、c291836（NPC调用表）、82bff80（统一计数原语）、2a566bc（跨模块审查）、59c6ecd（四图区域导出）、714887f（176可选区域导出）、e741257（共享碰撞证据/EE更正）、569c3ee（纯区域主计数引擎）、6b0f2e1（EE研究契约）、19ab720（实际交换SQL归档）、4ef010c（SQL工具冻结）、f571f87（尾部研究）、55f639e（实际重登归档）、ccb2f2c（恢复工具）、3fec7bd（五图Chrome验收）。未提交以Git当前事实为准，不覆盖。
- 自有网关PID43715/父43709/session39789，cwd主库，loaded60693f5b7ae298b5ba7170d01f8ecdd17bde1dce；70个gateway Python文件与该提交已核。仅回环 http://127.0.0.1:18800 。旧38181/38175在新GET核offline34/retry0/close33完整后正常SIGTERM退出（session12646 exit143），五端口释放才启动新进程。当前运行证明var/t354-loaded-runtime.json。
- 最新实际状态：新进程fresh offline34/retry0/connectedfalse/readyfalse/worldnull、last_close=null、zone_connections0，新scroll operation=null/history=[]。没有登录游戏或使用卷轴。旧进程T345正常结束offline34/close33与本fresh34必须区分，下次操作前新GET。原运行事实var/t345-loaded-runtime.json与var/t354-old-gateway-before-stop.json保留。
- root持唯一实服/SQL/console/进程/共享cache操作权，目前实际操作已结束。所有agent只有各自文件及离线权限。不得重跑T186创建、T193首次入图、T248奖励、T292空槽移动、T304交换、T312取消，或重复已完成T308-02/T310正常观察凑证据。
- 启动 `LRMM_PYTHON=.venv/bin/python sh scripts/start.sh`；配置/缓存可用，服务仅回环，不依赖Windows原客户端运行。不能停止未知进程或争抢端口。

## 最近角色和资产证据

- 专用uid1/slot1/type0/name1707120701，hero serial7716319698333339649。最近实际游戏观察T345 epoch33：057/(107,108)，level1，HP16/16，gold0，称号1，无active宠。T345内四步完整公共资产与原reward一致，槽位保持T304交换后的布局。
- 背包12项：槽0=8326×1(duration10800)，1=8593×99，2=8115×10，3..6=5904..5907各1，7/8=5908各1，9/10=5909各1，11=5910×1。
- 六宠storage1/variant1/equipment_slots0：槽1/2/3=208 lv16 sex1，4=327 lv38 sex1，5=278 lv35 sex1，19=341 lv38 sex0。variant1不等于零HP；交换两宠实际HP136/136及689/689。hash/generation不是永久身份。
- 原T248 operation UUID `b3162d4e-a9ee-4fa7-85f2-18b4a65e124f`，SHA `704a1dcb3dedcc3f9d47034fef8627876ead173c0ee0e9b37cf7bd27a0cfdb43`，永久墓碑保留，不再次领取。
- T304唯一19↔3已实际确认：两67/两宠118非地址字节及其余资产全等，正常offline20/close19。报告evidence/t304-pet-pocket-swap-live-01/report.json，SHA6fdb8336bbe6da8dd87629c325b28dfc5412800f03f6eb80a645517f45fa2cf1。不得反向恢复重做。
- T308-02实际fresh26→online27→offline28/close27/retry0，只login/select/logout三POST；六宠120B及所有资产/原receipt一致。工具/loaded ccb2f2c，root298源/129Git blobs/64loaded/54响应复验。报告evidence/t308-pet-pocket-swap-reentry-live-02/report.json，SHA2b4f27217198bd70da49a48ce7820a6bb0624fa95c5a45bd5b74ac5b3f1a6def；fresh-boot SHA933755c5afcaf8db65c767aef55da6a4c1935c4d8fc8e6d0b2a926e39e582249。
- 最新SQL为T310-01：2026-12-07T05:22:12.728348–05:22:43.475175UTC，工具4ef010c/loaded ccb2f2c，九SELECT/20离线样本，console正常退出。内部serial7716366045677772801 order19→3、7716366045677772804 order3→19，其余选定字段与T300严格一致；counts hero1/item12/pet6/quest0/skill0。root320源/151Git blobs及实际结果重新核对。报告evidence/t310-pet-pocket-swap-save-01.json，SHA5e02ab1f23900ff0c4c782bb3237f63215f9fb5a41dd9dfdeb0aeadf55e9e991。仅partial_field_observation，不证明原子、未选列或崩溃耐久。
- 旧arlen1707未操作：历史T175111/(176,116)，gold4172224835，8宠31items；806槽17×1未用未卖、3704槽18×986、6162槽5×1、107槽6×3、170槽10×1；旧SQL最新T128，资产SHA58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4。用户延迟806×1/100GP授权已T099执行/T115独审，禁止重复购买。

## 失败与恢复证据必须保留

- T308-01仅login失败，首manager auth0/LoginRejected后retry到22/23/24选择窗口，后续90秒等待超时；没有select/Zone/游戏操作。报告SHA2fcbacb9a8501b2fa2188c22fa07de279fcff067c03330594b3dfaa110df8776。
- T312唯一cancel(epoch24/selection7)实际成功offline25/close24，旧validator误要求retry0导致原报告failed，SHA8faf63db14a69e25b7340351a9b68297a62537341cd91f8845bea39fa869dfd7；独立零POST关闭报告SHA1d5e0113a1cf304c622fe14d9ffe97ef9893402733f491821cd50d69ca32d685。evidence/t312-retry-lobby-close。禁止重跑取消。
- retry为累计值，只在新Standalone构造清零；T314显式fresh-after-retry-close入口核三固定报告/128历史blobs、root新进程来源、实际空GET和原journal watermark，不造旧close/Zone1。成功T308-02不证明auth0根因解决；旧T155已有异步窗口研究，不接受0、不加猜测sleep、不重放一次性键。

## 已验本批与范围边界

- T307五图025/055/056/061/062固定70对象：68原有效像素、2个056 ob016对象533/534 frame7无写入但保留frame5尺寸查询。root94unit、5assets/50.139秒、70对象420Node绘制通过；37源稳定、旧四图8输出不变，evidence/t307-root-verification。默认strict与正式MAPS未扩。
- T315主库Chrome159.0.8154.58实际离线53正常world场景/70目标派发、68atlas像素/33普通case+15全canvas no-write、66响应、109输入/9源码稳定，4图目视。evidence/t315-map-initial-reference-root01/report.json SHAad1f88bef1687df4ed737c2e795d9b2770478929715903150efb02d9a65975c1。五图仅var/t307/preview，无Windows或实服入图验收。
- T317原尾部研究：176=41有序矩形+背景0、412B精确EOF；全228：187精确、40opaque、070非布尔值2，全部2496矩形。root16unit及原源全扫同SHA，evidence/t317-root-original.json。原loader背景==1候选77图，不等同secondary。
- T319：EE=mode:u8/count:u16/4B records；post69才发初始mode0，空表不发，不能加pre69 REQUIRED。176 SCT第六字段static_label0。计数回绕、减0、同label重叠重复、op1清0不恢复、signed16静态101..32767均有原字节。root5源/26窗/4常量复验，evidence/t319-root-original.json。
- T320主审通过：EE handler局部54 00实际未入发送队列，T319错误文字已更正；NPC与EE共primary，次计数受switch控制但关闭不清残留。root18unit及4原源36新窗/3常量/20复用窗通过，evidence/t320-root-original.json。T321已集成569c3ee，root29unit/最大输入通过；两者均不是完整生产碰撞验收。
- 最近完整默认 `sh scripts/test.sh` 已退出0：2846 Python/75.039秒+全部配置JS，无资源跳过，var/t337-integrated-default-01.log（T341收据恢复补丁前）；该补丁另30会话tests/19支付UI组/10查询组通过。T332展示层追加局部shell/技能Node及T334实际Chrome，未重复未改后端。相关纯模型/工具已独审，T310无mock当前冻结已实际通过。

## 当前推进重心（用户侧聊追加指示）

收束区域研究，优先完成现有四图接入、正常移动反馈和刷新/重连恢复。后续任务以可操作入口、服务器权威结果和相关异常闭环组织；已有可靠原证据复用，仅具体未知阻碍可玩闭环才继续深挖。减少低风险重复核验，经济/随机/恢复必要验证与资产保护保持。T328网关区域投影与T329前端导航已由root集成，T330真实移动与恢复已验；T332–334正常游玩入口亦已验，继续按可玩闭环推进。不重启已完成的奖励/购买/宠物交换/SQL验证。

## 活跃任务、归属和下一步

- T320–329与T331已交付、顺序集成并主审，agent均停写。旧归属/历史见tasks/T330-current-before-acceptance.md，不作为当前活跃任务。
- T330已主验并归档evidence/t330-map-collision-live-01；正常移动057/(107,108)→(108,108)→返回、受阻反馈、刷新及一次恢复通过。实际17条6A、零EE，不宣称EE实测。root108源/55响应/五步资产与最终离线复核通过。默认2765Python及全部JS、Chrome离线证据复用，无重复跑旧资产实验。
- T332已集成26806ce，T333独审已集成，T334实际Chrome主验通过。六面板/技能I/输入焦点/桌面首屏与390px布局/实际画布点击均过；evidence/t334-play-shell-offline。两agent均停写。T334验收时网关Python仍loaded f18b30a、静态网页已更新，不把不同代码混作T330实测。
- T335税阶段已集成1528e93并主审8tests/归档分类；原i386探针已集成e148f34并主审6tests/离线构建；实际结果见T338：独立worktree t335-revive-fee-library/base45c3033，复用T277实际库符号结论，闭合税阶段CW敏感性并准备固定原i386数学探针；只原库读取/自身工具测试记录，无live权。
- T336已集成86d8f65并root主审/25tests通过，agent停写。pet_revive_intent纯模型严格完整当前源/服务前像、可信fee/gold、BE→A4双证与冲突/未确认；API/UI尚未接，费用未证不能发9F。
- T338已集成18f5b23/f56f478并root主审13tests，agent停写；固定探针/资源限制/清理与退出记录已准备。06:52:53UTC独立现场核验仍自有PID28996/offline32/retry1/close31，65个loaded源一致。root已执行T338-01并保留失败；修复0730f11经14tests后T338-02实际成功，786432记录/36样本检查通过，清理退出及前后offline32确认。报告evidence/t338-revive-math-probe-02.json，SHA32230f31c96b8b537b3b67a5d86d290290600d1b99993f095b6175ebf2024f69。不是实际9F收费。
- T339已交付并集成c25ca0b：worktree t339-revive-ui/basee148f34，仅pet-revive-ui/index复活窗口内部/自身JS测试任务；按可信quotes与实际operation接正常预览/取消/确认，禁止本地算价和实服。
- T340已交付并集成dc1930f：worktree t340-revive-session/basee148f34，仅新payment mixin、现revive session/standalone必要接线和专属测试；root维护web live-connection白名单/公共合同与可信价格provider。费用未证时provider不得正报价，所有子任务均无live权。
- T344已交付普通击杀直接GP机制与低级目标缺口，未实操；T345显式当前quotes工具已交付并root58tests通过。两agent已停写，T345已实际通过：一次9B/9C税100，六宠1024/7247/8901GP且全余额不足，零9F/消费；evidence/t345-revive-quotes-live-01。T346修复费用藏在禁用select的显示问题，root实际Chrome离线11场景通过，未重跑实服查询。T347固定只读工具已交付/root6tests通过，当前保留备用、未执行。root发现专用奖励槽2的8115×10名为“宠物复活卷轴”；T348仅确认其原目标/请求/消耗/响应规则，独占新task和必要research tool/unit，禁止实操。优先推进原物品复活→召唤入口，NPC正价/完整等级仍保留待验。
- root负责T337复活集成/原价与服务器结果契约、已更新自有网关，真实报价/不可支付UI已验，T348已确认8115适用当前variant1口袋宠物，下一步完成正常卷轴界面及双证验收；未发任何收费请求；T338-01为自有独立数学进程，未访问游戏服务进程或数据库。专用角色gold0/六variant1是T345最新实际观察，禁止绕过复活/改库或处置不明资产筹资。区域研究收束，已验闭环不重复。
- T341独审及P2修复复核均通过（b8cff3d/6610de9），T342实际Chrome最终03已主审，10场景/7图/58源稳定，报告SHA5f450c25fcb8d6920c12536b0e9a2e80b58a0b067375dd9dec8ecf7e8213282c；两agent停写。root251相关Python/3.754秒、19支付UI组/10查询组通过。T338已结束。T343有界三等级provider已集成14cd121并接Standalone，root64相关tests通过；只16/35/38可报价，其他None。费用依当前9C税率，当前新网关已实际查询报价并正常退出，尚未实际收费。
- T348原8115路径已确认并root核4源/14机器码窗；T349纯确认、T350正常UI、T351会话已交付/root接Standalone与网页，已60693f5提交，以Git实际改动为准。root34卷轴Python+18JS组通过；T351追加owner6E后22会话和既有相关共122用例通过。未发任何C3/未用卷轴。T352 agent只审查/new任务文档，T353只新离线Chrome工具/报告，T354只新单次实服工具及离线tests，全部无实服权限；公共文件root独占，T353已完成，web冻结解除。完整默认2903Python/76.556秒及全部JS已通过，无资源跳过；后续paint/CSS用19卷轴UI/21支付UI/shell与Chrome05九场景覆盖。T352唯一P2已修/独立复核；T353 root已核59源/6图，evidence/t353-revive-scroll-browser，01–04失败保留。T355已确认原地区模式决定召唤等级差15或5，当前两进程磁盘模式已证korea，hero1/pet16满足对应等级差；实际召唤仍待；T356固定只读工具已fb4a880冻结并root19tests主验；root实际08:02:42–46UTC成功读两个固定进程（映像SHA一致）cwd zones-a/zones-b的zs.cfg，均korea/规则差15，console正常退出、前后fresh offline34不变；evidence/t356-summon-locale-01.json，SHA83b871d6af894b128636e4e88ad8df0b84325f11863f6efb316da390fb269961。仅磁盘配置，不宣称实际全局内存或召唤通过，T357独审T354真实工具。T354单次工具已交付/17离线tests过，T357发现异常清理漏最终观测已修并独立复核，未执行；用户已明确允许本次1张，并授权后续测试服任意虚拟资产使用无需逐次审批，不复用旧806授权。
- root唯一实服/进程/共享cache权，当前无在线角色。D09精确复活费用、召唤收回真实管理、技能、经济、任务、多人、全图/视觉/长时兼容均仍在总目标。

## 授权边界

本地开发/解析/离线测试与普通移动、切图、战斗、拾取、自有连接恢复已授权。用户后续明确授权测试服任意虚拟资产使用（包括原重要/价值不明物品）无需逐次审批；原删重置角色/存档、DB写入/规则概率修改/GM、共享中断、无关玩家交互、现实付费及对外发布边界不扩张。凭据只用既有helper内存，不进stdout/argv/报告/截图；不重读T102旧system.dat。所有子任务仅待主验收，整体持续任务保持未完成。

## 每里程碑清理约定

用户明确要求每个里程碑验收后整理任务分支/worktree，规则见CONTRACTS末节。T358仅只读审计31个旧任务工作树，root归档与清理；当前活跃agent均主库有明确文件归属，不占用旧worktree。保留main、codex/1707-complete-client及任何活跃/待验/未集/用户成果；cherry-pick按patch等价或实际集成记录核验，var必要产物先归档。当前尚未删除工作树或分支，等待审计结果。

用户最新授权（本聊天明确答复）：允许本次8115×1（10→9），并且“后面所有虚拟资产的使用都不用请求审批，测试服的任意资产都可以使用”。后续资产测试按规则自主推进，不再因虚拟资产价值重复询问。当前root占用专用1707120701、网关43715/session39789，拟执行T354一次C3/正常刷新/退出；开始前先GET核fresh34，其他agent无操作权，worktree删除延后到正常离线。
