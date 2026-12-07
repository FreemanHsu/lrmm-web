# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。**总目标未完成，不报整体百分比。** [功能矩阵](FEATURES.md)、[公共契约](CONTRACTS.md)、[统一进展](PROGRESS.md)。上一阶段过程与完整旧资产记录见[tasks/T459-478-current-history.md](tasks/T459-478-current-history.md)，更早索引在该文件中。

## 仓库、授权与协作

- 主库`/Users/jun/Repos/lrmm-web`，当前`codex/1707-complete-client`；main保留143063a，无远程。HEAD/未提交修改以Git实时状态为准，不回退。配置和生成资源缓存可用，无需Windows客户端运行。
- 所有测试服虚拟资产使用已获长期授权，不再逐项审批。仍禁止现实付费、删/重置角色或存档、DB/规则/概率/GM写入、共享中断、无关玩家交互及公开服务。秘密仅既有helper内存使用，不进证据或提交。
- root唯一实服/API/SQL/进程/缓存执行者；短期agent只在独立树内执行有限离线任务。交付先待验收，主审后顺序集成。优先可玩完整入口/权威结果/异常闭环，复用可靠证据，不为绿色整报告重复已验证经济动作。
- 每个有限里程碑清理停写且成果已审/集成的任务树；完整补丁等价、独有产物归档、bundle核验后才删。保留活跃/未集成/用户/main/当前分支。

## 当前运行与单一操作权

- root自有网关PID44012，cwd主库，shell session14012，loaded gateway提交`79dc9c84aaf1a7da4b9ae85c2bffd6b1d8dd97b6`，全部98个gateway源与当前生产字节一致。前端新代码由静态服务读取，不需重启。
- 最新真实GET：**offline106，connected=false，ready=false，world=null**；normal close105完整login/manager/zone，zone_connections0。T47402游戏lease released：`var/t474-root-lease-02.json`。没有经济操作未决或需要重发。
- T47501固定只读SQL最后query exit0但logout未确认，原报告failed。随后两次独立仅newline检查：01 unrecognized/1B；02实际login提示/92B，console_logged_out=true，未发送凭据/SQL/exit。控制台阻塞已解除，SQL lease released（var/t475-root-lease.json）。不把后续logout确认倒填为存档比较通过。
- 不停止未知进程、不与当前网关争端口。T477进程内Probe需root先在离线证据后正常停止自己的gateway/转发再独占运行；当前尚未执行这一步。

## 本里程碑已验收的有限事实

- **普通5904正常存取**：T47101 sourceeceff69/loaded79dc9c8，专用slot2 epoch101，四次真实移动/75，5904背包3→库0→背包3各一次，F8/85双证confirmed、预览取消零POST、关闭/重开目录一致。仓库原已开通40/40、空物品/宠物、存金4200000000，GP9000未动，无购买。原整run硬reload超时仍failed/refresh，完整报告五图保留。根核验evidence/t471-root-verification.json。
- **正常硬刷新接回**：T473布尔sessionStorage意图→GET config/SSE/state，无自动login/经济重发；无标记静态页零API，存储禁止可手动同步，旧generation迟回不盖当前状态。18组专项、全部默认Node/资源/地图通过，Chrome离线02五组通过；01静态server连接reset失败保留，测试backlog/完整初始化门禁已修。
- **真实重登及硬刷新**：T47402 source5a84e0e，epoch105新66保存位置057/[75,92]，完整所选资产与T471最终一致。有界等待见0实体→4个kind5/NPC84，解释01入图ready后过早要求NPC的失败。两次实际F708/F809读空40/40库，硬reload同epoch/transport、零POST/业务变化，四次正常UI/API核对与4图通过。
- T47402整run仍failed/close/TimeoutError：源码定位最后无条件toggle收起已展开面板，第二次localclose未发送；没有失败时DOM/trace，不声称完整现场捕获。cleanup正常close105/offline106。驱动已改为仅hidden时展开，19项离线通过；不为该面板错误重跑可靠流程。T478独立审认可上述有限子范围，evidence/t478-reload-review.json；原report和root核验完整保留。没有SQL、经济中断、进程重启或Windows对照声明。
- 既有默认生产回归T468：3857Python及全部Node/资源/地图/轨迹通过，无资源跳过；之后生产Python未改。新增工具单测分别报告，不把旧实服证据写成新代码重测。

## 当前任务和下一步

- **T475所选存档字段已验收并清理任务树**：09d0f4b→cb5b1a4、a496648→34ccc67，43相关离线项通过；实际02单fresh console执行固定11 SELECT，全部正常退出，26源/Git逐字核验。store_state3/空物品库/存金4200000000、专用bag3普通5904×1/GP9000与T471/T474一致，身份/计数前后一致，offline106保持。证据evidence/t475-storage-save-02.json及t475-root-verification-02.json；01失败原样保留。只证明所选字段，不含宠物SQL、完整存档/崩溃/原子性。

- **T477已交付待实服**：树`/Users/jun/.codex/worktrees/t477/lrmm-web`，分支`codex/t477-storage-deposit-recovery`，基线cb5b1a4，0323ba1→f076afb已集成、74相关离线项通过，T480独审无阻断；agent停写。限定一个新UUID普通5904存入，production F8目标单证后abort自有zone并raise，自动重入、新68+明确08/详情只核当前资产，旧收据unconfirmed/prior_session不补ACK，晚timer无重发，最后正常下线且物品留库。尚无实际新请求；不得自动取回作为补偿。T476切点依据见tasks/T476-storage-recovery-boundary.md。
- root负责T477集成/证据/实服顺序；当前仓库所选保存已通过，继续未决恢复，然后进入下一可玩完整功能。购买扩容、其他物品/堆叠、宠物/金币仓库及完整功能矩阵范围仍待，不能随本次代码清理标完成功能。

## 本里程碑清理

T461/T462/T464/T465/T466/T467/T470/T471/T473/T474共10树及对应临时分支、附件已清理。13个原提交与集成提交完整binary补丁逐字等价，所有独有提交均有对应集成；十树干净、无untracked或ignored独有产物。bundle已验证归档`var/milestone-archives/t474/accepted-task-branches.bundle`；证据evidence/t474-worktree-cleanup.json。随后T475保存有限里程碑也已清1树/分支/附件，两提交patch等价、无独有产物、bundle验证，evidence/t475-worktree-cleanup.json。当前只保留main、主集成、活跃T477。子任务代码成果验收不等于尚未实服的扩容/购买等功能验收。

## 当前角色与资产

**1707120702 slot2**：最新实际T47402 epoch105，057/[75,92]、lv6/HP22/22、GP9000/free24/SP1，回避术skill1lv1累计4SP；无装备/出战宠/任务。MP自然增长，最终数值以报告last_public为准。12背包：0=8326×1(duration10800)，1=8593×99，2=8115×10，3..6=5904..5907各1，7/8=5908，9/10=5909，11=5910各1。六口袋宠均variant1：槽0/1/2=208lv16 HP122/131/121；槽3=341lv38 HP606，槽4=327lv38 HP699，槽5=278lv35 HP610，HP=max，完整记录在报告。共享仓库40/40空items/pets、stored_gold4200000000未变。T471存入92821260-e804-49b4-81e8-6d1cdb7ffedc及取回937fd091-952a-417a-b24e-bdbc88305393已confirmed，禁止重发。

**1707120701 slot1**：本批未操作；最新T384/T370记录，lv1/GP275，8115槽2×9，5904已售，六宠无出战，208lv16原卷轴复活/召唤收回保存已有证据。全部细节沿历史入口；旧806购买、8115复活、奖励墓碑均已执行不得重做。

**arlen1707 slot0**：本批未操作；最新T407 epoch57，lv200地图111/[176,116]、GP4172224835，20bag/11equip/8pet(3active)，3704bag18×985、装备6=9004附加8/10协同194/24、bag19空；6162bag5×1、107bag6×3、170bag10×1、806bag17×1未用，装备11=9485合法时效。完整字段沿T407及历史入口，不把旧坐标当新事实。

所有旧奖励/创建/技能/成长/不明结果请求均不得重发，历史记录保留。整体完整复现仍在进行。

root即将执行T477首个新存入partial恢复：先GET保存offline106/close105完整证明、核PID44012/cwd/命令，再仅停止自有gateway，让原启动脚本清理自有forward，核五端口无人监听后用专用Probe独占执行。最终物品留库，不自动取回；任何失败保留状态，不重发。实时lease和结果以var/t477-root-lease.json及var/t477-deposit-01报告为准，尚未记实服通过。
