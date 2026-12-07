# T254 — root首次奖励实际验收调度（限定闭环已验收）

冻结代码3041bb8；默认1958Python+全部JS、独立业务/工具审查、实际离线Chrome08已通过。操作权持有root，配置测试账号（数据库uid1），仅专用slot1角色1707120701。其他agent没有游戏/SQL/console/进程权限。

目的：加载新网关，执行T248唯一正常首次奖励+正常退出+被动重登+正常退出；正常完整报告后T250固定只读存档核对。若首次工具失败，不重跑领取；只按实际journal及已保存意图使用T251观察。停止条件：已正常退出且证据核对，或遇外部阻塞/资产差异并保留全部证据。没有购买/消耗旧物品或复活授权扩张。

操作前：已知自有旧网关PID42453/PPID42447/session18882/cwd本仓库、127.0.0.1:18800；最新GET为offline5/retry0/close4完整login+manager+zone，worldnull，无奖励能力字段。旧loaded c4只沿启动记录；停止前再次原子顺序核PID/cwd/监听及当前GET，只有完全一致才TERM自身Python，让脚本退出清理自有SSH通道。禁止停未知进程或争抢端口。

历史专用角色空前态仍T216-02，不能作本次事实。T248须当次核130/(134,157)、空资产/43、称号0、NPC383和原菜单、当前可用candidate；任何偏差不发送。旧slot0完整02保护摘要仍核，不宣称旧完整资产重验。新进程PID/源码摘要、当次初态和最终资产随后补记。

已严格复核旧PID42453/current offline5/close4后仅TERM该Python，session18882退出143，自有脚本清理后五端口均无监听。按scripts/start.sh启动新网关：PID54500/session46490，127.0.0.1:18800，加载3041bb8fa927e84d8a9a4b8fd8fdd681b5a4ab6a。01:20:37 UTC GET初态offline1/retry0/last_close null（既有T186创建水位），starter_reward revision1/operations空/storage_fault false。摘要var/t254-reloaded-gateway-state-01.json；T248当前源digest 0b407c5f56ea9036a1c7ce8f01ed587cf9be9332fa4d91ee408435aff06ebca5。root继续持有唯一操作权，下一动作仅T248一次工具执行。

## 首次实际结果及工具缺陷
T248-01确实发送一次奖励（request_id b3162d4e-a9ee-4fa7-85f2-18b4a65e124f），源epoch2→跨服目的地epoch3。12物品槽/6真实宠物记录/称号1，目的地057/(93,111)、gold0，postcondition visible_targets_match。实际5POST为login/select/open/reward/logout；没有重登或SQL。
原报告var/t248-starter-reward-live-01/report.json状态failed，失败stage logout：错误使用单地图关闭规则；其ended_offline=false及cleanup_error不是实际网关事实。随后root只读GET证实offline4/retry0/worldnull，last_close epoch2 complete=true roles login,manager,zone,zone，摘要var/t254-after-grant-close-01.json。原失败报告不改写，首次奖励禁止重跑。
8326初始duration10800；其余奖励尚未使用/装备/转移，6宠未复活。新角最新SQL仍T200历史，重登和新存档检查待做。root继续独占操作权；T255修关闭工具、T256修SQL证据入口，root修T251只观察预检。生产网关3041不变。

## 修复集成与离线回归
root复核T255关闭实现及新14项，连同T248/T249/T251共50项通过；T257独审5个反例对应工具缺陷，root修复后通过。T251现在显式接收前次close epoch/Zone数，分别记录已加载gateway commit及当前工具commit；初始和最终journal元数据绑定当次关闭epoch，退出前后审计保留的包计数。
默认回归var/t254-257-integrated-default-01.log：1984项Python（31.695秒）及全部配置JS通过，没有资源检查跳过。该次运行包含T256恢复模式前五新增tests；若随后新增main集成测试以其定向补验记录为准。
原始T248报告SHA f372110ffba8e92a63dc615fe1b59e5f2952ad4ddf840ea491050dd0c23cef38；root逐一核对265历史源码（对应3041 Git字节或缓存）/51资源/2截图，原字节归档docs/evidence/t248-starter-reward-live-01。已查看预览/目的地本人面板，未出现秘密；截图不是原客户端视觉对照。

root后续完整审查T256双报告链及T257反例测试；最终定向66项（T25514+T25122+T2575+T25625）通过，var/t254-257-targeted-02.log。所有subagent已停止修改。01:32:56 UTC最后实际GET保持offline4/close2完整双Zone，PID54500 cwd本仓库、只监听127.0.0.1:18800均再次核实。下一实际动作仅一次T251观察；生产仍3041，工具冻结新提交后明确分开记载。

## 被动重登实际通过，SQL检查遇工具失败
ade53071c847508c14a75339bac6ad1a17cf616b冻结后T251-01实际Chrome仅login/select/logout，offline4→online5→offline6，完整close5/login+manager+zone；原目的地和本次新reentry均visible_targets_match，公开完整状态与新journal snapshot逐项匹配。057/(93,111)、gold0/称号1、12物品槽、6宠稳定；无NPC/奖励/移动/消费。报告SHA0dd81328da7160d412dc816460de853f8815ee6178b27d210eb6f4524379577f，root269源/60loaded gateway字节/49资源/1图复算及验图，归档evidence/t251-starter-reward-observe-01。加载网关仍3041，工具ade5307。
T250-01原13固定SELECT尝试在第4 schema_u_hench_1失败：共4条派发，前3结构查询正常退出；尚无counts/asset data查询。报告泛化inspection_failed、console_logged_outfalse，不可称保存失败或成功。9次offline6/close5采样稳定，原报告SHA c6918784e682336b5bd829af9ae61bb3c7944ee341b8f6c6a0e1ad40100fb34d，归档evidence/t250-starter-reward-save-01.json。
root T259仅发空行分类确认遗留shell，再在root独占操作权下重新核shell后发一次exit，已确认login。原始console文本不输出/归档；两个执行版本逐字节SHA与报告核对并保留。T260补白名单诊断及driver/observer提交分离，不因只读工具修复重复登录。T258并行静态研究复活费用，未实际复活或9F。

T260诊断修复与T258有限静态研究已交付并经root审查，所有subagent停写。root45项定向（driver30、console3、费用12）通过，完整默认2006Python（34.791秒）+全部JS通过，无资源跳过，var/t258-260-integrated-default-01.log。后续SQL仅另一次有界只读检查以取得白名单诊断/数据，不重登；T251原ade5307观察源必须仍逐字节一致，生产loaded3041不变。

## T250-02与T261传输修复
ca1fbac冻结后T250-02仍在第4schema_u_hench_1失败，白名单诊断：stage=query、console_timeout、received_bytes1429、last_promptother、query_donefalse、SQLerrornull。9次offline6/close5不变；root277历史源指纹按ca1fbac Git/缓存复验通过，原报告SHA ce1638de9bbac779b4470005cac881a45368ffe4e58988ef4affe20df658b23f。不能认定SQL报错或资产变动。
T259-02只发空行识别本次自有shell，随后再次确认并唯一exit，回login已确认；源码/两个报告按字节归档evidence/t259-reward-console-recovery-02。未中断服务/写库/重登。
T261把固定SQL放入短片段变量、逐段marker确认，关闭echo后READY握手再读密码，恢复TTY后才执行最终短mysql命令；SQL13条及一次预算保持不变。root57项定向通过（driver36/model18/probe3），另本机Bash实际重组全部13条SQL逐字节一致且没有执行SQL，var/t261-root-bash-assembly-01.json；不是实服已修复声明。

## 第三次读取与既有同类记录
0d192f0工具实际T250-03在01:50:45–01:51:18UTC完成表结构、counts_before及hero/item/hench数据查询，至第11 data_u_hero_quest的SQL完成code0后logout等待超时。诊断query_done/command_sent true、echo disabled/restored true、last_promptother；23次offline6/close5稳定。失败路径按原策略不发布局部rows，不能称完整存档核对通过。原报告SHA c14ed220a34eab1d0ef56e64a3b812fb6a784708e88a5a1aa458e51e4d4aa6d8保留。
T259-03扩展固定失败前提，仅空行分类，返回unknown/1byte，未发exit或控制信号/服务命令；当前console是否回login尚未证明。执行源码及报告归档evidence/t259-reward-console-recovery-03。
随后按关键词定位已有T195同类第11会话后prompt消失记录及已实测通过的7查询分组方案。getty respawn节流仍只是候选解释，不宣称诊断已证。T262独立任务将5个metadata查询合成一个严格固定SELECT，降低总会话数13→9，每组前后门禁/正常退出保留，单行仍走T261短片段；不重启共享服务，不修改服务端规则，不重登或重发奖励。

随后T259-04仅再次发送一行空行，已观察login/92B/commands_sent0，确认console自然可登录。没有服务重启、信号、init设置或额外exit。03/04及执行源码同目录保留，不能据此把getty节流候选写成已证根因。

T262最终root59项定向通过（var/t262-targeted-02.log，7.141秒）；早跑编辑中11失败日志01保留。root复算新的8条不变SELECT SHA与实际T250-03逐项一致；全部9条用本机Bash重组逐字节一致（无mysql/SQL执行），evidence/t262-root-bash-assembly-01.json。分组schema唯一新查询，65字段/LIMIT66、所有原校验保留。冻结后只做第四次有限只读，不重登；T251原观察仍有效，来源字节不变。

## 最终只读核对与限定验收
2026-12-07 01:59:58–02:00:20 UTC，23bc840338ada798ab9eb886790afa51ad2ddc42工具完成T250-04全部9SELECT/正常console退出，20次offline6/close5一致；selected_fields_observed、selected_fields_match=true、inspection_complete=true。源digest bc7005b15ae316bbe8bbbadfc0ba70d132a6c05756beeaa1d3970a2dcba51a1b，279源起止一致且root逐项核对。原字节归档evidence/t250-starter-reward-save-04.json，SHA5b2ab1911e4619aec3187aaee767fb0ce79f5b10fbe0178c2e1d3135bd25745e。
五表counts前后hero1/item12/pet6/quest0/skill0；已映射物品/宠物/hero字段与T251实际新重登相符，differences=[]。hero称号1/map57/(93,111)/revive_zone_idx57/gold0；未使用8326背包duration10800单独核对。六宠真实记录保持，未复活/召唤，奖励未使用/装备/转移。此为partial_field_observation，不是保存队列原子性、崩溃耐久或全部字段验证。
root审阅T263独立审查并接受限定结论。原始SQL行、姓名判等位、table元数据原行未归档，不能补造或称独立完整重放；宠名、部分基础属性映射、wire永久身份及其他时效未证。revive_zone_idx57只为读取时数据库字段，不是实际死亡复活。T248原工具failed及T250前三次失败均保留，不改写为通过；生产网关仍loaded3041。
最新root只读GET 02:02:58.479148 UTC保持offline6/retry0/readyfalse/connectedfalse/worldnull，close5完整login/manager/zone，归档evidence/t254-final-offline-01.json。本限定闭环验收完成并释放root账号/console操作权；无遗留自有console。新真实操作须重新登记、核验当前状态。整体F07与完整客户端仍未完成。
