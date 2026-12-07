# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。**总目标未完成，不报整体百分比。** [功能矩阵](FEATURES.md)、[公共契约](CONTRACTS.md)、[统一进展](PROGRESS.md)。上一阶段过程与完整旧资产记录见[tasks/T459-478-current-history.md](tasks/T459-478-current-history.md)，更早索引在该文件中。

## 仓库、授权与协作

- 主库`/Users/jun/Repos/lrmm-web`，当前`codex/1707-complete-client`；main保留143063a，无远程。HEAD/未提交修改以Git实时状态为准，不回退。配置和生成资源缓存可用，无需Windows客户端运行。
- 所有测试服虚拟资产使用已获长期授权，不再逐项审批。仍禁止现实付费、删/重置角色或存档、DB/规则/概率/GM写入、共享中断、无关玩家交互及公开服务。秘密仅既有helper内存使用，不进证据或提交。
- root唯一实服/API/SQL/进程/缓存执行者；短期agent只在独立树内执行有限离线任务。交付先待验收，主审后顺序集成。优先可玩完整入口/权威结果/异常闭环，复用可靠证据，不为绿色整报告重复已验证经济动作。
- 每个有限里程碑清理停写且成果已审/集成的任务树；完整补丁等价、独有产物归档、bundle核验后才删。保留活跃/未集成/用户/main/当前分支。

## 当前运行与单一操作权

- 自有普通网关已为T483启动：PID57817，session42991，cwd主库，loaded source5326b35，loopback18800及四个自有SSH forward。实际GET为offline112/retry0/world=null，fresh last_close=null/zone_connections0；尚未登录。
- 最新真实T482终态**offline112，world=null/connected=false/ready=false**，normalclose111完整login/manager/zone；持久registry epoch112/ready已核，wrapper退出0。唯一游戏lease released：`var/t482-root-lease.json`。request532dc2ce-f98a-431b-ad0d-d17a1b4dec64旧receipt仍unconfirmed，当前资产已核，**不得重发**。
- T47502单fresh console固定11SELECT正常logout已确认，SQL lease released；没有控制台操作未决。所选保存证据仅对应T477之前的bag3有5904、空仓库，不能当作当前留库状态的新SQL证据。
- 不停止未知进程或争端口。下一Probe从最新offline112/close111开始须root核实际证明与持久epoch；恢复普通网页时按现有start.sh启动，不依赖原Windows客户端。

## 本里程碑已验收的有限事实

- **普通5904正常存取**：T47101 sourceeceff69/loaded79dc9c8，专用slot2 epoch101，四次真实移动/75，5904背包3→库0→背包3各一次，F8/85双证confirmed、预览取消零POST、关闭/重开目录一致。仓库原已开通40/40、空物品/宠物、存金4200000000，GP9000未动，无购买。原整run硬reload超时仍failed/refresh，完整报告五图保留。根核验evidence/t471-root-verification.json。
- **正常硬刷新接回**：T473布尔sessionStorage意图→GET config/SSE/state，无自动login/经济重发；无标记静态页零API，存储禁止可手动同步，旧generation迟回不盖当前状态。18组专项、全部默认Node/资源/地图通过，Chrome离线02五组通过；01静态server连接reset失败保留，测试backlog/完整初始化门禁已修。
- **真实重登及硬刷新**：T47402 source5a84e0e，epoch105新66保存位置057/[75,92]，完整所选资产与T471最终一致。有界等待见0实体→4个kind5/NPC84，解释01入图ready后过早要求NPC的失败。两次实际F708/F809读空40/40库，硬reload同epoch/transport、零POST/业务变化，四次正常UI/API核对与4图通过。
- T47402整run仍failed/close/TimeoutError：源码定位最后无条件toggle收起已展开面板，第二次localclose未发送；没有失败时DOM/trace，不声称完整现场捕获。cleanup正常close105/offline106。驱动已改为仅hidden时展开，19项离线通过；不为该面板错误重跑可靠流程。T478独立审认可上述有限子范围，evidence/t478-reload-review.json；原report和root核验完整保留。没有SQL、经济中断、进程重启或Windows对照声明。
- 既有默认生产回归T468：3857Python及全部Node/资源/地图/轨迹通过，无资源跳过；之后生产Python未改。新增工具单测分别报告，不把旧实服证据写成新代码重测。

## 当前任务和下一步

- **T475所选存档字段已验收并清理任务树**：09d0f4b→cb5b1a4、a496648→34ccc67，43相关离线项通过；实际02单fresh console执行固定11 SELECT，全部正常退出，26源/Git逐字核验。store_state3/空物品库/存金4200000000、专用bag3普通5904×1/GP9000与T471/T474一致，身份/计数前后一致，offline106保持。证据evidence/t475-storage-save-02.json及t475-root-verification-02.json；01失败原样保留。只证明所选字段，不含宠物SQL、完整存档/崩溃/原子性。

- **T477真实单次存入恢复已主验，T481独立验收通过**：0323ba1→f076afb，74相关离线项/T480代码独审通过；实际sourcec83188b，epoch107唯一新532dc2ce-f98a-431b-ad0d-d17a1b4dec64，production应用F8库目标单证后cut，自动108完整68、明确08/详情核唯一5904在库0且bag3无，GP9000/其余所选资产/库金42亿不变；旧receipt维持unconfirmed/prior_session、不补来源证据、3.2秒迟timer无重发。F7=2open+1detail+1deposit，normalclose108/offline109。根核124源与report/cut/events，evidence/t477-root-verification.json及t481-deposit-recovery-review.json。agent已停写，树已完成里程碑清理。没有新SQL/浏览器/崩溃/原子性声明。
- **T482真实单次取回恢复已主验、T485独立验收通过且树已清理**：树`/Users/jun/.codex/worktrees/t482/lrmm-web`、分支`codex/t482-storage-withdraw-recovery`，基线3212c0c；以当前库0普通5904×1为完整前像，独立新取回验证85目标单证后/F8来源清除前断线恢复。仅四个新driver/wrapper/test/task文件，无实服权。唯一新请求，不是补发存入或自动补偿；1a0b6f1→91f62d8，29专项及45相关离线通过，root复跑29通过，T484独立审查8项通过且无阻断。实际source44b812f，110真实85目标单证后cut，自动111新66/68与08空库、5904在背包3；125源/Git及完整public仅新增目标物品逐字段相等，旧404882a1-6245-45e8-8345-832d849229f5维持unconfirmed/prior_session，禁止重发；3.2秒复核通过，F7严格2open/1detail/1withdraw，normalclose111/offline112，wrapper退出0。evidence/t482-withdraw-01及t482-root-verification.json；没有SQL/浏览器/原子性声明。

- **T483已集成、待审查后实服**：树`/Users/jun/.codex/worktrees/t483/lrmm-web`、分支`codex/t483-storage-expansion-live`，基线f749aa6；只做正常Chrome扩容验证driver/test/task，不改production或实服。准备arlen1707 slot0现有GP足够时，在map111动态NPC89报价state3/500000GP、预览取消零发、唯一扩容F803旧40+BE扣款、显式新08读50/50、刷新/退出。专用slot2 GP9000不足，全部测试服资产使用授权仍有效。当前主角色位置/资产以未来fresh入图为准，不能沿历史猜测；此时尚无扩容请求，与T482实服严格顺序。
- root负责实服顺序；当前仓库所选保存已通过，继续未决恢复，然后进入下一可玩完整功能。购买扩容、其他物品/堆叠、宠物/金币仓库及完整功能矩阵范围仍待，不能随本次代码清理标完成功能。

## 本里程碑清理

T461/T462/T464/T465/T466/T467/T470/T471/T473/T474共10树及对应临时分支、附件已清理。13个原提交与集成提交完整binary补丁逐字等价，所有独有提交均有对应集成；十树干净、无untracked或ignored独有产物。bundle已验证归档`var/milestone-archives/t474/accepted-task-branches.bundle`；证据evidence/t474-worktree-cleanup.json。随后T475保存有限里程碑也已清1树/分支/附件，两提交patch等价、无独有产物、bundle验证，evidence/t475-worktree-cleanup.json。T477真实存入恢复里程碑随后也已清理1树/分支/附件，完整patch等价、无独有产物、bundle验证，evidence/t477-worktree-cleanup.json。清理时保留main、主集成、活跃T482；之后新增离线T483树，T482已归档清理，仅保留待实服T483。子任务代码成果验收不等于尚未实服的扩容/购买等功能验收。

## 当前角色与资产

**1707120702 slot2**：最新实际T482 epoch111，057/[75,92]、lv6/HP22/22、GP9000/free24/SP1，回避术skill1lv1累计4SP；无装备/出战宠/任务。MP自然增长，最终数值以报告last_public为准。12背包：0=8326×1(duration10800)，1=8593×99，2=8115×10，3=5904×1，4..6=5905..5907各1，7/8=5908，9/10=5909，11=5910各1。六口袋宠均variant1：槽0/1/2=208lv16 HP122/131/121；槽3=341lv38 HP606，槽4=327lv38 HP699，槽5=278lv35 HP610，HP=max，完整记录在报告。共享仓库40/40，items空，pets空、stored_gold4200000000未变。当前状态由T482新完整68与明确08核对，未追加SQL。T471存入92821260-e804-49b4-81e8-6d1cdb7ffedc及取回937fd091-952a-417a-b24e-bdbc88305393已confirmed，禁止重发。

**1707120701 slot1**：本批未操作；最新T384/T370记录，lv1/GP275，8115槽2×9，5904已售，六宠无出战，208lv16原卷轴复活/召唤收回保存已有证据。全部细节沿历史入口；旧806购买、8115复活、奖励墓碑均已执行不得重做。

**arlen1707 slot0**：本批未操作；最新T407 epoch57，lv200地图111/[176,116]、GP4172224835，20bag/11equip/8pet(3active)，3704bag18×985、装备6=9004附加8/10协同194/24、bag19空；6162bag5×1、107bag6×3、170bag10×1、806bag17×1未用，装备11=9485合法时效。完整字段沿T407及历史入口，不把旧坐标当新事实。

所有旧奖励/创建/技能/成长/不明结果请求均不得重发，历史记录保留。整体完整复现仍在进行。

T477实际结果及单一操作权见上方；历史执行前安排由Git保存，不保留为当前待做。

root补正常仓库报价的金币不足文字：显示尚缺多少GP，保留原服务器报价/原购买门禁与零请求行为；已有storage UI回归通过。未据此声称真实扩容或服务器拒绝已验收。

T482里程碑清理：1树/分支/附件已移除，1a0b6f1→91f62d8完整binary补丁等价、无独有产物、bundle已验证归档，evidence/t482-worktree-cleanup.json；保留main、当前主集成及待实服T483。T483 3d942a6→5977de7，root复跑22专项通过，T486只读审查20项通过且无阻断，准备单次正常实服。

T483-01 sourcee69953d：真实113正常移动一段，玩家75×1/宠物76×3；driver错误套用玩家位置字段和75计数导致move超时，尚无F7/报价/购买，cleanup正常close113/offline114。报告与root核验归档evidence/t483-storage-expansion-01及t483-root-verification-01.json。23专项含实际返回shape回归通过，T486纠正原审查结论；修复仅driver，准备新正常登录继续唯一购买。网关PID57817/session42991仍自有，loaded5326b35不变。

T483-02 source2d86cee实际正常扩容已主核：epoch115五段普通canvas，玩家75×5/三宠76×15至111/[144,127]、NPC89动态5:4；唯一3d3c2e79-9a7e-4061-8673-e620d0f443fc扣500000GP（4172224835→4171724835），原40 F803+BE双证confirmed，新08物品/宠物容量50、空库/存金42亿保持，预览取消零发、hardreload同epoch/transport零POST，正常close115/offline116；独审T487进行中。242源/180Git/98loaded/78HTTP/五图已根核归档evidence/t483-storage-expansion-02。截图新容量正确，收据仍说重新打开的文字待小修，不改变扣款/目录语义。未做SQL/扩容断线恢复。网关PID57817依旧自有空闲，lease released。
