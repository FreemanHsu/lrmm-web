# 当前持续任务

完整复现1707原客户端，交付长期可用的猎人MM网页客户端。总目标未完成，不报整体百分比。范围FEATURES，公共契约CONTRACTS，历史PROGRESS；此前完整状态保存在tasks/T307-319-current-history.md及T304-315-current-history.md。

## 代码、运行与单一操作权

- 主库 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`，无remote/适用AGENTS。最新a6b3981（T331审查）、61b1958（网页通行投影）、cd7f916（网关区域状态）、5b56277（正常构建与缓存）、d5666af（四图独审）、c291836（NPC调用表）、82bff80（统一计数原语）、2a566bc（跨模块审查）、59c6ecd（四图区域导出）、714887f（176可选区域导出）、e741257（共享碰撞证据/EE更正）、569c3ee（纯区域主计数引擎）、6b0f2e1（EE研究契约）、19ab720（实际交换SQL归档）、4ef010c（SQL工具冻结）、f571f87（尾部研究）、55f639e（实际重登归档）、ccb2f2c（恢复工具）、3fec7bd（五图Chrome验收）。未提交以Git当前事实为准，不覆盖。
- 自有网关PID5061/父5054/session76513，cwd主库，loaded `ccb2f2c21d13cdfa33b93c6b254b965837dad84b`/64 gateway文件。SSH回环四端口PID5059；入口 http://127.0.0.1:18800 。旧PID83716/session46143已正常退出130、五端口释放后才新启动。
- 最新实际状态：offline28/retry0/connectedfalse/readyfalse/worldnull，close27 complete ordered roles login+manager+zone。T308-02正常退出及T310前后20次采样/额外root GET均一致，evidence/t310-after-closed-01.json。无游戏或console会话；下次操作前重新GET，不把此坐标/epoch当永远有效。
- root持唯一实服/SQL/console/进程/共享cache操作权，目前实际操作已结束。所有agent只有各自文件及离线权限。不得重跑T186创建、T193首次入图、T248奖励、T292空槽移动、T304交换、T312取消，或重复已完成T308-02/T310正常观察凑证据。
- 启动 `LRMM_PYTHON=.venv/bin/python sh scripts/start.sh`；配置/缓存可用，服务仅回环，不依赖Windows原客户端运行。不能停止未知进程或争抢端口。

## 最近角色和资产证据

- 专用uid1/slot1/type0/name1707120701，hero serial7716319698333339649。最近实际游戏观察T308-02 epoch27：057/(107,108)，level1，HP16/16，gold0，称号1，无active宠。资产与T304交换后完全一致。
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
- 本批最新默认 `sh scripts/test.sh` 已退出0：2691 Python/70.421秒+全部配置JS，无资源跳过，var/t320-322-integrated-default-01.log。覆盖T320–322；不含后续T323–326。相关纯模型/工具已独审，T310无mock当前冻结已实际通过。

## 当前推进重心（用户侧聊追加指示）

收束区域研究，优先完成现有四图接入、正常移动反馈和刷新/重连恢复。后续任务以可操作入口、服务器权威结果和相关异常闭环组织；已有可靠原证据复用，仅具体未知阻碍可玩闭环才继续深挖。减少低风险重复核验，经济/随机/恢复必要验证与资产保护保持。当前T323–327收尾后直接T328网关区域投影与T329前端导航接线，由root统一集成/正常实服移动及恢复验收。不重启已完成的奖励/购买/宠物交换/SQL验证。

## 活跃任务、归属和下一步

- T320已主审归档，agent停写；纯原机制研究，无实服操作。
- T321已集成并主审，agent停写。worktree `/Users/jun/.codex/worktrees/t321-map-region-core/lrmm-web`，branch `codex/t321-map-region-core`，基线6b0f2e1，已附chat。仅新gateway/map_regions纯模块/unit/任务；严格EE解析/frozen结构，RegionGrid主计数/channel0/attrs，无flags/nav/NPC/会话/54。同body不同事件各作用，输入不可变、拒绝原子、MAX_FRAME5598；已批准按label逐格访问次数优化但跨record保持顺序。var不可入Git。
- T322已集成714887f（子8a1fe01），root55相关unit/0.861秒及3原资源assets/13.011秒通过；176原41矩形/label0，原171源不变，四图20产物与已核baseline字节一致，evidence/t322-root-verification。可选profile默认关，未注册176/未改cache/未接实服。
- T323已集成82bff80并主审21unit，agent停写。worktree `/Users/jun/.codex/worktrees/t323-native-counter-primitives/lrmm-web`，branch codex/t323-native-counter-primitives，基线714887f，已附chat。只统一共享primary/NPC与已证channel0次计数纯原语、新unit/任务；先提API合同，root确认后实现。禁会话/UI/资源cache/任何live。
- T324已集成c291836并主审23unit及原源核验，agent停写。worktree `/Users/jun/.codex/worktrees/t324-npc-placement-events/lrmm-web`，branch codex/t324-npc-placement-events，基线714887f，已附chat。只新NPC消息→原placement调用映射研究工具/fixture/unit/任务，完整6A/6B/6C/78及替换/移动/移除边界，原源只读。
- T325已集成2a566bc并主审4assets，agent停写。worktree `/Users/jun/.codex/worktrees/t325-region-integration-review/lrmm-web`，branch codex/t325-region-integration-review，基线714887f，已附chat。独立审查T321/T322并做原176→RegionGrid集成assets；只新审查测试/任务、自身var，不改生产。
- T326 root独占主库tools/build_world.py、map_region_assets.py、新map_registered_regions模块/manifest、unit/assets/fixture/task及var/t326；把当前四图原区域表接入显式可选profile，057的108B opaque尾保留，不改变默认cache/注册项。62相关unit/四图原源1assets与旧176三assets通过，167原源/默认四图20产物不变，057 opaque108保留。evidence/t326-root-verification；独立审查待。
- T327已集成d5666af并主审：独立6unit/1定向assets与55原源核验通过，复用现有完整构建证据。
- T328已集成cd7f916，主审/默认回归通过，agent停写。工作树 `/Users/jun/.codex/worktrees/t328-map-collision-session/lrmm-web`、branch codex/t328-map-collision-session、基线8242af9；独占gateway standalone/entry/map_collision/必要移动guard与专属unit/task。实现当前四图真实计数投影/导航、entry/rx与移动revision隔离，无live权。
- T329已集成61b1958，主审/Chrome离线通过，agent停写。工作树 `/Users/jun/.codex/worktrees/t329-map-collision-ui/lrmm-web`、branch codex/t329-map-collision-ui、基线8242af9；独占web导航/live/world及辅助/index、新JS/browser/task。正常移动反馈、全投影替换、刷新/hydrate竞态；无live权。
- T330 root独占build_preview/build_playable_maps、正常README/assets-manifest、必要旧NPC synthetic样本修正、实服验收工具/任务与共享cache。四图12文字缓存已安装，8atlas不变；默认2765 Python/74.731秒+全部JS通过、Chrome离线通过。T331审查及harness修正完成；尚未加载新网关/实服测试。将关闭自有PID5061/session76513、核端口后启动冻结源；当前最新现场仍旧ccb2/offline28/retry0。
- root维护公共契约、审查/顺序集成、相关回归和真实操作。接受子任务前核原证据与代码；下一步将资源输入和区域引擎接入严格entry会话状态，再实现前端当前投影替换，原NPC计数及完整碰撞必须先闭合，不只解析原包就宣称地图支持。
- D09复活精确FPU/舍入尚未闭合，T266只读tax100不等于精确报价或9F；召唤收回实服、技能、经济、任务、多人、全图/视觉/长时兼容等仍在总目标，不因受阻移除。历史已验切片见FEATURES/PROGRESS及evidence，不冒充当前重新实测。

## 授权边界

本地开发/解析/离线测试与普通移动、切图、战斗、拾取、自有连接恢复已授权。不得删重置角色/存档、消费重要或不明价值资产、DB写入/规则概率修改/GM、共享中断、无关玩家交互、付费或对外发布。凭据只用既有helper内存，不进stdout/argv/报告/截图；不重读T102旧system.dat。所有子任务仅待主验收，整体持续任务保持未完成。
