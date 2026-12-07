# 当前持续任务

完整复现1707原客户端，交付长期可用的猎人MM网页客户端；整体未完成，不报百分比。PROGRESS为历史入口，FEATURES为范围矩阵，CONTRACTS为公共接口。旧CURRENT保留tasks/T254-260-current-history.md及T264-279-current-history.md。

## 当前代码与运行
- 主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client，无remote/适用AGENTS；最新事实以git为准，不覆盖未提交改动。
- 已集成T275零至三开放装备槽e3452d0、T270纯收回确认2bb748b、T276移动ACK后UI通知及T279新启动验收76043f3；T277有限数学符号研究ee343c7。收回API已集成82572cd，正式UI仍待。
- 自有网关PID54500/父54494/session46490，cwd主库，回环127.0.0.1:18800，加载3041bb8fa927e84d8a9a4b8fd8fdd681b5a4ab6a。磁盘gateway已有变更，必须正常更新自有离线进程后再做新实服，不能称新代码已加载。自有start.sh管理自己的SSH转发，禁止抢未知端口/停止未知进程。
- 最新原始GET 2026-12-07T02:45:32.849529UTC：offline10/retry0/connectedfalse/readyfalse/worldnull，close9 complete、roles login+manager+zone。T274实际02:46:45前后helper离线投影仍10/9，console正常退出。helper投影不含world，不能替代前述原始GET。
- 入口http://127.0.0.1:18800；启动LRMM_PYTHON=.venv/bin/python sh scripts/start.sh。配置/缓存可用，不公开服务、不依赖Windows客户端运行。

## 单一操作权与资产
- root持唯一操作权，专用uid1/slot1/type0/name1707120701；当前无活动游戏或console操作。目的为更新自有网关后一次正常UI的NPC28只读查询/关闭/下线，禁止9F或任何消费；其余agent无实服、SQL、console、进程或共享缓存权限。
- 新角创建T186/首次入图T193已完成，永久禁止重跑创建/首次入图。serial7716319698333339649。
- T248唯一首领383奖励已到账，原failed仅工具误判关闭；永久禁止重跑领取。request_id b3162d4e-a9ee-4fa7-85f2-18b4a65e124f，耐久墓碑保留。
- 最近T266-02实际入图epoch9，057；三段正常move最后权威cell(105,108)/target(107,108)，静态player.cell仍旧值不作当前移动坐标。已正常关闭；尚无移动后SQL。gold0、level1、HP16/16、称号1；12物品/6宠与此次初始及T251一致，未复活/召唤/使用/装备/转移。
- 背包0=8326×1(duration10800)，1=8593×99，2=8115×10，3..6=5904..5907各1，7/8=5908各1，9/10=5909各1，11=5910×1。六宠storage1/variant1/equipment_slots0：208×3 level16、341 level38、327 level38、278 level35。完整原始120B在T248/T251/T266报告；hash非永久身份。
- 新角最新SQL为T250-04：hero1/item12/pet6/quest0/skill0及已映射字段匹配T251；仅partial_field_observation，无原子性/崩溃或未知字段证明。旧arlen1707未操作：T175最新完整资产111/(176,116)，gold4172224835，8宠31items；806槽17×1未用未卖、3704槽18×986、6162槽5×1、107槽6×3、170槽10×1；旧SQL最新T128。稳定资产SHA58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4。
- 806×1/100GP授权已在T099使用、T115独审；延迟答复已核记录，禁止重复购买。

## 当前验收证据
- T254限定首次奖励→重登→已映射存档字段闭环已验收：T248 loaded/tool3041、T251工具ade5307/loaded3041、T250-04工具23bc840；三者分别留原证据，F07仍部分支持，不重发原奖励。最终SQL SHA5b2ab1911e4619aec3187aaee767fb0ce79f5b10fbe0178c2e1d3135bd25745e，T263独审。
- T265 NPC16/17/28→np003；T267四NPC离线Chrome共480像素检查，T268 manifest79条一致。1348/1420类型冲突、Windows和实服视觉仍待。
- T266-01 f887bf6入图target门禁失败，零move/服务，正常offline8/close7；T272有限等待/hint导航已修。T266-02工具34850b6、source digest6ba661f836c0ebf2a688053ce40f843b2798132438be7731d2ebefaab28be0bf：三move，真实NPC28=5:6/(119,108)，前端准备阶段超时；只有login/select/三move/logout，无9B/9F，正常offline10/close9，奖励不变。原报告evidence/t266-pet-revive-read-02/report.json SHA c6e9f13c63feca0fedd20306097576be0b89f80acb84d5e61dafd0f1a6a2fac8，275源root核验。旧stage/source无法区分wait和select，不追认具体失败点。
- T276真实离线Chrome复现ACK后pending清但DOM列表仍disabled，单行通知修复后select_option通过；root53静态SHA核验，evidence/t276-root-browser-01.json。不是实服成功。T279显式fresh-start校验空启动与永久journal；51 mocks通过，T280独审有限通过。更新网关会正常推进journal watermark，实际epoch须重新GET，不硬写10。
- T264-04实际两ZoneServer按cwd zones-a/b绑定，共用zs1/ZoneServer SHA5746dc0f…58bb；T274工具b8c8a43实际取库正常退出，16源/Git核验，两库251436B匹配原SHA，evidence/t274-runtime-math-bytes-01.json SHAef043c8376df27e828e53e5bcbeb70706501aa4aae89a289414d9407304a0e1e。库仅var/t274-runtime-math-bytes-01/artifacts；无库执行/服务写入。
- T277 root18 tests/两原库SHA与26窗口复验：文件powf返回前存binary32，正确舍入/实际PLT/CW仍未知；__fixunsdfdi仅PC53/64限定域截断已静态闭合，PC24有反例。不能报价/发送9F。
- 最新整合默认：2168 Python（39.175秒）+全部配置JS通过、无资源跳过，var/t270-275-integrated-default-01.log；之后T276 JS/真实离线Chrome、T279 51 mocks、T277 18项分别通过。更新后的默认2217 Python（40.837秒）+全部配置JS通过、无资源跳过，var/t276-280-integrated-default-01.log。

## 活跃任务及下一步
- T278已提交bb4e644并主审cherry-pick82572cd，root50会话定向与完整默认通过；独立worktree干净停写，无实服证据。T282基线82572cd在/Users/jun/.codex/worktrees/t282-pet-recall-ui/lrmm-web实现同PetUI收回选择/确认/取消/恢复，无主树写权/实服权。
- T280已独立审查76043f3工具/通知并通过51 mocks/多份JS/额外fresh登录guard模拟；仅限离线，root已读完整报告，已停写。
- T281全XMP地图引用扫描器，独占新工具/合成unit/fixture/任务单及var/t281-*，不改build_world/MAPS/缓存；资源存在不当服务器启用证据。
- root：T278/默认/T280已审查，下一步正常更新已确认自有离线gateway，绑定新PID/加载commit/真实fresh状态，执行一次T266-03只读服务；每次真实操作前重新核身份，失败不盲重发，不改原证据。新NPC实体仍须当次可见，119,108旧配置只作导航hint。
- T275工作树codex/t275-open-pet-slots已干净停写，d313222已cherry-pick；不删旧分支/工作树。T270正式纯模块已支持0..3，API已离线验，UI/真实收回仍未验。FPU缺口单独保留，不阻断其它玩法开发。

## 授权与保护
本地开发/离线验证及普通移动、切图、战斗、拾取、关闭自有连接已授权。禁止删重置角色/存档、消费重要或不明价值旧资产、DB写入/改规则概率/GM、共享服务中断、无关玩家交互、付费和对外发布。凭据只在既有helper内存使用，不进stdout/argv/报告/截图；禁止重读T102旧system.dat。子任务交付只待主验收，工具/进程代码与历史证据分别记录。
