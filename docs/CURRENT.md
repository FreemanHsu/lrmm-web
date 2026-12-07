# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。**总目标未完成，不报整体百分比。** [功能矩阵](FEATURES.md)、[公共契约](CONTRACTS.md)、[统一进展](PROGRESS.md)。过去过程见[tasks/T444-456-current-history.md](tasks/T444-456-current-history.md)及其历史索引。

## 当前仓库与操作权

- 主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client；main保留143063a，无远程。HEAD以Git为准。配置/资源缓存可用；启动`LRMM_PYTHON=.venv/bin/python sh scripts/start.sh`，无需Windows客户端。
- 当前无自有网关或在线角色。T451正常close90/offline91后PID26057/session84720退出143，四条自有转发关闭。T452独立Probe实验已结束，最新T45203 normal close99完整login/manager/zone、offline100；wrapper退出0并清理自有转发，五端口root复核无监听。未知进程不得停止。
- root为唯一实服执行者；T451及T452三次lease均released。最新唯一施放a32f41ef-2777-496f-9e5b-ed18532f6d27已实际扣7并完成未决恢复，禁止重发；早先c63a1dd9-7564-4946-8ad5-478ad532c28f结果未知亦不得重发。旧T451正常施放9c122ef1-da21-4d50-80a6-79c52f1d50ac、T439分配、T436学习/分配及奖励均不得重跑。
- 用户授权全部测试服虚拟资产使用，无须逐项审批；仍禁止现实付费、删/重置角色、DB/规则/概率/GM写入、共享中断、无关玩家交互及公开服务。秘密仅既有helper内存输入，不进报告。

## 当前里程碑和下一步

- **T451正常回避术已验收**：source075a49e/loaded498d7be，正常控件取消零发送，唯一98，MP15→8、99成功、45开始三证确认，约2996ms网关观察间隔后45结束；正常刷新不重发，完整close90/offline91，GP/SP/其余所选资产不变。227源/76HTTP/4图核验，T453独审通过。原01预览前零98失败保留。实际原动画/角色姿态已观察；没有Windows对照、SQL或恢复声明。
- **T454实际Chrome离线音频4组通过**：真实HTMLAudioElement与原WAV，240ms开始/1725ms自然结束，移动、声音开关、连接变化及1350ms慢加载截止处理通过；78源/76静态响应root逐字核验。首轮fixture字段遗漏失败保留。只证明合成收据下真实音频生命周期，未人工听音或追加实服施法；T451的100ms单点playing=false仍不冒充实服音频通过。
- **T452真实恢复01失败**：source3f6b5bf，epoch92唯一98，MP9→10先到，旧纯模型固定初始MP比较而终态conflict，production开始重同步；驱动随后因无预期partial扣7而中止。cut=null，无自动重入；正常close92/offline93。不能证明实际扣费或MP增加来源。最终仅105×1/152×1；final_budget_verified=false源自未达cut/两次入图，不是多发98。完整原报告和events归档evidence/t452-recovery-01。
- T455失败报告独审、T456原服增长调查、T457修复独审均已完成停写。root相邻MP精确扣7修复及探针改动已落地，127相关离线项通过；T45203真实恢复已通过T458独审。保留三证/旧请求隔离，不以满MP绕开自然增长问题。
- T452四文件已集成77175d2，24离线项通过；T454已集成3f6b5bf。T451最终99预算补强22项通过，原正常报告本已唯一99，不重复消费。默认3669Python及默认Node/地图/轨迹通过证据复用；生产修改后按风险再测。

## 本里程碑清理

六套已停写验收任务T446/T447/T449/T450/T451/T454工作树、临时分支、附件已清理。完整binary补丁等价（另核T450公共修复）、29份ignored材料先逐字归档、六分支bundle验证。见[evidence/t444-worktree-cleanup.json](evidence/t444-worktree-cleanup.json)。随后T45203恢复验收通过，T441/T445/T452三套也已核完整补丁/无独有成果/bundle后清理及解除附件。现只保留main/current。见evidence/t452-worktree-cleanup.json。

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

下一闭环为E10/D03原版NPC仓库存取。T459只读客户端入口/协议，T460只读服务端存取/费用/拒绝与本地NPC配置；均无实服权、无worktree写入。root收到足够证据即定义公共模型并实现可操作物品存入/取回，不等全量仓库盘点；当前尚未发送仓库请求。

T459/T460已收束并记录客户端/服务端契约，均停写。原type3报价和打开分离，F7/F8独立仓库域，目录只有摘要，物品双域85/F8确认；已定义公共codec字段。T461唯一活跃隔离实现固定只读部署查询（5ad0d00），无联网权；T462准备独立codec与有界列表模型实现。公共session/UI归root，不开放未确认语义。

T463 root已实现独立仓库目录/详情状态，7离线项通过，尚未接API/UI/网络。T461只读配置工具与T462严格F7/F8 codec在各自隔离树实施中，公共状态由root独占，未并发修改公共文件。新仓库源8个窗口共3700B已按原ELF完整SHA复核并归档evidence/t460-storage-source.json，不依赖临时提取路径继续存在。

T462 codec c2a8b37已审集成c0575d5，11codec+既有5gameplay通过；root目录/详情状态与实际codec适配后8项通过。T461初版f5ab8e0已集成29b6a7f，13离线项通过；实际固定读取01报告invalid_reply，未接受配置，原失败保留。root独立只读prompt检查确认console已login/退出，lease released，未SQL重试。离线复现宽泛tab解析会混入命令回显且字段失败会丢已知logout，无法追溯本轮具体原因；T461正在原隔离树修复唯一结果起始标记和固定错误枚举，仍无联网权。所有仓库API/经济动作尚未开放。

## 活跃仓库子任务与文件归属

- T461配置查询03 sourcefd53c1f已成功，17源按Git及字节复核，console正常退出、lease released。配置仅057/resource84/(72,82)、111/resource89/(134,137)两行；不是当前kind5索引或运行内存证明。原01/02失败保持归档。03证据evidence/t461-storage-configuration-03.json。
- T462 codec已集成c0575d5；T464双域模型f8d8074→3c38a22、T465只读会话f965856→8ec5198已集成，72仓库离线检查通过。四个任务都停写，无独有var，保留到完整仓库里程碑验收。
- T466 tree t466/base8ec5198：仅storage_purchase.py及对应测试/任务文档，开仓纯双证确认模型，不发包。
- T467 tree t467/base8ec5198：仅storage_item_session.py及对应测试/任务文档，物品存取会话，继承已交付StorageSession，不碰公共文件。
- root独占公共CONTRACTS/standalone/client/API/dispatcher/state/SSE/UI、StorageState与实服；正在接仓库正常地图入口。当前游戏offline100，无仓库游戏请求或新资产消费。所有agent禁止实服/API/SQL/进程/缓存操作。

T468公共接线实施中：正常仓库面板和F8/85生产适配已写，首个普通5904存取候选复用T378配置、T469原字段证据。T467 7d4fc0a→dc76196、3a46cd5→6161e09已主审集成停写；T466 9376ece→1f782b6已集成停写；T470 tree t470/base1f782b6独占storage_purchase_session.py及对应测试/文档，仍离线实现。root单独维护公共文件和UI。T468真实Chrome离线4组通过、生产存取集成10项通过；失败及修复记录见T468，不冒充实服。

T470 8417e2f→d2685be已集成并停写；root已接完整仓库read/item/purchase API和正常UI，新增经济预览取消与唯一确认。实际Chrome04离线5组通过，02/03页面加载超时零API失败保留；最终默认检查正在var/t468-storage-final-default.log执行。仍无实服仓库操作，所有任务树保留待本里程碑验收。下一步单一root操作权下正常仓库开通/存取与重登/持久化验证。

最终默认检查sh scripts/test.sh已完整退出0：3857 Python/112.606秒及全部默认Node、资源、地图、轨迹通过，无资源跳过；见evidence/t468-regression.json。实际Chrome04的5源与75实际静态响应逐字核到728016e，截图已主审，见evidence/t468-root-browser-verification.json。只证明离线实现及回归，实服仓库尚待T471。

当前自有网关已由root启动：PID44012，cwd主库，session14012，loaded commit79dc9c84aaf1a7da4b9ae85c2bffd6b1d8dd97b6，全部gateway/*.py与该提交逐字核对。启动前五端口空闲；新实际GET确认offline/epoch100/connected=false/ready=false/world=null，尚未登录或发仓库动作。唯一root操作权reserved，登记var/t471-root-lease.json；禁止其他agent调用API/SQL或重启。T471在独立tree t471/base728016e编写正常Chrome验收驱动，离线；T472只读研究已收束，原库账号共享归属及字段记录见任务/证据，未执行新SQL。根assets-manifest.json存在（不是web子目录）。
