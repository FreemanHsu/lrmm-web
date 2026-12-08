# T750 · 当前昏迷术原表现最小契约

共同基线d5d7310，root唯一游戏/API/SQL/浏览器操作者，当前T747默认回归待实服。只读研究任务，不建实施树。目标：把已实际可用的4lv6昏迷术从纯文本反馈推进到原动作/特效/声音；给root可直接实施的有限呈现契约。

必读CURRENT、CONTRACTS、T734怪物状态契约、T735火球视觉固定字段、T738资源/T741表现、tools现有目标技能构建及web/fireball-presentation.js。原spl135已确认两active槽资源170/171，attach第三行2/2（target），INA action第六行0/1，声音92/93；不能混淆字段。复用既有hash/源窗口，不重证技能请求/MP或T742真实正常结束。

只补尚阻碍呈现的具体未知：原客户端skill4 result1及14如何选择脚本模式；两个特效的触发/持续/45结束/对象离开语义、Y层顺序和声音释放。若不同等级所需脚本可直接静态表查则列映射，但不要展开所有级别。不能把原99尾当伤害或按本地timer判定服务器状态；不能沿火球成功效果处理抵挡。明确可以先实现的表现子范围与不确定项，原Windows对照保持欠项。

代理独占docs/research/t750-stun-presentation-contract.md和本任务文件，可用独有var/t750；不改任何生产/测试/共享文档/缓存、不提交主库、不写旧资料。不进行网络/API/SQL/浏览器/进程控制/账号或秘密配置操作。输出可复现源hash/锚点/最小字段表、事件接口和资源构建输入/输出建议，必要离线小探针结果，未验边界，独有产物清单后停止。T749另查等级协议族，双方不编辑彼此文件；如有映射结论互传摘要即可。

## 2026-12-09 只读交付，待root验收

报告已写 `docs/research/t750-stun-presentation-contract.md`，只改本任务与该报告；独有`var/t750`共24文件含探针、完整离线证据、20窄窗、早期资源探针及manifest。未建分支/worktree、未提交、未改任何生产/共享记录/cache或旧资料；无网络/API/SQL/浏览器/实服/进程/配置操作。

核心增量：spl135槽0 trigger1 ef170/action0→完成回调才创建trigger2 ef171/action1，均target/pass1/50ms步。result14改变的是槽1 active而非INA模式：禁ef171/0093，仍有ef170/0092并另加etcspl007/ef308（抵挡额外资源仅定位未构建）。成功槽0名义1250ms完成；槽1创建后前750ms隐藏、3900ms完成，非服务器5500ms计时器。原45只清skill位、不删finite动画；离开清目标列表且不触发后继。原声音走全局mixer，正常自然结束；网页失效清理保留有限差异说明。

完整离线读取得34帧223617像素，keep30共14433、白底溢出14378；研究私有函数容量扩至26帧，不放宽旧生产decoder。当前真实目标373/mh270 action2有25步、step12声音21，不能套火球419/13步/声音10。可先实现两效果+caster，目标完整pose/声音、抵挡、Windows和低等级细节列欠项。固定成功observe/context/binding及构建输入输出建议已给，不要求重跑T742实服/经济验证。

`python3 -B var/t750/probe.py`通过；EXE/反汇编pins、原资源完整解析和窄窗/产物hash复核见报告。最终evidence.json SHA256=`5f11db0f8da3bf939441171a75bd8e4e7f189c32724439c099d7e1e38ff8f214`。必要证据已嵌入报告；root归档完整var/t750后可保留目标clip/反汇编复现材料。完成交付后停止，不自行清理或继续扩研究。

root已复核并将独有原材料归档docs/evidence/t750-original-source；独立重跑证据字节完全一致，SHA256 5f11db0f8da3bf939441171a75bd8e4e7f189c32724439c099d7e1e38ff8f214。可复现工具已落tools/research_target_skill_levels.py或tools/research_stun_presentation.py；后者--output要求新var直系目录。仅原证有限验收，无产品或实服新声明。
