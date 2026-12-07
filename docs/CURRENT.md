# 当前持续任务

完整复现1707原客户端，交付长期可用的猎人MM网页客户端；整体未完成，不报百分比。PROGRESS为历史入口，FEATURES为范围矩阵，CONTRACTS为公共接口。旧CURRENT保留tasks/T254-260-current-history.md及T264-279-current-history.md。

## 当前代码与运行
- 主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client，无remote/适用AGENTS；最新事实以git为准，不覆盖未提交改动。
- 已集成T275零至三开放装备槽e3452d0、T270纯收回确认2bb748b、T276移动ACK后UI通知及T279新启动验收76043f3；T277有限数学符号研究ee343c7。收回API已集成82572cd，T282正式UI已集成9d406b7（离线验，实服待）。
- 自有网关PID75043/父75036/session83547，cwd主库，回环127.0.0.1:18800，已正常更新并加载8b7d068f24e21cb4aaee79240089f976c659f5b6，62个gateway文件与该提交匹配。旧session46490已正常退出130，不再使用。自有start.sh管理自己的SSH转发，禁止抢未知端口/停止未知进程。
- 最新只读GET 2026-12-07T03:20:10.452049UTC：offline13/retry0/connectedfalse/readyfalse/worldnull，close12 complete、roles login+manager+zone。T274实际02:46:45前后helper离线投影仍10/9，console正常退出。helper投影不含world，不能替代前述原始GET。
- 入口http://127.0.0.1:18800；启动LRMM_PYTHON=.venv/bin/python sh scripts/start.sh。配置/缓存可用，不公开服务、不依赖Windows客户端运行。

## 单一操作权与资产
- root持唯一操作权，专用uid1/slot1/type0/name1707120701；当前无活动游戏或console操作。T266-03正常UI只读服务已完成并释放角色连接，未允许9F或任何消费；其余agent无实服、SQL、console、进程或共享缓存权限。
- 新角创建T186/首次入图T193已完成，永久禁止重跑创建/首次入图。serial7716319698333339649。
- T248唯一首领383奖励已到账，原failed仅工具误判关闭；永久禁止重跑领取。request_id b3162d4e-a9ee-4fa7-85f2-18b4a65e124f，耐久墓碑保留。
- 最近T266-03实际入图epoch12，057/(107,108)，本轮零移动；实际正常服务关闭后下线，尚无该移动后SQL。gold0、level1、HP16/16、称号1；12物品/6宠与此次初始及T251一致，未复活/召唤/使用/装备/转移。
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
- T278已提交bb4e644并主审cherry-pick82572cd，root50会话定向与完整默认通过；独立worktree干净停写，无实服证据。T282已交b9b89bc并主审cherry-pick9d406b7，worktree干净停写；root离线Chrome7场景/53静态SHA通过，6图已归档，默认2239 Python（39.396秒）+全部配置JS通过无资源跳过。
- T280已独立审查76043f3工具/通知并通过51 mocks/多份JS/额外fresh登录guard模拟；仅限离线，root已读完整报告，已停写。
- T281历史全228 XMP扫描保留；T283修107图名字规则、228图现在全部对象解析通过，原121图映射不变。T284识别4个marked AN；当前577容器边界通过/1缺失，2 INA失败/1缺失保留；73图/178组marked绘制未实现，72 secondary及tail扫描器边界保留。无新增图缓存或实服支持；复用T085已有arrival layer研究。
- root：T266-03已通过正常只读服务，审查归档完成；T281全图引用与T282收回UI已有限验收，T285独审发现终态已达但HTTP未结仍锁UI，root已修并独审7/7通过；每次真实操作前重新核身份，失败不盲重发，不改原证据。新NPC实体仍须当次可见，119,108旧配置只作导航hint。
- T275工作树codex/t275-open-pet-slots已干净停写，d313222已cherry-pick；不删旧分支/工作树。T270正式纯模块已支持0..3，API/UI已离线验，真实收回仍未验。FPU缺口单独保留，不阻断其它玩法开发。

## 授权与保护
本地开发/离线验证及普通移动、切图、战斗、拾取、关闭自有连接已授权。禁止删重置角色/存档、消费重要或不明价值旧资产、DB写入/改规则概率/GM、共享服务中断、无关玩家交互、付费和对外发布。凭据只在既有helper内存使用，不进stdout/argv/报告/截图；禁止重读T102旧system.dat。子任务交付只待主验收，工具/进程代码与历史证据分别记录。

最新T266-03工具/loaded8b7d068，277源/62gateway/2截图已root核验。fresh11→online12→offline13/close12，唯一9B/9C，NPC28税100，五POST、零move/9F/消费；12物品/6宠及原operation不变。evidence/t266-pet-revive-read-03/report.json SHA38f8b237a83566b4464a680aaae0ab9b12a1e2522dc9460e5e9d68a8397ab1e6。只读正常子范围验收，不含真实拒绝/中断/复活/保存；零move不追认02失败根因。

T283/T284/T285已完成并停写，root已审并集成11fd96f（资源）/4fe3744（UI修复）；最新默认2271 Python（40.830秒）+全部配置JS通过，无资源跳过，var/t283-285-integrated-default-01.log。T283/284新全图报告SHA0c5ee1ddec02fdfcf25a6ffdf116225ed8f7163456f2cabb28d7e2b18defe44d，精选evidence/t283-284-map-reference-integration.json；T285真实离线Chrome七场景复验通过。下一步marked地图对象绘制、宠物管理真实闭环，不把当前容器识别当渲染完成。


## 下一批活动（基线11fd96f）
- T286：独立worktree /Users/jun/.codex/worktrees/t286-marked-map-render/lrmm-web，codex/t286-marked-map-render，已关联chat。四固定SHA marked源→实际构建/正常world renderer；root批准render_kind=marked-rgb565-v1+sparse_frame，普通texture字段不变，输出目录隔离，原ob902保留0×0/0记录不造占位像素。仅无fade/mirror子范围，不扩MAPS、不写主cache。
- T287：主树独占新gateway/pet_pocket_move.py及研究/测试/fixture/任务单，纯83 01源目标整宠移动/交换确认，尚未接API/UI，无实服发送权。公共kind pet_pocket_move，source_slot/target_slot/source_generation/target_generation；同记录不可归因或当前view无法核原packet字节时保守拒绝，具体契约待主审。
- T288：主树独占新marked地图draw研究/测试/fixture/任务单；静态核fade/mirror和0像素。初步实际228图marked1563对象/73图均fadefalse/mirrorfalse，四INA均单方向/action0单step；该初步计数尚待root复验，不当最终验收。
- root：统筹以上新接口、审查顺序集成、相关回归及下一实服验证。其余agent均完成停写。03:20:10只读GET仍offline13/close12完整/worldnull，var/t286-before-live-state.json；未新增登录、游戏操作或消费。当前自有网关仍loaded8b7d068；后续web改动是磁盘静态资源，不能用此混称后端重新部署。
