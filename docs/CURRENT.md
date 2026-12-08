# 当前任务与运行状态

完整1707复现仍未完成。主库 `/Users/jun/Repos/lrmm-web`，集成分支 `codex/1707-complete-client`；HEAD以Git为准。main143063a保留，无remote、不对外发布。FEATURES为范围入口，CONTRACTS为公共约定；历史见tasks/T652、T660、T664、T666。

## 唯一操作权与运行状态

root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。所有测试服虚拟资产已获长期使用授权，无须逐笔询问；不授权现实付费、删除/重置存档、DB/规则/概率/GM修改、无关玩家或公共暴露。子agent只按有限任务离线工作。

T676 actual01已结束：正常offline315/retry0/closed314；root自有55017已停，lease released，无活跃游戏/SQL/Chrome。原failed原样保留，下一步从实际active269补收回与恢复，禁止重跑召唤。T670 actual01冻结615063e真实311/312两入图、一次生产resync及完整资产恢复通过；正常offline313/retry2/closed312一zone，自有47666已停，lease01 released。首次登录310按既有有限机制重试至311，不能将历史假设epoch当实际。下次须现场核fresh313/retry0/last_closeNone和五端口。证据evidence/t670-root-verification-01.json。

T668实际307唯一A0成功后容量误门禁引发conflict，308恢复与309关闭已独立根核；原failed/旧307conflict保留，不升级。capacity0..3且空三装备修复已在2d6ccb6集成，正常显示/恢复实测已通过。

## 最后实际角色与资产

专用slot2 **1707120702** / type0 / serial7716523971272904706；最新314新66为057/[130,97]，两次实际75后最后位置[133,100]；下次位置以新66为准。Lv15、HP59/59、GP2825212、free49/SP10，skill1lv1 allocated4、任务1=2/2=2，无装备，完整44为[0,2,0,0,0,0,0,0,0,0]。主人XP不在66，不声称累计XP保存已验。

背包12占用槽：0=8326×1 duration10800；1=8593×99；2=8115×8；3=5905×1、4=5904×1；5/6=5906/5907各1；7/8=5908各1；9/10=5909各1；11=5910×1；12空。3/4交换已保存不复位；任务2的357已提交。

T676后六宠：active0为新269「马尔伊诺」/Lv16/sex0/variant0/最后观察HP4/116、MP4、XP23569，开放装备槽1但三items/durations均0；口袋0/1空。口袋2=208/Lv16/sex0/variant0/HP121/121、XP23569；3/4/5=341/327/278、Lv38/38/35、sex0、variant1；6=208/Lv16/sex0/variant0/HP131/131、XP29269。原口袋0的208Lv17和口袋1的21Lv9已真实合成消耗，不可沿用七宠旧前像或重复A0。最新新67/全资产/技巧恢复见T668 root-recovered-state-01；最新T671六SELECT已核当前金币、12背包槽和六宠选定存档；未覆盖技巧SQL或主人累计XP。

**任务2已完成，不得再次提交或自动打开NPC251**（完成后choice1写隐藏switch10）。NPC262/task3常规配置入口受阻，未知动态入口未排尽，保留范围；不为此重开006研究或改服。

## 最新验收与未完成

- T660 actual08自然21核心：真实自有击杀/新70→唯一81→新67+本人87/confirmed、恢复290、offline291已根审；原失败01–07保留，见t660-root-verification-08.json。
- T664 actual01冻结b6af56f：真实唯一C3/A4/85复活新21、8115 9→8，8C/53/8E/新67召回首空6，全资产已核。新059全七口袋但旧manager名单屏障未69，原failed不改判；root正常关闭294。78d93c8修为当前owner lifecycle active+generation、socket guard复核，8专项/T66758专项通过。
- T666 actual01实际295新059/69/ready证实生产修复；旧坐标30,64假设与新66的30,66不符，正常关闭296。actual02已31段75、059→017→003，画布hitbox点击前挡住而failed，正常关闭300。actual03又3段75，第四pointer无HTTP/选择/待确认/新75超时，正常关闭302。各失败、正常操作和全资产独立核验原样保留，不因后续通过改判。
- T666 actual04真实23段75及003→057，NPC28 mode1唯一9B/C1→C2 `c21e021e0304`：显示30%、技巧2、基础30%、损失3+span4。当前tax100/费用2600；正常预览包含无辅助物品和双结果代价，取消零POST/A0；305恢复全资产和44、旧服务/查询/选择隔离，正常offline306。root685源/107静态/7图/553原包核验，evidence/t666-root-verification-04.json。**这是T666当时边界；后续T668已取得一次真实成功，SQL仍待。**

## 活跃任务与下一闭环

T670已root验收：696源、105静态、6截图、20原包；六宠/全部背包/金币/44技巧一致。正常宠物面板显示269/Lv16/HP0/116及三经验值、口袋1空、6/20；合成来源option认可capacity1空装备，未开服务select仍禁用。仅login/select/resync/logout，无移动/open/query/A0；原307conflict不升级。

T671冻结4e724d7实际六固定SELECT保存核验已通过，85源/数字frames/每选定字段根核；GP2825212、12背包槽、六宠含新269容量1/空三装备一致；单console正常退出、零重试，lease released。T672独立8专项及查询/输入边界复核通过。技巧SQL映射未确认，44重登已核另计；不声称全存档或崩溃耐久。证据evidence/t671-root-verification-01.json。

T673已离线验收集成18cbbf0→9260888，任务树已归档清理，仅离线三个新文件driver/专项/task。复用既有四门057→003→017→059→023、slot6/208召唤、自然21击杀与本人核心拾取/恢复；当前六宠/GP/背包以T670完整前像绑定，原已消费208+21不复用。第一个自然核心即停止，不挑sex，不发送A0/复活/服务/SQL。root独占未来实服。

T674已有限原资源验收集成1aac1a3，36私有产物已归档、任务树清理，仅接当前057实际可见18/19两名合成助手原图，私有var/t674-assets，复用kind5及np003、窄核np011，无业务授权/共享缓存写入。T675原两端已证state0/HP0合法召唤，root1fad227修三处门禁为合法u16含0，不补血/不改state/保留全部源与双证。74专项及PetUI/15互斥JS通过，独审已停工；默认01在旧SQL测试同名发现阶段失败已重命名修；02跑5488/209.004s仅一条旧revive HP>0断言失败，按原state规则修并保留死亡/容量拒绝；03在9260888干净树5505/210.182s+全部JS/缓存通过，无跳过，原失败不改判。

T676任务已停工交付32a16ec→dd46a63集成，待实服验收树codex/t676-generated-pet-cycle保留；root独占准备当前新269正常召唤/真实BD回复/最多两次057联合移动/首空0收回/一次恢复，所有实服由root独占。root T677已接269原mh137动作，14原资源专项通过、32旧actor不变、136缓存核对，默认03已通过，实际游玩仍待。

下一闭环：优先新合成宠真正可用；T676实测若改变269的HP/MP/当前坐标，T673必须改绑新的完整基线再运行。随后自然取得普通伙伴，补直接confirmed UI及随机失败结果。不得复用已消费的原208+21前像、重复旧A0、用回放冒充新实测。按完整玩家入口推进，复用已有导航/恢复证据；只有具体未知点阻挡才深入。

## 回归、工具与里程碑整理

最新全默认在9260888为5505Python/210.182s+全部JS/缓存地图 exit0，无资源跳过，evidence/t675-regression-03.json；之后T676增量18专项和journal5专项单独通过，未冒充全量复验。较早5478及T67015专项见t668-capacity-regression-01.json。容量修复112Python专项/37UI组通过，T669独立复核支持实际269fixture及原版T273容量语义。T664较早默认01三个夹具失败与修复证据仍保留；默认02 5439/全部JS通过，不重写旧报告。

导航复用原native双路径与当前碰撞，最多8未遮挡候选与实际canvas检查；最多3次严格已证未派发pointer尝试，无HTTP/pending、epoch/retry/context/motion/75/全资产不变。已派发或未知绝不重发。当前位置来自新66。

本里程碑T668已核停工、完整binary patch1b550a4→dfdb355等价集成、干净且无ignored独有产物/进程CWD，bundle验证归档后工作树/分支/附件已清理，evidence/synthesis-result-cleanup.json。接受的是实际单次经济成功、capacity修复及结果显示/恢复，不代表整个合成系统完成；直接confirmed UI、实际随机失败和更多机制仍保留。此前T664/T660/T613/T625已清理。T671同样停工、6e8abf6→4e724d7完整binary等价、干净无独有产物/进程CWD，bundle核验后树/分支/附件已清理，evidence/synthesis-save-cleanup.json。本批T673/T674有限工具/资源交付经主审、binary等价、无活跃CWD、完整bundle和36产物核验后树/分支/附件清理，evidence/generated-pet-preparation-cleanup.json；实际玩法/画面未验部分保留主库范围。当前仅root及待实服T676树；main、主集成分支保留。每个验收里程碑安全清理，不动活跃/未集成/用户成果，不推送。

T676最新增量：root18专项1.766s/T678独立18项1.748s通过；原非认证journal增加75/76接收原文，5 session专项0.112s通过，不改运动行为/不记录认证。准备固定600秒、当前269单召唤/至多60秒真实BD/两短联合move/单收回首空0/单resync/正常logout，禁止复活、NPC、战斗、物品、A0和SQL。此为actual01执行前计划；已结束且当前269为active0，后续以新归档T676证据绑定，未知结果不重发。

T676 actual01冻结ef1dc27：唯一8D/7B8F/完整BC、真实BD HP/MP0→1→2→3、两次057 owner75/pet76联合移动通过根核707源/108静态/7图/22原包。收回预览HP2后当前HP3，HTTP409且零8C/53/8E；未收回、未resync，原failed不改判。正常315/closed314、55017已停。截图269原图可见，NPC18/19仍临时标记，另查接入。证据t676-root-verification-01.json；继续从当前active宠做有限收回/恢复，不重做召唤移动。

当前短期离线执行者：T679 /root/t679_generated_recall，仅新有限收回/恢复driver+单测+自己的task，基线905eb48，树t679；T680 /root/t680_npc_wiring，仅已有NPC原图接入诊断与必要修复，基线905eb48，树t680。均无实服/Chrome/API/SQL/共享缓存权限。root负责集成、独占构建和实际收回/恢复。T676已停工树暂保留至本闭环验收后统一清理；T673新狩猎依赖完整新基线。

T680已停工并集成a38cc26→ed34f5a：实体5:18/5:19实际resource201/207，原凯利克np045/狄默亚np001，非T674的资源18/19。root已重建15NPC，18输出与private等同，40产物归档，138总缓存核对；43资源+8映射通过。首次旧缓存13导致一断言失败已保留解释。实际画面待T679同会话核；树保留至本闭环清理。

T679已停工ba3fbdd→73e1f64集成；root19专项6.230s/T681独立19项6.209s通过，无阻断。默认5544Python/229.095s+全部JS/缓存地图通过、无跳过。现在root准备冻结后独占actual01：仅新active269入图→唯一8C收回首空0→单resync→正常logout，禁止重复8D/移动/战斗/物品/NPC/SQL。现场lease和新报告为运行事实；不将315旧离线值当当前。NPC201/207同会话只看图。

T679 actual01冻结30166e4：316入图前一条BC00与新active67完整stats一致，现有self.world门禁不发owner事件；driver误要求该入图前包有owner事件而停止，未8C/未恢复，只login/select/logout。root713源/110静态/1图/13原包已核；新67证保存HP3MP3，后真实BD到4/4，全部非目标/44不变。正常offline317/closed316，58821已停、lease released。截图实际201凯利克/207狄默亚原图已可见。原failed保留；root将仅修driver生命周期起点及以本次实际4/4绑定下一有限尝试，不改生产。

T680原资源与当前057实际显示里程碑已验收；停工/完整binary补丁等价/独有40产物归档/增量bundle前置提交和内容核验后，树、临时分支、附件已清理，evidence/t680-milestone-cleanup.json。T676/T679待收回闭环保留，root/main保留。T679边界修正root21专项6.538s、T681独立21项6.562s通过；准备新的actual02，严格绑定最新316原包BD后4/4和317正常退出，不复用旧source3或重新召唤。
