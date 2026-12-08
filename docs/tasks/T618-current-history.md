# 当前任务与运行状态

完整1707复现仍未完成。主库 `/Users/jun/Repos/lrmm-web`，集成分支 `codex/1707-complete-client`，HEAD以Git为准；main143063a保留，无remote。统一范围见FEATURES，公共接口见CONTRACTS。前阶段记录已原样转存tasks/T616-current-history.md；历史失败报告不重写。

## 授权与运行
root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。用户已授权全部测试服虚拟资产使用，无须逐笔审批；没有现实付费、删除/重置存档、改DB/服务器规则/GM、影响无关玩家、公开服务授权。
历史正常关闭offline225/retry1/attempt224已验。T618 actual01冻结8c865dd已结束：226正常登录、唯一双成员move/一次actor0攻击，正常cleanup至 **offline227/retry0/attempt226**。自有网关PID79712已停，wrapper31779退出143，lease释放，无SQL。100项相关回归11.753s通过。

## 当前角色与资产
专用slot2 **1707120702** / type0 / serial7716523971272904706。最新恢复229真实66地图023/[184,133]；HP56/56、Lv14、GP1302594、free44/SP9、skill1lv1 allocated4；任务1=2/任务2=1，无357、无装备。槽0/1角色未操作。本批无新SQL。
12占用背包槽：0=8326×1 duration10800；1=8593×99；2=8115×9；3..6=5904..5907各1；7/8=5908各1；9/10=5909各1；11=5910×1。原槽12普通3704已用一次并清空，禁止重跑旧T616准备。
当前无出战宠，六只均在口袋：slot0/resource208/Lv17/variant0/HP59/132/XP33969/base30753/next39848（以实际67为准）；其余1..5资源208/208/341/327/278、Lv16/16/38/38/35、variant1保持。总六宠。228实际B8先HP132/132，后BC给56/132，再BD59/132；原始包权威，不猜伤害/治疗公式。唯一53→8E→67召回至slot0，恢复229新67保持level/XP/HP及全部资产；无SQL。主人新66不暴露原经验计数，不能宣称该字段已验证保存。地面357 id6×1/[188,134]在229仍可见，**尚未拾取**，当前存续须新入图确认。

## 本批验收与边界
- T616冻结94e9248真实Chrome：一瓶3704，HP12→44；一张8115，10→9，A4复活；一次8F/BC召唤。三项均正常UI预览取消零POST后唯一发送，权威确认、其余资产不变。
- 唯一resync223→224之后，原driver错误地要求口袋继承budget与active67重入预算相等，原report仍 **failed**。root原包65行、三经济结果、完整资产、新66/67/68/43、八图SHA、218源码与关闭独立复核通过；独立T622复核同意限定准备验收。原记录仅61(3→0)、96/97(已知封包时间)差异；不增加通用raw豁免。
- 根审工具 `tools/review_pet_combat_preparation.py`、proof `evidence/t616-root-verification-01.json`；原报告 `evidence/t616-pet-preparation-actual01/report.json`。原标志source_verified_after/normal_close_verified为false（assert提前中断），root单独核源码与实际cleanup关闭，不改原标志。准备可继续，尚未验证budget0后的移动、宠物战斗、自然357、SQL持久化。
- T617原09d178a→25e76a3已接正常主人/出战宠选择，40UI场景通过，T618 actual01宠物单独参战与击杀已根审，完整采集恢复仍待。
- T619596dc22/e94cf81接真实B6/B8宠物经验/升级、精确u64字符串和成长后召回；T620四原源/8窗口/109字节变异独立复核完成。旧证据schema通过原raw补只读字段，不改历史文件/哈希。T618 actual01已新增宠物B6实样；T618 actual02已实际宠B8升17，并经召回/新67恢复核验。
- T615原24576f0→19a4da1，rootabec934修NPC实体代次与地图代次混同、接受T618同契约；24专项过。真实357未取得，不能执行返程提交。

## 回归
冻结596dc22默认5046项失败25/338；冻结94e9248默认5065项失败60（仅三个历史辅助比较模块），原日志保留。最终两个helper兼容修复后相关76项通过7.602s，所有默认后续Node/UI、图标源像素、8图轨迹阶段补跑exit0且零资源skip。这是分段验证，**不称原完整命令exit0**。另168项schema专项、7成长、28owner/pet、18准备专项均已通过。证据evidence/t619-segmented-regression.json。

## 活跃任务与下一步
T618独立树 `/Users/jun/.codex/worktrees/t618/lrmm-web`，分支codex/t618-pet-leaf-collection，已交5d063f5/e0a0ecb/7ffbcdc，已分别集成576c466/ad57db5/b5e3d6e；0240704→8c865dd修复已集成、原树停工。已接三独占文件：读取根审failed准备桥接、独立fresh225门禁、仅可信静止seed的budget0首次规划；不改原raw、不猜速度、首75/76权威反馈。其后root集成/相关回归/真实宠物普通战斗、自然357拾取、召回恢复；有真实357后T615返回017神树32提交与SQL核对。
T622准备独立复核已停工；T623独立宠战原包/全资产复核已完成并停工，任务单docs/tasks/T623-pet-kill-review.md，无实服操作。T616/T617/T620/T621均停工。T621门禁阻断已由T6187ffbcdc修复，root集成待。

## 协作与清理
每个里程碑验收后root核任务停止、补丁等价/实际集成、clean、无独有未归档成果，归档证据/full-history bundle后清已验任务树和临时分支，不等总目标完成。保留main/root/用户分支、活跃或未验成果，不推送/重写历史。
T606/T599/T605/T609/T610/T612已清，见原cleanup证据。本准备里程碑T616两补丁binary等价、无独有文件、完整历史bundle验证后已清树/临时分支/附件，见evidence/t616-worktree-cleanup.json。当前保留T600/T604/T613/T614/T615（任务357/全视觉或功能闭环未验）、T618（活跃）。T617正常成员选择的限定scope已有真实actor0击杀证据；补丁等价、clean且无独有文件、完整bundle验证后已清树/临时分支/附件，见evidence/t617-worktree-cleanup.json。T604必要64文件、T614必要60文件已归档；清理前仍须实际重核，无未知进程终止。当前主状态由root维护，短期agent只改任务归属文件。

## T618 actual01 当前失败及确定结果
原failed保留，error为Pet growth requires preceding own pet damage/death。实际服务器L69先6E死亡、L72掉357，L73–75主人B8升11/12/13，L76主人B6，L77宠B6，L78 BE，L80最后7B（死亡后32.309ms）。这是原包时序，非SSE乱序。仅本宠0:22对197/4:179一次普通攻击；damage36/extra28，目标HP64→0；extra含义不推测。357普通×1真实70在189125，另4370/5917和197核心自然出现，均未拾取；无召回/恢复/SQL。root103原包、完整资产、真实双75/76及关闭已通过tools/review_pet_leaf_kill.py；proof=evidence/t618-root-verification-01.json。
T618在原三文件进行有界结算批修正：唯一当前actor0/目标代次/自身正伤害和死亡允许2秒内先后，原events不重排，半批只读等待；完整成长/GP/SP仍逐事件严格核对。成长后active新67与旧projection的35..61比较需按实际已接字段，非通用raw豁免。另独立后继提交只允许本次根审failed状态作新基线，不能重跑T616或将旧地面357视为已归属。下一次先核新66真实位置/完整资产，再最多一次新宠战与当前随机357双证拾取、召回/恢复；旧自然结果已保留。

T624独立树/Users/jun/.codex/worktrees/t624/lrmm-web，codex/t624-return-fresh-gateway，基线fe98b93；d94fc99→a7b2f77已审查集成，29专项通过、任务停止待实际验收。已修同类交接错误：历史leaf terminal与独立fresh离线状态分开绑定，LOGIN guard核当前fresh；原真实成功采集/完整资产门禁保持。无实服/配置/浏览器/进程/SQL权限。当前T618时序839821d→caa599a、闭合后6D237cbb6→fe98b93已集成，root38专项通过；T618actual01明确新基线桥接3b356fd→4bcedc3已审查集成，44专项通过；未再登录。

下一冻结版本为当前Git HEAD（正式启动时登记精确SHA）。T618新尝试从根审actual01/terminal227/proof读取资产，只允许独立fresh227；原fights/pickups/events重置，本次最多一次新宠战，不复用旧地面357。root116项关联回归13.034s已通过，随后开启新自有网关与独占lease；无账号/角色并行操作。T618/T624已全部停工，后续只由root实服。

**当前无实服会话/网关。** T618 actual02冻结988aef2已结束，228击杀/成长/召回、229恢复、normaloffline230/retry1/closed_attempt229；PID82766已停，wrapper54610退出143，lease-02释放。原partial/health_stop保留；root89原包与完整资产证明见evidence/t618-root-verification-02.json，工具tools/review_pet_leaf_recovery.py。root已修死目标结算先于未来战斗的半血判断，并保持原报告；相关74专项8.872s通过。

## 当前T625拾取后续
新短期agent仅独占/Users/jun/.codex/worktrees/t625/lrmm-web/codex/t625-leaf-pickup-continuation（base988aef2）三个新driver/unit/task文件。只从根审actual02/terminal230/proof与独立fresh230恢复当前六口袋，确认新70仍有同id/item/count/cell的357并绑定新generation，唯一正常UI拾取双证、拾取后一次恢复与正常关闭。无新战斗/召唤/复活/NPC/SQL，物品不存在则partial，不伪造归属或无限farm。root已给T615消费者新增toolT625同成功门禁；已在74专项验证。T618/T624均停工待真实完整范围验收。

## actual02根审追加
原partial报告保持不变；tools/review_pet_leaf_recovery.py通过89原包、完整资产、召回及恢复核对。修复driver先分类已死目标结算再判断能否继续战斗，新增actual02反例。T615同成功契约允许T625输入。两个模块74项离线专项8.872s通过（var/t618-health-t625-consumer-tests.log），不代表新实服执行。
