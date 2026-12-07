# 当前持续任务

完整复现1707原客户端，交付可长期使用的猎人MM网页客户端。整体未完成，不报百分比。PROGRESS为历史入口，FEATURES为范围矩阵，CONTRACTS为公共约定；前序CURRENT历史已移tasks/T254-260-current-history.md。

## 仓库和运行状态
- /Users/jun/Repos/lrmm-web，分支codex/1707-complete-client，无remote/适用AGENTS；选中字段SQL工具冻结23bc840，当前变更以git为准，不覆盖旧提交/用户改动。
- 自有网关PID54500/session46490，cwd本仓库，127.0.0.1:18800；加载3041bb8fa927e84d8a9a4b8fd8fdd681b5a4ab6a，之后仅修改工具/测试/研究/记录，未重启。
- 最新原始实际GET为2026-12-07T02:31:22.109932Z（evidence/t266-after-01-offline.json）：offline8/retry0/connectedfalse/readyfalse/worldnull；last_close epoch7 complete=true，roles login+manager+zone。新的真实操作前仍须刷新核验。
- root现持有T266账号/角色唯一操作权：uid1/slot1角色1707120701，首轮已正常关闭至offline8/close7（02:31:22实际GET worldnull），保留root独占准备T272修复；目的为正常UI登录、有限走近当前NPC28、一次只读服务open/close、正常logout并核资产/原奖励记录不变。console03已正常退出，无遗留自有shell；停止条件为正常关闭核证或未知结果后有限自有连接清理。没有agent实服/SQL/console/进程权限。
- T250-01/02/03失败及console恢复为历史，原报告均保留；T250-04九条固定SELECT全部完成并正常退出，无遗留自有console会话。未发控制信号/服务重启命令。
- 启动LRMM_PYTHON=.venv/bin/python sh scripts/start.sh，入口http://127.0.0.1:18800；配置/资源缓存可用，不公开服务、不依赖Windows客户端运行。

## 角色和资产
- 专用1707120701，uid1/slot1/type0，serial7716319698333339649。T186创建/T193首次入图已完成；禁止重跑创建/首次入图工具或删除存档。
- T248-01已唯一发送首次383奖励；永久禁止重跑领取。intent request_id b3162d4e-a9ee-4fa7-85f2-18b4a65e124f。原报告failed仅因工具错误关闭核验，真实首领已到账。
- T251-01实际重登epoch5：057/(93,111)、gold0、称号1。背包0=8326×1(duration10800)，1=8593×99，2=8115×10，3..6=5904..5907各1，7/8=5908各1，9/10=5909各1，11=5910×1。
- 六宠全部storage1/variant1：208×3 level16，341 level38，327 level38，278 level35。随机原始120B记录在T248/T251证据及耐久journal；未复活/召唤/使用/装备/转移奖励。
- 新角最新资产SQL为T250-04：12物品/6宠及已映射字段与T251重登状态匹配，hero称号1/map57/(93,111)/revive_zone_idx57/gold0；counts前后1/12/6/0/0。仅partial_field_observation，不证明实际死亡复活或崩溃保存。
- 旧arlen1707最新完整资产仍T175：111/(176,116)、gold4172224835、8宠31items（20bag+11equip）；3704槽18×986、79空、806槽17×1未用未卖、6162槽5×1、107槽6×3、170槽10×1。稳定资产SHA58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4；旧SQL最新T128。T248/T251仅核旧slot0完整02摘要，不称旧资产新验。
- 用户806×1/100GP许可已在T099使用/T115独审，禁止重复购买。

## 最新证据和限制
- T248-01 loaded/tool3041，实际5POST，首次目的地visible_targets_match；连接epoch2→目的地epoch3→正常offline4，last_close2含双Zone。原失败报告和2截图保留evidence/t248-starter-reward-live-01，SHA f372110ffba8e92a63dc615fe1b59e5f2952ad4ddf840ea491050dd0c23cef38。
- T255–T257修复工具核验已集成ade5307。T251-01工具ade5307/loaded3041，实际3POST被动重登并完整关闭；new_reentry visible_targets_match，269源/60gateway字节/49缓存/1图root复核。evidence/t251-starter-reward-observe-01/report.json SHA0dd81328da7160d412dc816460de853f8815ee6178b27d210eb6f4524379577f，结束01:33:46 UTC。
- T250-01/02第4长输入超时；T261分段后03前10查询完成且正常退出，第11 SQL完成code0后logout超时，23次offline不变。三个失败原报告保留，局部rows未发布，不是保存验收通过。T195有第11会话同类记录，减少会话曾通过；节流只是候选解释。
- T250-04工具23bc840/loaded3041，源digest bc7005b15ae316bbe8bbbadfc0ba70d132a6c05756beeaa1d3970a2dcba51a1b；9SELECT/20离线采样完成，selected_fields_match=true。evidence/t250-starter-reward-save-04.json SHA5b2ab1911e4619aec3187aaee767fb0ce79f5b10fbe0178c2e1d3135bd25745e，结束02:00:20 UTC。root核279源及实际归档字段，T263独立复核接受。原始SQL行/姓名判等位未归档，不能独立重放它们；宠名/部分基础字段/永久wire身份/其他时效/保存原子性仍未知。
- T258已root验收有限静态链：四原源/22窗口/8935B、六SHA、12tests通过；精确收费仍缺实际libm/libgcc与FPU依据，所有模型exact_target_fee_verified=false，未接9F。
- 最新默认2088Python（37.876秒）+全部配置JS通过、无资源跳过，var/t264-269-integrated-default-01.log；包含T264最新33项、T266最终36项及T265代码。T267实际离线Chrome独立通过。

## 活跃任务和下一步
- root：T254首次奖励、被动重登、选中存档字段这一限定闭环验收完成；F07仍部分支持，合法重复/部分失败/长时效/实际复活等范围保留。永久禁止重跑首次领取工具。
- T263独立证据审查已交付并由root验收；只支持三报告归档范围，未补造原始SQL行或进程加载证明。
- T264前三次有限只读均正常console退出、当时游戏offline6不变，未取得库身份。03明确Python2.4.3及同exe候选重复；原01/02/03报告保留。T271已按既有T211 zones-a/zones-b cwd绑定，root审查并41 tests复跑通过；允许共享exe但每cwd唯一，保留SHA/两轮稳定。b2560a1实际04于02:34:31 UTC成功，前后offline8/close7；PID4894/4895按cwd绑定且均用zs1/ZoneServer，同一libm-2.5.so 206372B SHAe5644193…6db3、libgcc_s-4.1.2-20070626.so.1 45064B SHA49c890d7…35b4。root12源Git指纹/两角色记录复核，原证据归档；console正常退出，未取库字节/FPU/精确收费。T272尚未再次登录。
- T265原资源实现经root复核10源/13窗口及7unit+10assets通过，公共web缓存和manifest已更新四NPC。T267四资源实际离线Chrome480像素检查通过，root200源/4图复核，evidence/t267-npc-browser-01；1348/1420类型冲突继续保留。
- T266正常UI只读服务工具已root完整审查并复跑36 mocks、4交付SHA核验；T269独审发现的HTTP实际字节来源及离线receipt阶段问题已修。f887bf6实际01在入图后target门禁失败，只有login/select/cleanup logout三POST；没有move/9B/9F。初始资产与T251 inventory/pets逐项相等、原reward operation不变、正常offline8/close7；原报告归档。T272离线修有界实体等待/导航hint探索及固定诊断，仍须当次实体才可发服务。
- T270三槽收回候选已交付var/t270-recall-work（28 tests+邻接共123），root审查中，正式源码冻结。T273已发现真实六新宠装备开放槽数0且A4不改变，8F按0..3槽发3/7/11/15B、8E固定15B；调查原客户端读边界及适配契约，不能忽略这一阻断。
- T268修复三项历史缓存清单漂移，未改生成文件；79项清单当前字节均匹配，证据已归档。
- T274准备已固定两份数学库的字节提取工具，仅离线编写/mock，不执行库、不改变服务；实际取库仍待root审查。
- root后续顺序审查T272/T273/T274，必要检查后再调度实际只读服务。powf依赖libm.so.6:GLIBC_2.0、转换依赖libgcc_s.so.1:GCC_3.0；SONAME不是实际库路径或版本，精确收费/FPU仍未证，无9F。
- 来源分别记录原奖励3041、观察ade5307、最终SQL工具23bc840；T251原30分钟有效期已不作为未来操作凭据，不因文档验收而重登或重读SQL。

## 授权与保护
普通本地开发/离线测试/移动/切图/战斗/拾取/关闭自有连接已授权。禁止删除重置角色、消费重要或不明价值旧资产、DB写入/改规则概率/GM、共享服务中断、无关玩家交互、付费和公开发布。凭据只在既有helper内存使用，不进stdout/argv/报告/截图。禁止重读T102旧system.dat。公共代码由root协调；子任务交付仅待验收。

T273有限研究已root审查，准备T275独立worktree适配0..3开放槽；不改原始奖励或资产。T272已交付，root48 mocks复跑通过且正在审查；T266-02尚未执行。延迟到达的806×1/100GP答复已核T099/T115唯一成交记录，不新增购买。

最新T266-02（34850b6/loaded3041）已真实三段move到057目标(107,108)，绑定当前NPC28=5:6/(119,108)。前端准备阶段（world绑定或列表选择）超时，尚无open/9B/9F；正常offline10/close9，02:45:32.849529UTC原始GET确认worldnull。12物品/6宠及原奖励不变；T276只写离线候选定位，未授权实服。T275在独立worktree实施0..3槽；root随后持唯一console操作权准备T274固定数学库读取，不执行库、不写DB/服务或消费。

T274实际01（工具b8c8a43/loaded3041）已在02:46:45.981484UTC成功，前后offline10/close9且自有console正常退出。16源与Git逐项一致，544339B控制台有界接收，两库251436B完整SHA与T264-04相同；只在var/t274-runtime-math-bytes-01/artifacts保留库，脱敏报告evidence/t274-runtime-math-bytes-01.json SHAef043c8376df27e828e53e5bcbeb70706501aa4aae89a289414d9407304a0e1e。未执行库，FPU/实际符号调用/精确收费仍未证。

生产变更更新：T275已主审cherry-pick e3452d0；T270纯收回确认已集成2bb748b，root131定向及默认回归通过（var/t270-275-integrated-default-01.log，详见最终计数）。磁盘gateway已变，PID54500仍加载旧3041，后续真实操作前须由root正常替换自有离线网关并记录新进程/epoch，不能冒称已加载。T278将在独立worktree实现共享宠物锁的收回API；T276继续UI失效离线复现，主库无实服操作。

默认集成检查最终为2168 Python（39.175秒）+全部配置JS通过，无资源跳过；T276发现移动ACK清pending后服务控件未重画的离线可复现缺陷，候选仍待主审，不回写实际02根因。
