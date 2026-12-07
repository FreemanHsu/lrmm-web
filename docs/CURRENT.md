# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。**总目标未完成，不报整体百分比。** [功能矩阵](FEATURES.md)、[公共契约](CONTRACTS.md)、[统一进展](PROGRESS.md)。过去过程见[tasks/T444-456-current-history.md](tasks/T444-456-current-history.md)及其历史索引。

## 当前仓库与操作权

- 主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client；main保留143063a，无远程。HEAD以Git为准。配置/资源缓存可用；启动`LRMM_PYTHON=.venv/bin/python sh scripts/start.sh`，无需Windows客户端。
- root自有网关PID44012/session14012仍运行，loaded79dc9c8；最新T47402正常close105/offline106、游戏lease released，详情见下方当前运行。没有未决资产请求，禁止重发历史confirmed或未知请求。
- 用户授权全部测试服虚拟资产使用，无须逐项审批；仍禁止现实付费、删/重置角色、DB/规则/概率/GM写入、共享中断、无关玩家交互及公开服务。秘密仅既有helper内存输入，不进报告。

## 当前里程碑和下一步

- **T451正常回避术已验收**：source075a49e/loaded498d7be，正常控件取消零发送，唯一98，MP15→8、99成功、45开始三证确认，约2996ms网关观察间隔后45结束；正常刷新不重发，完整close90/offline91，GP/SP/其余所选资产不变。227源/76HTTP/4图核验，T453独审通过。原01预览前零98失败保留。实际原动画/角色姿态已观察；没有Windows对照、SQL或恢复声明。
- **T454实际Chrome离线音频4组通过**：真实HTMLAudioElement与原WAV，240ms开始/1725ms自然结束，移动、声音开关、连接变化及1350ms慢加载截止处理通过；78源/76静态响应root逐字核验。首轮fixture字段遗漏失败保留。只证明合成收据下真实音频生命周期，未人工听音或追加实服施法；T451的100ms单点playing=false仍不冒充实服音频通过。
- **T452真实恢复01失败**：source3f6b5bf，epoch92唯一98，MP9→10先到，旧纯模型固定初始MP比较而终态conflict，production开始重同步；驱动随后因无预期partial扣7而中止。cut=null，无自动重入；正常close92/offline93。不能证明实际扣费或MP增加来源。最终仅105×1/152×1；final_budget_verified=false源自未达cut/两次入图，不是多发98。完整原报告和events归档evidence/t452-recovery-01。
- T455失败报告独审、T456原服增长调查、T457修复独审均已完成停写。root相邻MP精确扣7修复及探针改动已落地，127相关离线项通过；T45203真实恢复已通过T458独审。保留三证/旧请求隔离，不以满MP绕开自然增长问题。
- T452四文件已集成77175d2，24离线项通过；T454已集成3f6b5bf。T451最终99预算补强22项通过，原正常报告本已唯一99，不重复消费。默认3669Python及默认Node/地图/轨迹通过证据复用；生产修改后按风险再测。

## 本里程碑清理

六套已停写验收任务T446/T447/T449/T450/T451/T454工作树、临时分支、附件已清理。完整binary补丁等价（另核T450公共修复）、29份ignored材料先逐字归档、六分支bundle验证。见[evidence/t444-worktree-cleanup.json](evidence/t444-worktree-cleanup.json)。随后T45203恢复验收通过，T441/T445/T452三套也已核完整补丁/无独有成果/bundle后清理及解除附件。当时只保留main/current；新仓库任务树见下方。见evidence/t452-worktree-cleanup.json。

## 当前角色与资产

**arlen1707**：最新T407 epoch57，2026-12-07 11:13:37–40 UTC，slot0/type0/lv200，111/(176,116)，GP4172224835，HP39543/39543，MP915/915，free_points0，四属性1116/907/716/705。20背包/11装备/8宠（3出战+5口袋）。全字段与原宠记录保存在T407报告，不凭旧摘要猜新状态。

- 普通3704背包18×**985**，T398唯一消费后本次正常重登所选字段一致；9004×1装备6（option8/10，synergy194/24，duration0）、背包19空及GP亦一致。本次零BB/零资产操作，仅login/select/logout。
- 其他已知物品6162槽5×1、107槽6×3、170槽10×1、806槽17×1未用；装备11合法9485有时效，协议装备0..14，不能裁成1..10。其他时效/宠物保存语义不由本次有限核对宣称完成。

**专用1707120701**：本批未操作，最后T384 epoch47，uid1/slot1/type0，serial7716319698333339649，057/(107,108)，lv1/HP16/16/GP275，无出战宠/装备。11背包：0=8326×1(duration10800)，1=8593×99，2=8115×9，3空（5904已售），4..6=5905..5907，7/8=5908，9/10=5909，11=5910各1。六口袋：0=208lv16variant0 HP121/121 MP35/35；2/3=208lv16variant1 HP126/136；4=327lv38variant1 HP717；5=278lv35variant1 HP514；19=341lv38variant1 HP689，均无装备。T248奖励墓碑b3162d4e-a9ee-4fa7-85f2-18b4a65e124f不重领；806购买/8115复活均已执行不重做。

**新专用1707120702**：最新T45203 epoch99，057/(92,112)，lv6/HP22/22/MP2/15/GP9000/free24/SP1（施放7→0，自动恢复后自然增长至2，close99/offline100），stats=[0,7,5,5,5,3,3,1,5,0,22,2,22,15]，称号1，无装备/出战宠/任务；回避术skill1等级1/累计4SP。12背包：0=8326×1(duration10800)，1=8593×99，2=8115×10，3..6=5904..5907各1，7/8=5908，9/10=5909，11=5910各1。六口袋宠均variant1：槽0/1/2=208lv16 HP122/131/121；槽3=341lv38 HP606，槽4=327lv38 HP699，槽5=278lv35 HP610，各HP=maxHP，原完整记录在报告。T429真实10段移动→383原菜单取消零发送→唯一奖励/130→057→正常下线→独立正常重登保存通过，旧两角色完整02仍不变。角色独立journal唯一墓碑a33bb9a7-fee3-45cc-9ad6-5eafbbf73fc3已严格校验并与实际public逐字段一致，旧slot1journal原字节未变。T419力量分配216d170e-27f8-4b0a-a4b4-2c4faf6fbf41保存复用；T410创建journal不可重发，三槽占用。


T456默认检查：3722 Python/118.873秒全部通过；Node在T207旧dispatcher fixture缺selfEvasion表现桩时3项失败，补同既有selfHeal的无操作表现桩后，T207及后续全部默认Node/地图/轨迹通过，无资源跳过。原日志保留，不称首轮整体通过；额外maxMP/证据锁存三项包含于127定向项。

T45202 source241e1e0零施放前置失败：epoch94选角前一次重连，epoch95完整入图MP3/15且66效果1；零98/无intent，正常close95/offline96。root修正驱动准备流程，等待权威效果结束和MP>=7并核完整资产，以实际cast_retry为相对恢复基准。原02报告归档保留，不宣称恢复成功。

## 已收束恢复与下一玩家功能

T45203 sourcecdb3f5d：epoch98唯一98/requesta32f41ef-2777-496f-9e5b-ed18532f6d27，BD MP7→0后切断，epoch99完整恢复效果1且旧收据unconfirmed/prior_session不倒填，3.2秒迟timer无重发，45结束/MP2，close99/offline100。root核230源和原report/cut/events，T458独审通过。原01/02失败保留；发送后增长竞争本轮未命中，不能替代其离线边界；无SQL/崩溃/Windows声明。

## 当前仓库可玩闭环

- 生产基线728016e已接原地图仓库正常UI与read/item/purchase API；79dc9c8修复无操作entry的空收据并归档完整回归。目标是普通5904一件存入/取回及必要初次1000GP开通；其他物品/堆叠、宠物及金币仓库仍属于总目标，尚未开放。T47101真实存取各一次双证确认，整体硬刷新失败；完整仓库仍待验收。
- T461配置03 sourcefd53c1f，console正常退出且17源逐字核验：057/resource84/(72,82)、111/resource89/(134,137)。只证明DB配置，不替代当前kind5索引或运行服务；01/02失败原件保留。T469复用T378现服5904 restrict_type2及原IsStored位0x08规则，无新增SQL。
- T472原加载/保存链已主审：仓库id_idx为账号，同gamedata同账号角色共享，无hero_order；记录/13源窗口在T472/evidence。尚未本轮实服跨角色或持久化验证，不把角色receipt隔离误作仓库角色独占。
- 公开仓库摘要/详情分离，完整5904普通前像才允许存取。真实F8/85跨域双证确认；初次开通F803旧容量+BE扣费确认后必须明确08刷新新容量。关闭只隐藏，未决不重发；新68不倒填；旧read timer先核原pending对象。root追加GP/装备及宠物稳定归属连续性。
- 默认sh scripts/test.sh最终3857 Python/112.606秒及全部Node/资源/地图/轨迹通过，无资源跳过；证据evidence/t468-regression.json。首次事件顺序、空收据及旧fixture问题已经修正，失败记录在T468；不把首次失败说成通过。
- 实际Chrome159离线04五组通过，含正常预览取消零POST/唯一确认/合成权威收据；5源和75HTTP响应逐字核到728016e，截图主审通过，evidence/t468-root-browser-verification.json。02/03启动等待超时、零API失败保留；确切根因未证，不混入实服声明。

## 当前运行与任务归属

- root独占实服；自有网关PID44012，cwd主库，session14012，loaded_gateway_commit79dc9c84aaf1a7da4b9ae85c2bffd6b1d8dd97b6。启动前五端口无监听，所有gateway/*.py按该提交逐字核对。最新实际GET确认offline/epoch106/connected=false/ready=false/world=null；T47402正常close105。游戏root lease released，var/t474-root-lease-02.json；SQL控制台退出另待确认，不能混同。不得由其他agent调用API/SQL或重启。
- T471 04699d2→eceff69已审集成、16离线项通过且停写。实际01 sourceeceff69正常存/取5904各一次，库原已开通40格且存金4200000000未动，GP9000；硬页面reload超时，报告保持failed/refresh，正常close101/offline102。后续仅补只读硬刷新、重登/SQL与必要恢复，不重复两笔confirmed存取。
- T461/T462/T464/T465/T466/T467/T470全部停写且成果已集成（映射见各任务和Git）；八个已停写仓库task树先保留到完整里程碑验收，届时root核补丁等价、独有产物、归档bundle后清理。T469/T472只读短任务无树且已结束。
- root负责公共接口、生产/UI接线、源码冻结、真实测试服、证据与验收。当前工作树/HEAD以Git实时为准；根assets-manifest.json及本地配置/生成cache可用。
- 下一步：T474只读重登→正常打开仓库→硬刷新自动恢复→关闭/重开→正常下线，核持久位置/全资产；T475并行准备固定只读存档核验。T471两笔已确认存取不重复，当前仓库已开通不再次购买。其后只补必要未决恢复。

最新实际角色1707120702/epoch101：四次移动，最后75为cell[76,94]→target[75,92]，最终持久位置待重登核对，不沿用入图player.cell[92,112]。5904回背包3×1，GP9000，其余所选资产不变；最后操作观察MP6/15（之后自然增长未在此声称最终值）。共享仓库容量40/40、物品与宠物空、stored_gold4200000000原样。存入92821260-e804-49b4-81e8-6d1cdb7ffedc与取回937fd091-952a-417a-b24e-bdbc88305393已完成，禁止重发。根核验报告evidence/t471-root-verification.json，原失败与五图完整保留。

## T473–475 当前刷新修复

T473 16ef758→f2a9ded已主审集成，root在全部UI初始化后接只读resumeIfRequested；sessionStorage仅布尔意图，GET/SSE恢复，无标记零请求，无自动login/经济重发。18组专项及既有transport/UI通过；root全部默认Node/资源/地图回归记录var/t473-node-regression.log。真实硬刷新仍待T474，不能把离线结果当实服通过。T473停写；T474只写独立只读浏览器驱动和测试；T475只写固定只读存档工具和测试，两者无实服操作权。root独占公共UI/状态记录和真实操作。root仓库界面使用已有NPC/物品名称，旧收据明确显示历史。

T47401 sourcea55bb5a真实新入图epoch103，完整所选资产与T471最终一致，持久位置057/[75,92]、GP9000/5904bag3×1。首次ready后NPC84尚未观察到，驱动过早前置失败；零F7/零移动/经济，正常close103/offline104，整体failed/select保留。root核243源/75HTTP/98loaded，evidence/t474-root-verification-01.json。T474继续有限实体等待和基于本次无资产动作报告的104重入前置；尚未执行硬刷新。T475存档工具继续独立离线实现。

T47501 sourcecb5b1a4固定只读SQL派发11步，最后identity_after查询exit0但logout等待超时；整体failed，未产出comparison，不称存档通过。root单次newline无凭据/SQL/exit检查仅1字节、prompt unrecognized，console退出仍未证，暂停SQL，var/t475-root-lease.json为pending_console_logout（SQL进程已结束）。失败与检查归档evidence/t475-storage-save-01.json及t475-console-inspection-01.json。游戏仍offline104/close103；T474可独立继续只读游戏流程，T475离线修正重复console登录和样本保留。

T47402 source5a84e0e实际epoch105：有界等待见0实体→4个kind5/NPC84，证实01前置确实过早；完整重登资产与T471最终一致，[75,92]。硬reload由正常启动GET/SSE自动接回，同epoch/transport、零POST/业务变化，两次实际F708/F809目录40/40空库，四次UI/API核对、4截图已主审。整报告仍failed/close：最后驱动无条件toggle收起已展开仓库面板，第二次localclose未发，正常logout105/offline106。root修为仅hidden时展开，19项通过，不重跑已取得刷新证据；T478独立审有限验收。原失败及根核验evidence/t474-reentry-02、t474-root-verification-02.json。T477独立实现一次新存入的destination-only断线恢复Probe，尚无实服权或新经济动作；T475改一次fresh console会话内固定有界SELECT与逐步证据保留。

T475控制台阻塞已解除：第二次独立无凭据/SQL/exit的newline观察得到login提示/console_logged_out=true，92字节；见evidence/t475-console-inspection-02.json。原SQL失败仍保留、不据此倒填存档比较，原因仅疑似频繁登录后的getty限制，未证。root SQL lease released；当前唯一实际游戏状态offline106/normalclose105。待T475单fresh会话修复后再执行固定只读查询。
