# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。总目标未完成，无整体百分比。范围见FEATURES，接口与授权见CONTRACTS，历史见PROGRESS。本次承接前完整状态保留在tasks/T354-363-current-history.md；更早历史按其中链接读取，不将历史角色位置当当前事实。

## 当前代码、运行与操作权

- 主库 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`；main保留143063a，无remote/适用AGENTS。当前HEAD以Git为准；a7c2622包含T360续验工具，9de3520保存最新资产授权，60693f5为卷轴产品实现。
- 自有网关PID55097/父55091/session60411，cwd主库，loaded529347ed8eddb6791230c72d3bd002e22e59ca96，70个gateway Python源已核，证明var/t364-loaded-runtime.json。仅回环 http://127.0.0.1:18800 。源码修改不会自动变更加载代码。
- **最新T369异常清理结束：offline44/retry0、connected=false/ready=false/world=null，last_close43完整三连接关闭。** 修复版fresh40→online41，唯一正常召唤→收回、刷新和105.029秒零Zone入站/3次空心跳、无重连后正常退出。报告evidence/t359-pet-management-live-01，SHA480b5ac73273481e78f6ce45c674a54db407b7d75c751ff3818c2441358bb3a0。
- root唯一实服/SQL/console/进程/共享cache操作权；所有sub-agent只有明确文件及离线权。目前无在线角色。不得停止未知进程、争抢端口或重复已完成操作凑证据。
- 启动：`LRMM_PYTHON=.venv/bin/python sh scripts/start.sh`。独立配置/缓存可用，无Windows客户端运行依赖。T364已通过默认2984 Python/90.065秒及全部JS、无资源跳过，独立T367审查通过；已协调重启并核loaded/fresh来源。

## 最近实际角色与资产

专用uid1/slot1/type0/name1707120701，hero serial7716319698333339649。T369实际epoch43（最后完整公开前像）：057/(107,108)、level1、HP16/16、gold0、称号1、无出战宠、装备空。

- 背包12项：槽0=8326×1(duration10800)，1=8593×99，**2=8115×9**，3..6=5904..5907各1，7/8=5908各1，9/10=5909各1，11=5910×1。
- 六只口袋宠：**槽0=208 lv16 variant0、HP121/121 MP35/35，已复活并从出战0收回（服务器首空0）**；2=208 lv16 variant1 HP126，3=208 lv16 variant1 HP136，4=327 lv38 variant1 HP717，5=278 lv35 variant1 HP514，19=341 lv38 variant1 HP689。全部装备槽0。其余T304交换布局未改变；generation/hash不是永久身份。
- T354只发一次C3，operation `1b7488a1-5264-4117-b4ce-4535ddd6e0e4`，A4→85 confirmed；卷轴10→9，其他资产不变。之后4次恢复未重发，T361新入图完整120B仅原variant与HP/MP按复活语义变更。此为重登入图观察，**没有本轮新SQL保存核验**。
- 原T248奖励墓碑 `b3162d4e-a9ee-4fa7-85f2-18b4a65e124f` / SHA704a1dcb3dedcc3f9d47034fef8627876ead173c0ee0e9b37cf7bd27a0cfdb43 保留，不再次领取；旧806购买授权已执行，不重复消费。
- arlen1707未动：历史T175为111/(176,116)、gold4172224835、8宠31物品；806槽17未使用，3704槽18×986，6162槽5×1，107槽6×3，170槽10×1。旧SQL T128不冒充新核验。

## 当前批次成果与失败边界

- T348–353卷轴协议/权威双证/正常预览取消确认/界面互斥已60693f5集成；T352独审修复，T353离线Chrome最终05九场景通过，前四次失败保留。完整默认2903 Python/76.556秒+全部JS，无资源跳过；末尾paint/CSS由相关UI及Chrome覆盖。
- **T354实际单次复活成功，但整份报告仍failed**：reload后工具未点正常“同步当前连接”，随后共享cleanup的64KiB config界限拒绝合法完整地图。消费confirmed和截图已归档，未改为整单通过。根报告SHA045a3e72ddc0e35ffc045903921050051b3ef166139098e4fd8ee78700cd318d。
- T360正常同步续验在预检发现已自动重连而拒绝，零POST，保留failed。T361 root严格核完整自有恢复前像后仅logout，报告observed，SHAf475aa81c00ada0fd364155fb3a1bf6e1e1eb9beef60ba61031de946fd5e1828。证据统一evidence/t354-scroll-live-and-recovery/。**不再次运行消费工具**。
- T356实际只读两Zone进程磁盘配置均korea（差15），与hero1/pet16条件相符；不是实际召唤结果。evidence/t356-summon-locale-01.json。NPC正价9F尚未真实付款，完整等级/批量复活未完成。
- 已验地图正常移动/受阻/刷新/一次恢复复用T330，正常六面板/快捷键/390px/画布复用T334；不重复区域研究或历史经济实验。

## 活跃任务与下一步

1. **T364已529347e集成**：完整69成功才允许在线静默、首字节后有限完整帧期限、监督心跳发送和双任务清理；20新传输+54既有client回归、默认2984 Python与全部JS通过，T367独审。初次全量与T366编辑并行导致两处工具mock失败保留，稳定第二次全部通过。
2. **T359/T366真实已主验**：82ca3d8工具/loaded529347e，08:35:33–08:37:23 UTC，口袋1→出战0收到8F+BC确认，再一次8C→53/8E/67收回首空0。取消零POST，正常reload显式同步通过；从首完整GET起105.029秒零Zone接收、3次空心跳，同epoch41/retry0/全资产收据不变，正常offline42。root295源/58实际响应/6图SHA核验，实际收回图已目视。原T354failed不改、没有再次C3。
3. 下一批：**T368已主验**：按request ID清除已确认操作的旧选择提示，7组专项/16组收回/15组口袋测试通过，已登记默认脚本；旧实服截图保留；**T369 / t369_pet_management_reentry**只观察本次收回后的正常重登，**T370 / t370_pet_management_save**仅准备固定只读SQL适配器，不再召唤、收回或消费凑证据；新增原始结果以T359为基线。相关异常/故障注入、全部模式/Windows外观、SQL保存未全验，继续保留矩阵。
4. root唯一实服权，当前无在线角色；T364/T359/T365/T367均已停写，无未集工作树。当前里程碑清理检查：仍仅主库和main/当前分支，新增短任务采用明确文件归属，无新临时分支可清理。

## 里程碑清理与授权

**T358已实际清理31个旧任务工作树、31个临时本地分支及31个chat附件。** 审计38个独有提交的patch等价/两处人工集成差异，所有任务停止、状态干净；先归档337文件/297620254字节至忽略目录var/milestone-archives/t353，并保存已验证Git bundle。公开审计及执行/后续附件结果evidence/t358-milestone-cleanup/。保留main、当前主集成分支及主库活跃未提交成果；当前仅主库worktree。每里程碑照CONTRACTS执行，无需再问。

用户明确授权测试服任意虚拟资产使用，无需逐次审批；仍保持真实规则、单一操作权、前后数量归属核验、不盲重发。未扩大到现实付费、角色存档删除重置、DB/规则概率/GM写入、共享中断、无关玩家交互或对外发布。凭据仅既有helper内存，不进stdout/argv/报告/截图。

T347固定只读配置查询已实际成功：四图中057/111 mob_able0、112/130为1，<=3级八个候选全部在130，resource1/2/3/4/5/204/205/206，基础级1、组0/layer1..4/appear12。evidence/t347-lowlevel-spawns-01.json SHA70fb0634f1a607f8acb4c91255f4a91db17d88ca13cf6b7f5e05eaee50d0dd2d；单次console正常退出，前后offline42不变。仅配置，尚未证当前生成/位置/安全/收入；后续正常战斗入口选择据此推进，不改概率或DB。

## T369首次重登差异与当前下一步

T369工具01869d8/loaded529347e已实际正常登录选专用角色，在完整入图后比较FAILED（select阶段line73），只多出一项：槽0宠物raw bytes96..99从0x002e9120到0；其他六宠记录字节、所有公有资产、GP0/8115×9/槽0/variant0/HP121MP35一致。工具先保存last_public再失败，唯一正常cleanup logout后offline44/close43complete，无重发/额外资产操作。原报告evidence/t369-pet-management-reentry-live-01/report.json SHA81cd440e106c0b32a2cc88b42f75f387e7319c5993c69fc6952001d491332e0b保持failed，root核299源及58实际响应稳定。不能把该字段未解释直接忽略，也不为换passed标签重复登录。

T373 / t369_pet_management_reentry：只静态确认该4B字段在原入图/收回/保存代码中的读写与初始化，独占新任务记录；T370 / t370_pet_management_save：五个新SQL适配文件已交付停写、14离线tests通过，待T373证明后root协调最小门禁，尚未执行新SQL；T372 / t372_npc_sale_semantics：只读普通NPC出售机制调查，尽快给普通单件请求/权威价格与结果契约，root准备接实现。T371路线调查已收束，仅新文档待集成，无已证057→130入口，不能称本环境不可用。root继续唯一真实操作权，当前没有在线角色。

T373已主验：wire96..99取局部封包对象而非真实H+58，客户端不消费此4B作功能状态；root核四原源/五完整窗/12锚。仅接受固定T369失败记录的功能资产重入观察，原failed及raw保留，未证明SQL last_check_time归零。T370正在按固定两SHA/固定槽0/确切20912e00→00000000差异加入最小失败证据桥，仍未执行SQL。

T372普通NPC出售已确认并主审原源，见任务文档；9B mode1→5B服务type2/ratio，单件6B9E→85清槽→BE收入、cap4200000000。当前配置/真实售卖未验。T374 / t374_sale_intent活跃，仅在/Users/jun/.codex/worktrees/t374-sale-intent/lrmm-web、codex/t374-sale-intent、base01869d8实现新shop_sale.py+专属tests/doc；已绑定chat，不改主库或缓存。新worktree因活跃未集成保留，里程碑验收集成后再清理。其余前批31树清理不撤销。

## T370实际保存核对与出售接线批次

1654516工具/loaded529347e的固定九SELECT实际完成，evidence/t370-pet-management-save-01.json SHA945c67633c55c0c2dfed9f8001a8d76904064d981a1a17f73e87e1fa8479508e。root核348源指纹、20次offline44/close43采样、九查询、console全部正常退出；selected_fields_match=true且differences=[]。目标SQL serial…2802已hench_order0/state0/HP121/MP35，8115槽2×9，全部其他选定字段保持；不含last_check_time等未选列、原子保存队列或崩溃耐久结论。T369原failed保留，经T373仅接受固定功能资产重入子范围。无需重复消费、召唤、收回或重登。

T374已主审22专项并cherry-pick 37ec7df→d0be34c，仅纯模型，尚未接网关/正常出售UI或实服。该树已停止且无任何未提交/忽略/var文件，进入本里程碑清理；后续会话与UI将各用新独立树，避免运行源冻结冲突。当前网关仍loaded529347e（70文件），主库新增shop_sale.py尚未加载，不把主库新代码冒充运行代码。
