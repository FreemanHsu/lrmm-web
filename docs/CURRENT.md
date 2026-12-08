# 当前任务与运行状态

完整1707复现仍未完成。主库 `/Users/jun/Repos/lrmm-web`，集成分支 `codex/1707-complete-client`，HEAD以Git为准；main143063a保留、无remote。范围见FEATURES，公共约定见CONTRACTS；前阶段原样保存tasks/T616-current-history.md、T618-current-history.md。原失败/partial报告不重写。

## 授权与唯一操作权
root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。用户已授权全部测试服虚拟资产使用，无须逐笔审批；没有现实付费、删除/重置存档、改DB/服务器规则/GM、影响无关玩家、公开服务授权。
**当前无网关/实服/SQL。** PID89100已停、wrapper93287退出143，lease02 released；当前offline242/retry0，closed_attempt241完整login/manager/zone。 T615已安全清理，PID87986停、wrapper14510退出143，lease01 released。 最新offline240/retry0，closed_attempt237/public239（397原包根审完整关闭，原failed标志保留），login/manager/zone全部关闭。自有PID87163已停、wrapper8143退出143，var/t627-root-lease-01.json已释放；旧PID84961/82766/79712/75912也已停。下一网关须独立只读取得fresh240/retry0/lastcloseNone，不能复用历史terminal。T625已交付待root集成；T626已交付并集成54b5c76→7daa23f，等待真实任务2提交后的只读存档核对，其余agent已停工。

## 当前角色与资产
专用slot2 **1707120702** / type0 / serial7716523971272904706；恢复229新66实际地图023/[184,133]，Lv14、HP56/56、GP1719915、free44/SP9、skill1lv1 allocated4。任务1=2、任务2=1，无装备、357槽12×1已入袋（当前拾取后尚无新重入/SQL）。槽0/1角色未操作，本批无新SQL。主人原B6累计14700不在新66暴露，不把它当已核保存字段。
13占用背包槽：0=8326×1 duration10800；1=8593×99；2=8115×9；3..6=5904..5907各1；7/8=5908各1；9/10=5909各1；11=5910×1；12=357×1（全附加字段0）。原槽12普通3704已消耗并清空，禁止重跑T616准备。
无出战宠；六只均在口袋。slot0/resource208/Lv17/variant0/HP68/132、XP36569/base30753/next39848；其余1..5资源208/208/341/327/278、Lv16/16/38/38/35、variant1保持。228B8先HP132/132，后实际BC给56/132，再BD59/132；采用实际包，不推测伤害/治疗公式。53→8E→67召回及229新67保持level/XP/HP与全部资产。
T627自然357 id10×1/[190,129]已由实际本人87+85拾取；最新native保存候选[190,129]/[191,129]，新入图实际位置待核。其它地面物品未拾取。

## 最近实测与验收
- T616冻结94e9248：正常UI回血3704一次、8115复活一次（10→9）、召唤一次，三项取消零POST与权威确认齐全。恢复active67 budget3→0使原严格driver failed；T270/T129证基础口袋与当前active字段不同。root65原包/全资产/关闭+T622独审限定接受准备，不改原failed。见evidence/t616-root-verification-01.json。
- T618 actual01冻结8c865dd：真实双75/76预算4，actor0一次击杀197/4:179，主人10→13、GP792535，宠B6 XP28769，自然357出现。原服务器死亡/成长先到、7B晚32.309ms，测试要求先伤害而failed，正常offline227。root103原包/完整资产+T623独审通过，未拾取/召回/恢复。见evidence/t618-root-verification-01.json。
- **T618 actual02冻结988aef2**：228一次actor0击杀197/4:166，主人升14/GP1302594，宠B8升17/B6XP33969；实际BC宠HP56触半血阈值，原report partial/kill_verified=false保留。根审完整同目标结算证明实际已死；正常UI唯一召回、一次恢复229、normaloffline230均通过，89原包逐包重放全资产相符，自然357仍未拾取。见evidence/t618-root-verification-02.json，复现tools/review_pet_leaf_recovery.py。
- T617主人/宠物参战选择及T619权威成长已集成。真实宠物单独攻击、成长后召回/重入已有上述证据；完整战斗表现、所有技能/宠物系统仍部分支持。原目标发送接口没有原子server目标代次，不宣称消除全部竞态。

## 已集成修复与回归
T6185d063f5/e0a0ecb/7ffbcdc/0240704→576c466/ad57db5/b5e3d6e/8c865dd；839821d→caa599a修实际结算批，237cbb6→fe98b93修批后正常6D，3b356fd→4bcedc3只桥接根审actual01新基线。T624d94fc99→a7b2f77修T615历史关闭与独立fresh混用，保留成功材料/完整资产门禁。116关联专项13.034s通过，evidence/t618-t624-offline-regression.json。
root新增死目标结算先于“是否可继续战斗”的半血判断；新增actual02回归，原报告不改。T615消费者允许T625同完整成功契约。两模块74专项8.872s通过；这是离线修复，不冒称新实跑。
前次默认5046/5065失败原日志保留，最终76个历史helper回归及默认剩余Node/图标像素/8图阶段分段通过、零资源skip，evidence/t619-segmented-regression.json；不把原完整命令写成exit0。

## 当前任务与下一步
**T625已集成db613399→75f3771，actual01 partial已根审。** 树 `/Users/jun/.codex/worktrees/t625/lrmm-web`，codex/t625-leaf-pickup-continuation，base988aef2，仅三个新driver/unit/task文件。读取根审actual02/terminal230/proof及独立fresh230，确认新70中同id/item/count/cell的357并绑定新generation，正常移动/唯一拾取双证、拾取后一次恢复、正常关闭。无新战斗/召唤/复活/NPC/SQL；物品消失/不一致则partial，不伪造归属或无限farm。root负责集成/真实操作/根审。
T618、T624已停工，待对应闭环实际验收；T624树 `/Users/jun/.codex/worktrees/t624/lrmm-web`。取得真实357后，T615 023→059→017原神树菜单32唯一提交，再恢复/正常关闭与必要选定SQL；无材料不能执行。当前不重新研究已证区域，不再为本次拾取重复战斗。

## 每里程碑清理
仅清理停工、成果已验收集成、binary patch等价/实际集成已核、clean且无独有未归档材料的任务树/临时分支；先归档证据与完整历史bundle。保留main/root/用户分支、活跃及待验成果，不推送或重写历史。
T606/T599/T605/T609/T610/T612历史已清；本批T616、T617各已核补丁完全等价/无独有文件/bundle验证，清树/分支/附件，见evidence/t616-worktree-cleanup.json、t617-worktree-cleanup.json。
当前保留T600/T604/T613/T614/T615（357提交或完整视觉/闭环未验）、T618/T624（闭环待验）、T625（待实际验收）、T626（已集成待实服存档输入）、T627（活跃离线采集闭环，base1917a58，独占三个新文件）。T604必要64文件与T614必要60文件已归档，清理时仍实际重核。主当前状态仅root维护，子任务只写各自归属文件。

## T625 actual01与下一步
冻结75f3771，初始manager拒绝一次后232正常入023/[184,133]，新地面为空，唯一login/select/logout，无移动/战斗/拾取/恢复。正常233；33原包和完整非目标资产根核通过，evidence/t625-root-verification-01.json，tools/review_leaf_pickup_absence.py。17拾取专项2.237s、29提交专项4.045s通过。缺物品分支已实服验证，拾取成功/保存未验，不把partial改passed。
下一批T627在明确新基线233上复用T616召唤及T618宠物采集：只召唤现存活宠0，等待真实HP恢复到健康门槛后最多一次197战斗，真实自然357立即在同次运行中收回/恢复/拾取；不再把掉落留到另一次审查后。若有限等待无实际回血、无掉落或健康不足正常partial，禁止伪造HP或结果。T626继续离线准备未来T615提交后固定8SELECT核对。

## 当前完整默认回归
冻结1917a58，sh scripts/test.sh 整体exit0：5132 Python测试186.968s及所有后续Node/图标像素/缓存地图阶段通过，资源skip0，evidence/t627-default-regression-01.json。此前失败与分段报告原样保留。本次完整默认不包含稍后集成T626；T626 root独立11专项1.208s通过，仍非真实SQL。T626严格固定8SELECT、任务2真实消费/恢复收据与rootproof绑定、动态最终资产、空装备，switch10仅观察，不开放额外SQL。

T615成功材料消费者已允许T627走相同完整SHA/资产/唯一confirmed拾取门禁，未知tool仍拒绝；root29项4.054s通过。不降低passed条件，也不允许T625本次partial直接提交。

## T627实际完整采集通过
冻结5ffc2b6，234正常召唤活宠0；真实BC59/BD60→67达到健康门槛，actor0一次击杀197，petXP36569/GP1719915。一次收回到pocket0，一次恢复235，两个真实75普通移动，唯一本人87+85+currentconfirmed把357×1入槽12。正常offline236；完整245原包、全资产、源/缓存/截图根核通过，tools/review_pet_collection_cycle.py与evidence/t627-root-verification-01.json；T628独立关键经济复核同意，tasks/T628-pet-cycle-review.md。15专项0.779s通过。HUD诊断已移入debug且实际截图已查看，普通移动/拾取反馈可见。
T627/T628已停工，接下来直接T615新入图核357与全资产、023→059→017神树提交，再恢复/下线和T626固定8SELECT；拾取前的235恢复不算拾取后保存。T627当前已通过限定采集闭环，整体1707仍未完成。里程碑结束统一清理满足验收条件的旧任务树；当前保持待提交/存档边界，不丢产物。

当前实跑冻结e238c56：T615初始237新66/68确认023/[191,129]、GP1719915、槽12普通357×1保存；已进入059/238，按原出口回017，尚未宣称提交。不得在运行期间改HEAD/运行源或停止未知进程。

## T615返程实际01失败与最小修复
冻结e238c56：237新023确认拾取后槽12保存，32个真实75正常移动，经238/059入239/017。目标神树格12587实际flags7不可通行；driver未启用已有NPC邻域路线而报No safe bounded gate/entry route。零NPC open/submit，无材料/金币消耗；所有资产根审保持、最新实际native保存候选[149,72]至[143,81]（完整列表在proof），安全offline240。原normal_close_verified/protected_assets_verified=false及budget.poisoned=true保留，tools/review_quest2_return_partial.py独立核397原包、32SSE75、三完整入图、全资产和transport关闭；evidence/t615-root-verification-01.json。
复用已有NAV邻域候选，仅对017神树目标启用；实际失败碰撞离线重放现在返回合法3格段14381→14181，未绕过通行/原生路径。既有T615增加可选resume-report/terminal/proof及SHA/source绑定，仍保留原T627成功材料输入；只接受根审零业务写的此类路径失败，从017当前保存段重入，不重走两图、不重发未知经济操作。32专项4.534s通过。待冻结后继续实际提交；当前没有提交成功或SQL。

## T615 actual02真实提交完成，验证器诊断假设失败
冻结a0574a1，241新017，2次实际移动到神树旁，正常菜单1，取消提交零POST，再唯一choice32。原42任务2=2、85清槽12及原A7共同确认receipt 3f1a8744-4b50-44ea-9902-e4201b6bf819，GP仍1719915；任务1保持2，六宠和其他背包全量保持。实际提交成功后driver错误要求42/85也有protocol诊断事件（生产只emit typed event/counter），原report failed/unresolved_result=true/root_action_required=true保留。root15原包重放ConsumptionQuestIntent、完整typed SSE/counters/资产/关闭证明确认经济结果已完成，见evidence/t615-root-verification-02.json、tools/review_quest2_submission.py。**绝不能再次提交或打开已完成NPC251（会写switch10）。**
最新保存路径候选[137,79]/[136,79]，地图017；12背包槽0–11，357槽12已消耗，8115槽2仍9，宠0Lv17XP36569HP68/132、六口袋无active。当前未执行提交后的刷新、重入/恢复或SQL。下一步只做已完成任务的重入/刷新/恢复及正常关闭，不发NPC/经济请求；再T626固定8SELECT。已修验证器采用实际typed42/85、唯一三计数与A7诊断，新增真实失败回归；33专项4.546s通过（旧合成fixture同时改为真实生产诊断形状，反例保留）。
