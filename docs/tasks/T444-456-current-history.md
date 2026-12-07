# T444–456 接续前进展原文（历史，不是当前运行状态）

# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。**总目标未完成，不报整体百分比。** [功能矩阵](FEATURES.md)、[公共契约与授权](CONTRACTS.md)、[统一进展](PROGRESS.md)。本批历史见[tasks/T394-407-current-history.md](tasks/T394-407-current-history.md)，以及[tasks/T409-415-current-history.md](tasks/T409-415-current-history.md)，更早沿其索引。不要把历史运行状态当现在。

## 仓库与运行

- 唯一主库 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`；main保留143063a，无remote/适用AGENTS；实际HEAD/改动以Git为准。
- 当前无自有运行网关或在线测试会话。T451自有PID26057/session84720已在正常close90/offline91之后停止，session退出143，四条自有回环转发随启动脚本退出；root复核五端口无监听。实际关闭快照为var/t452-offline-owned.json；var/t451-offline-fresh.json是初始offline87，不能混用。
- T451操作权已释放（var/t451-root-lease.json），唯一回避术request9c122ef1-da21-4d50-80a6-79c52f1d50ac已执行，不重做。T452恢复驱动与T454离线音频均已交付并停写，root审查集成后单独取得恢复实验操作权。旧T439唯一1SP、T436学习/3SP与奖励已执行，禁止重复。
- 正常启动 `LRMM_PYTHON=.venv/bin/python sh scripts/start.sh`。配置/生成缓存可用，不依赖Windows客户端启动；不公开服务、不重复迁移。实际浏览器工具用`.venv/bin/python`，系统python缺Playwright。

## 当前角色与资产

**arlen1707**：最新T407 epoch57，2026-12-07 11:13:37–40 UTC，slot0/type0/lv200，111/(176,116)，GP4172224835，HP39543/39543，MP915/915，free_points0，四属性1116/907/716/705。20背包/11装备/8宠（3出战+5口袋）。全字段与原宠记录保存在T407报告，不凭旧摘要猜新状态。

- 普通3704背包18×**985**，T398唯一消费后本次正常重登所选字段一致；9004×1装备6（option8/10，synergy194/24，duration0）、背包19空及GP亦一致。本次零BB/零资产操作，仅login/select/logout。
- 其他已知物品6162槽5×1、107槽6×3、170槽10×1、806槽17×1未用；装备11合法9485有时效，协议装备0..14，不能裁成1..10。其他时效/宠物保存语义不由本次有限核对宣称完成。

**专用1707120701**：本批未操作，最后T384 epoch47，uid1/slot1/type0，serial7716319698333339649，057/(107,108)，lv1/HP16/16/GP275，无出战宠/装备。11背包：0=8326×1(duration10800)，1=8593×99，2=8115×9，3空（5904已售），4..6=5905..5907，7/8=5908，9/10=5909，11=5910各1。六口袋：0=208lv16variant0 HP121/121 MP35/35；2/3=208lv16variant1 HP126/136；4=327lv38variant1 HP717；5=278lv35variant1 HP514；19=341lv38variant1 HP689，均无装备。T248奖励墓碑b3162d4e-a9ee-4fa7-85f2-18b4a65e124f不重领；806购买/8115复活均已执行不重做。

**新专用1707120702**：最新T451 epoch90，057/(92,112)，lv6/HP22/22/MP9/15/GP9000/free24/SP1（本轮15→8施法后自然回复9），stats=[0,7,5,5,5,3,3,1,5,0,22,9,22,15]，称号1，无装备/出战宠/任务；回避术skill1等级1/累计4SP。12背包：0=8326×1(duration10800)，1=8593×99，2=8115×10，3..6=5904..5907各1，7/8=5908，9/10=5909，11=5910各1。六口袋宠均variant1：槽0/1/2=208lv16 HP122/131/121；槽3=341lv38 HP606，槽4=327lv38 HP699，槽5=278lv35 HP610，各HP=maxHP，原完整记录在报告。T429真实10段移动→383原菜单取消零发送→唯一奖励/130→057→正常下线→独立正常重登保存通过，旧两角色完整02仍不变。角色独立journal唯一墓碑a33bb9a7-fee3-45cc-9ad6-5eafbbf73fc3已严格校验并与实际public逐字段一致，旧slot1journal原字节未变。T419力量分配216d170e-27f8-4b0a-a4b4-2c4faf6fbf41保存复用；T410创建journal不可重发，三槽占用。

## 当前实现、证据与未验边界

- **成长分配已接正式角色/Y入口**：ce4f4db，T400纯模型/T401UI/T402会话及root T403。单次BB03 index1..4、真实BC P→P−1，完整预览/取消/共享锁/旧epoch隔离，不本地预测属性。B6/B8自身成长投影及pending冲突已接。T406修复切图最新未决收据丢失，9fae5b9；独审复核通过。
- **默认回归3300 Python/102.072秒，全部默认Node/地图/轨迹通过，无资源跳过**：[T406结果](evidence/t406-regression.json)。覆盖恢复修复与T407工具；不等于实服分配验收。
- **T405真实Chrome159离线合成9组**：正常角色控件、取消/单次意图、消息先于HTTP、B8、历史/旧流/共享锁/390px通过；root核62源/61实际HTTP响应/5图，原报告SHA2d1896fe9bbaf31136b3cdc546fe5c476ec1070374f53ed301fbb3aef047bcc8。[证据](evidence/t405-growth-browser-01/README.md)。仅合成前端。
- **T407真实角色入口/零点与保存有限核对通过**：source/loaded04ecb1d，root核123源/63实际HTTP静态/2图，只有login/select/logout，四属性/HPMP/自由点显示服务器值，零点禁用与Y正常；3704×985保存及9004/GP所选字段一致。原report SHA1162a34c207421c6c23f9a5c10a62be1fd58eabd877ceacfadc4adf4ea70de84。[证据](evidence/t407-growth-entry-02/README.md)。01系统Python缺Playwright在登录前失败、零POST，原报告保留。
- **真实成功BB与正常保存通过T419**：source b511792/loaded43e1551，唯一BB、匹配BC/current receipt、正常Y取消与确认、二次正常登录保存；root核各173源/64HTTP静态和4图。请求216d170e-27f8-4b0a-a4b4-2c4faf6fbf41，不重发。实际断线未决BB/拒绝/死亡/四属性机制全覆盖与SQL仍未验。
- **已验旧闭环直接复用**：T392普通9004穿脱/刷新/原包、T394所选SQL、T395有限重登（原failed保留）；T398受伤单瓶37741→39543/986→985及T013恢复；T379出售/T383SQL/T384重登；T354卷轴/T359召唤收回与105秒静默/T370SQL。详情沿历史，不为补图重做资产操作。

## 活跃任务、归属与下一步

- T427–429正常奖励里程碑已主审：角色独立journal/注册表、非零GP/SP首次前态、原NPC和真实随机结果、重登保存通过；主基线d94d290/loaded777ad87。三报告各203源、72/72/70实际HTTP静态哈希、五图已核，原grant01移动前零业务失败保留。见[T429独立核验](evidence/t429-root-verification.json)。没有本轮SQL、故障注入或崩溃耐久声明，重复领取仍未接入。
- T427默认3461 Python/113.318秒及全部默认Node/地图/轨迹通过，无资源跳过；后续仅驱动点击修复新增实际pickAt oracle定向15项通过。T430只读独审结束，未证实原第一次点击具体截获对象，不将假设写成实测。
- T425已集成、主cache/manifest补130实际已见8种怪物（合计15种），原像素/方向/动作引用4项root检查通过，无跳过；T429真实正常页面已查看8atlas加载，Windows动作时序/全资源仍待。
- T436正常267学习回避术→I面板3SP→独立重登已主验，T438只读独审通过；当前继续未决分配的真实断线恢复，T440只读确认回避术实际生效方式，不重复已验消费。
- T429子任务和T430独审均停用；T429工作树干净、无ignored/untracked、原82f743e与集成eef657d完整binary补丁等价；分支bundle已验证，任务树/临时分支/附件已清理。保留main/current。此前T427六套已清，不重复清理。

## 授权和里程碑清理

用户已明确允许测试服**任意虚拟资产使用，无需逐次审批**；不包括现实付费、删除/重置角色存档、DB/服务端规则概率/GM写入、共享中断、无关玩家交互或公开服务。凭据只在既有helper内存/输入流，不进stdout/argv/报告/截图。原目录只读研究。

**T427里程碑已清6套：t419/t421/t422/t424/t425/t426**。T425含manifest共64档案文件逐字归档，63payload hash复核，六分支bundle验证；附件已解除。保留main/current及本批待实服验收t429。[清理证据](evidence/t427-worktree-cleanup.json)。

**T416里程碑已清7套任务工作树/临时分支：t410/t411/t413/t414/t415/t417/t418**。全部停写、工作树干净、原提交与cherry完整补丁逐字等价；T417全部20份var先归档；bundle已verify。保留main/current与活跃t419，不推送、不改历史。[清理证据](evidence/t416-worktree-cleanup.json)，bundle `var/milestone-archives/t416/accepted-task-branches.bundle`，附件已解除。更早T403清理沿历史记录。已清任务成果仍在主库，整体功能真实验收缺口不随清理消失。

### 当前里程碑 T431–438

正常学习和单项SP分配已验：source e5539d7/loaded6ac6e91，实际NPC5:30/resource267原菜单1→53→72→82→121，201预览取消零发送再唯一确认；46/BE/49及匹配A7，GP12000→9000、skill1 level0；I面板3SP取消零发送再唯一48、47/46确认level1/allocated3/SP2。epoch76独立重登所选完整资产与成长保存，旧两角色完整02不变。六图root已查看，各212源/72HTTP哈希已复核，T438独审无阻断。[主核验](evidence/t436-root-verification.json)。这是正常路径子里程碑，未决断线、SQL、完整技能范围不冒充完成。

3520 Python及全部默认Node/地图/轨迹、T435实际Chrome159合成9组、T437会话独审已有证据复用。T432/433/434/435/436五套任务树/临时分支/附件已清理：完整binary补丁等价、干净无独有未保存成果，32份ignored产物逐字归档，五分支bundle验证通过。[清理证据](evidence/t431-worktree-cleanup.json)。保留main/current和活跃T439。T438/T440只读任务已停写；T440确认回避术为主动持续效果，后续接MP/99/45开始结束，不能借自疗HP确认。T439后续已实际验收，见下节。

T441/T442均已交付集成，实际状态与后续见下节。

### T439 恢复主验与回避术后续

source8e0d1e6，epoch85唯一1SP先收到46，SP2→1，而47尚未被production接收循环解析/应用、原技能allocated3；此处abort/raise终止本次缓冲循环。自动epoch86入图allocated4/level1/SP1/GP9000及其余所选完整资产一致。旧请求始终unconfirmed/prior_session且result=null，未被新66倒填，迟到计时器未重发。正常close86/offline87。root核220源和report/cut/events，T443独审通过；原01因停止gateway一并关闭forward导致登录前失败、attemptfalse，原件保留。不能排除47已在内核或reader缓冲，亦非SQL/浏览器/崩溃耐久。见t439-root-verification.json。T443发现工具cleanup后未再assert预算，root补最终预算检查并23项定向通过；本次最终原计数已为唯一48，不重复消耗验证。

T441纯45/66快照模型已集成e350c6b、17项主验通过，尚待生产接线和实际技能生效验收，保留任务树。T442固定查询实服已通过：skill1/lv1为7MP、3000ms持续、5000ms共享冷却、effect1/positive1/targetRangeClass0/effectingStat0、两关系字符串t1110000；报告SHA0dca5cf1a92a818b6e816da74f3d0bdb9edf5391f2a660b14a6ffe31bfeb32f8，不宣称运行内存配置读取。root纯SelfEvasion三证模型7项通过，effect0按原45忽略语义不作为可确认profile。

下一工作T444：将45与完整66效果模型接生产状态和I面板，固定回避术self请求/MP+99+45确认/自然结束/重连，保留原治愈术。旧正常学习和SP实服证据直接复用。T443只读独审已停写；当前T445会话、T446正常I面板和T447有限原资源表现三短期agent活跃，均隔离worktree/基线bfa2ffd且无实服权。root独占公共接线/私有98发送/最终验收。T439/T442已主验且停用，本边界两套任务树/分支/附件已清理，三提交完整补丁等价与bundle已核；唯一ignored为有tracked源码的105份可重建pyc，无独有证据。保留main/current与T441待接线验收。见evidence/t439-worktree-cleanup.json。

T444生产效果状态已接bfa2ffd：66完整尾表与45权威增删、断线未知；5效果会话+8 entry+4Standalone定向通过。新增固定self-evasion私有98发送并与原heal共享写锁身份保护，22 transport+20 codec+27 heal会话通过；尚无新cast API或UI，因此未开放回避术实服发送。当前仍无运行网关/在线角色，等待整合T445/T446后统一回归和重载，不将disk代码当旧loaded代码。

T444接线前默认回归基线a8b3bc4：3605 Python中排队治疗测试7子项失败，定位为fixture只绑定公开方法而漏绑新增私有helper；补绑定后原5项锁/零写断言通过。初轮不能记全通过，接线后再跑完整回归。默认Node/地图/轨迹单独全部通过，没有资源缺失跳过（日志skip字样为像素语义测试名称）。原日志`var/t444-default-before-cast-01.log`、`var/t444-queued-guard-fix.log`、`var/t444-default-node-01.log`。T447基线a8b3bc4，生成资源仅其独立var目录，不写主cache；task tree `/Users/jun/.codex/worktrees/t447/lrmm-web`。

T445原16a9b00已审查集成21f8912，T446原d4d12ea已集成6e24a76，二者停写、保留待闭环验收；root公共API/状态/SSE/正常I入口与共享锁接线中。T447独立表现资源仍活跃，T448新上下文只读复核会话。尚无新实服cast。

T444接线后基线0a9d267：3669 Python/110.334秒全部通过；Node首轮装备paint-group fixture缺新增SelfEvasionUI实例，root补真实实例并增加回避flight共享门禁断言，两相关fixture同步修正。随后默认Node/地图/轨迹用sh -eu独立全部通过，无资源跳过；新增22 UI组及effects transport另通过。原源/6项资源检查通过，主cache两新生成文件与T447原产物字节一致并先行归档到var/milestone-archives/t444/t447/assets。见evidence/t444-wired-offline.json。当前T449表现模块、T450正常页面合成浏览器、T451有限真实驱动三个隔离agent活跃；root独占实服，尚未施放。

T450正常Chrome03合成六组通过，发现并修复heal选择未及时更新兄弟按钮（root0f53d71）；原01失败保留，02放宽可见断言只诊断，03严格通过。root另修关闭I后heal旧选择文案。T449表现模块fedce64已集成c28b02d，20组含真实pin资源检查主验；目前root已把原ef413/WAV88接地图、动作、声音开关、移动取消姿态和连接失效清理，正在对新公共接线做浏览器回归。成功99尾只记录零值布尔诊断，不暴露未初始化拒绝值；65会话API项通过，新增测试首轮错用了wire帧而非事件容器的fixture错误已修并保留日志。

当前任务：T449/T450交付并停写，root主审与新地图表现回归中；T451唯一活跃agent仅隔离离线驱动开发，没有实服权。T447两原产物及T450含01失败/02诊断/03严格通过的完整tar均已归档，任务树仍保留待当前闭环验收。root原资源full-source及所有6项资源/20表现组通过。

root最终Chrome地图表现04六组通过，生产498d7be、76源/75实际HTTP逐项核验；合成确认确实触发action3/原特效正常canvas5次绘制，动画结束不改变权威效果，旧entry不重播。原root01本机端口权限失败、03静态连接重置初始化前失败分别保留；02与04通过。canvas单图未带红横幅且HUD写真实服务器，已在归档README醒目标为合成，禁止当实服证据。最终默认Node/地图/轨迹及22UI/effects transport定向通过。

T45102真实正常闭环主验通过：source075a49e/loaded498d7be，epoch90唯一request9c122ef1-da21-4d50-80a6-79c52f1d50ac，MP15→8/99/45三证，网关观察2996.268ms后真实45结束，GP/SP/全部其他所选资产不变；正常refresh不重发，close90/offline91。227源/76HTTP/4图核验、T453独审通过；01预览前input焦点零98失败保留。原图/动作已实际观察，WAV加载但100ms音频playing未观察，不记声音通过；无断线/保存声明。见evidence/t451-root-verification.json及run02 README。当前T452仅离线未决恢复驱动和T454仅离线原音频Chrome两个agent活跃；T453已停。
