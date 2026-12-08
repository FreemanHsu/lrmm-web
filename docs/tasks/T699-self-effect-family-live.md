# T699 有限正常自效果流程（离线交付，实服待root）

隔离基线8d8694b；root唯一实服、Chrome、SQL、网关/进程、配置和共享缓存操作者。此任务只实现与离线检查，不运行实服，不继承或执行T691购买driver。复用OwnedSession正常登录/精确一次写入守卫/快照/退出；新增extra_sources参数保持旧调用兼容，冻结包含本driver、专项、T691完整基线/rootproof和当前配置证据。

有限流程：自有slot2/1707120702，fresh entry完整核对T691 actual03的326恢复资产（报告SHA ba75545f51a8ed91b2b609f2136132e13a4301949fd4da64d723d903a3138d98）；当前位置与epoch取本次权威值，不沿旧编号发操作。六宠全部口袋、GP2815212、HP59、MP15/15、skill1lv1/allocated4/SP10、背包12=3705×1和完整44/其余物品/宠物14stats都核对。不移动，不NPC、购买或战斗。

正常I控件分配4SP一次，要求47/46与完整技能变更确认skill1lv2/allocated8/SP6；新下拉1:2预览取消零POST，再一次12MP施放。MP/99/45三证及新kind=self_effect确认后，必须收到当前本人真实45结束包，不能用配置3000ms定时器冒充结束。20秒只限制等待。随后当前MP低于15才从正常背包使用原槽12一件，要求85删除源和BD补至15；自然已满则不消费、不重施法，记录正增量欠项。一次/resync核对完整技能/SP/余量/GP/所有非目标资产和新epoch业务发送计数归零，正常退出。顺带截图当前地图/NPC/小地图与技能面板，截图存在不替代root目视检查。

每阶段核对zone发送预算；epoch意外变化、未知/拒绝/冲突结果或资产前像差异立即停止后续业务写入，finally仍正常关闭自有连接。报告保留失败和非认证接收记录；45/46原样，47/4A每行未定义末4字节及99未定义末2字节由root网关验证后清零，并保留显式redactions元数据。opcode/长度不变，只解析已定义字段，不称完整原包。98身份尾保持私有，不进入报告。root执行前必须补既有非认证capture接收白名单45/46/47/4A/99并核源码冻结、网关PID、fresh epoch；本driver不改standalone或配置。缺实际技能原包会停止后续操作。

仅覆盖代表skill1lv2，不能宣称24级全部族实服验收；拒绝、同槽覆盖、随机结果、partial-cut、保存SQL、Windows/完整视觉均未验。root审查后以新var目录及明确--execute/--gateway-pid运行。默认import/help不启动Playwright或联网。正增量自然回满可记部分完成，不创建第二次施法预算。

离线交付检查：`python3 -m unittest discover -s tests/unit -p test_self_effect_family_live.py -v` 六项通过（源前像/全部非目标资产、唯一目标变更、epoch变化停写、阶段与恢复零业务计数、真实当前本人45结束、额外源码漂移与退出）；共享`test_live_owned_session.py`五项兼容通过。`--help`通过，未启动Playwright或联网。未跑全默认/实服，不将离线检查计作真实技能验收。

根审增量：T698发现脚本把合法空心跳zone:send:None算作新业务包，跨30秒会误报；root按client.send/heartbeat事实仅排除这个空包计数，另核非负/同epoch单调。所有真实opcode仍精确预算，新增离线专项。网关已启动但尚未登录，改动仅driver/专项/记录，生产源码未变；实服按修复后提交冻结。

实服actual01已验：冻结a37f24d，Chrome159，328 fresh与T691基线一致；唯一48分配4SP→47/46：skill1lv2/allocated8/SP6；取消零POST，唯一新入口98→MP15→3/99/45，真实45结束且MP自然3→4；唯一84使用原bag12/3705×1→85源删除、BD MP4→15。329完整66/68/4A/46恢复，GP2815212、其余12物品槽、六宠完整成长/装备/14stats和44保持；新epoch48/98/84发送为零。正常offline330、closed329，一zone，retry1；自有78443网关/78435wrapper与转发已停，lease01released。共7POST全200，零移动/NPC/购买。

root独立复解脱敏技能字段、66/68/44与完整资产通过tools/verify_self_effect_evidence.py，证据t699-root-verification及t699-self-effect-actual01。root目视实际self-effect-confirmed截图：正常I下拉回避2级/12MP、已确认三证/当前生效、SP6与升级结果；地图新NPC原图、小地图可见。未声称2级动画完整、24级全族、Windows对照、SQL保存或未决切断。余下MP药已消耗，不重跑本driver或旧T691购买流程；当前新状态须以329参考核对。
