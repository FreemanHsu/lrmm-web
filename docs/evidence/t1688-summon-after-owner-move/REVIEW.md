# T1688 召唤运动前件有限修正

结论：当前 fireball_growth_motion._core 的 summon `owner.cell==target` 要求比生产模型严格。正常75仍可能C≠T而页面已完成本段；生产召唤合法生成不确定位置投影，不要求新75或伪造到达。候选仅移除此等式，保留 owner position_valid=True、无position_requires_resync、无combat、无pending、完整同entry/原包/SSE/代次和真实8F→BC约束。它是证据验证器修正，不改变命令权限。

## 精确来源与正常页面可行性

- `gateway/owner_pet_session.py:100` `_owner_pet_seed`：取真实owner.cell；仅C==T、原valid、无pending/combat且motion_proof/tainted满足时标stationary。否则生成 `cell=target=C / position_source=owner_projection / position_valid=False`；非初始召唤deadline=None。`observe_owner_pet`用该真实方法构造owner_pets.actors_added，随后原BC不改位置。
- `gateway/pet_summon_session.py:116,130,140,159,198`：完整会话/宠物源、空目标、共享锁、无pending/战斗、真实最后write复核；没有C==T门。
- `web/world-player.js:300` ownerPetActors仅把owner_projection的显示演员放在主人当前屏幕位置，明确不改网关位置标志。`memberContext:629`核live/身份/代次/宠存活，不要求position_valid。
- `web/gameplay-ui.js:119`普通attack及`:370`按钮门核当前存活目标、主人、参战选择/代次与共享busy；普通宠攻击不要求位置valid。`gateway/standalone.py:1541`分支在实际request/socket门核目标完整resource+entry_generation/生命、宠generation和共享锁，也没有pet位置valid门。攻击接近/命中仍只由服务器决定。
- 本批 `fireball_growth_once.CANDIDATE`还必须同时核真实本地宠显示点与原motion.cell到当前目标C/T的native路径、≤24距离、≤25点和metadata<100；本补丁不略过这些门。不确定seed并不保证存在合格目标几何，更不保证命中。技能/拾取的各自严格位置门不受影响。

## 候选与必须保留的外部前件

`candidate/tests/browser/fireball_growth_motion.py`只有一处逻辑删除C==T，新增解释注释。仍用实际OwnerPetSession._owner_pet_seed求expected，并逐字段核完整latest和原owner_pets SSE，所以不能把C替换成T、把false改true、猜deadline或伪造generation。区间新75仍拒，自动76仍仅attack且逐原wire/SSE证明；无新业务类型/计数例外。

调用方在构造本次growth子账本前必须已有真实Route023Assets完整路径/资产前像及当前localidle证明；允许最多4次正常移动属于root预算，不由本模块授予。不得把route后的state伪装fresh66，不清旧prefix/counts。此次只验证随后召唤投影与运动证据；原 `full_assets_verified=False`、`server_arrival_verified=False` 保持，完整资产回调不可恒true。

## 有限验证与交付

- `check01.log`：真实已归档931末完整state/raw为不改前像，随后8F/BC明确合成；生产OwnerPetSession/PetLifecycle/PetSummon产生真实格式seed与SSE。原验证器确实因stationary门拒绝；候选保留C160,159、原owner T164,151、宠projection false。10项有限检查包含假seed/taint拒绝和旧静止完整proof相同。原拒绝记在checks.json，不是新的实服错误。
- `candidate/tests/unit/test_fireball_growth_summon_after_move.py`：正常import公共模块，不依赖var。按已跟踪T1678 archive PINS读取原report.gz/raw.gz，三用例为C≠T投影保持、假target/valid及无效owner拒、旧静止seed保持。`run_public.py`仅在本独占测试装载候选模块；public-check01首轮3项通过。root安装后可正常unittest discover；无需复制test runner。
- `candidate.patch`含上述一个模块和一个新unit；`motion-only.patch`保留初版仅模块差异。未修改任何公共文件/原实际，未现场/HTTP/浏览器/SQL/Git或扩新驱动。当前931只是历史输入，下一真实位置/目标仍需fresh。到此冻结停止。
