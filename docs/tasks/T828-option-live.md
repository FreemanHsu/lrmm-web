# T828 · 319升级附加属性有限实服驱动准备

2026-12-09；root分派基线40b516e0。**准备完成，待root审查/冻结/唯一执行；本任务未执行浏览器、API、游戏、SQL、SSH/网络、凭据读取、进程、配置或共享缓存操作，无提交。** 只改原`tests/browser/test_equipment_enchant_live.py`、本任务和自身`var/t828-review`。

复用T800/T811的`Flow`、`OwnedSession`、导航、普通商店、唯一意图/UUID、源hash、全资产、原包、恢复和退出；新增互斥`--material319`及同文件`OptionFlow(RandomFlow)`有限编排。未创建新驱动或公共helper。默认875及`--material311`原次数/取得规则保留；旧311现在接受原精确两profile或新精确三profile，319只能接受三profile。新模式的源hash额外覆盖本任务、T822静态原证、已完成的`t825-option-config-01.json`；已有配置只能证明配置，不当实时目录或成功证据。

## 玩家流程与有限停止

1. 正常选自有slot2 `1707120702`，必须fresh057、无装备、六口袋宠、完整技能/任务/44/合成技巧等沿原资产检查；初入只允许64/69。全部初始资产从本次快照建立，不用历史余额替代。
2. fresh槽14必须是完整普通单件201、option1/level1、duration/synergy/synergy_level全0；槽12也必须保持原完整201 1/1且全程保护。禁止现存319，至少一个空槽。现存311及其它201允许共存并受完整资产保护，绝不拿它们准备新目标。目标、配置成功标记或完整三profile不符，购买前停止。
3. 只到NPC77；[155,50]仅导航提示，实际唯一NPC和完整权威路径必须在服务范围。正常UI打开本次9C，唯一kind2/resource319、tax100、单价0和精确普通购买能力；原“还没开门”文案、静态sale或旧311目录不证明营业。原9C通过解析器与当前快照逐项比对归档。
4. 关闭并重开目录核完整报价/行/税不变，一次正常购买319×4。购买预览取消零POST/零游戏命令，再新UUID确认唯一9D；新增四件319实际85和同值BE及同UUID confirmed收据缺一不可。其他全部稳定资产/携带GP不变，不开银行、不取款、不买201。
5. 对本次fresh槽14最多四次319升级，每次完整资产及两源重核。正常背包选当前319堆和同一槽14→预览升级1/1至1/2、失败可清除/销毁并耗材→取消零POST→重新预览→新UUID确认唯一C3。
6. 每次必须实际材料85+C4+目标85三证及精确收据、全资产一致：result1为1/2；2原完整1/1；3目标空；4完整装备保留且0/0。result4严格`C4 04 00`无目标槽；销毁允许原C4前空85和重复清空。剩余材料每次减1/末件清空。结果文本按实际分支核验、截图及原包保存。
7. **仅result2确认且全资产一致才继续同目标下一次。** 成功1/2、清除0/0或销毁立即结束试验；否则四次即结束。不以缺少分支为理由再买材料、换目标、用311准备或继续level2。result0/未知/缺证/未决/冲突/资产异常停止，不重发、不补偿。
8. 只在全部已执行操作完成确认后恢复一次，核新会话只64/69和全部资产；正常退出、同角色重登，再核64/69和资产、正常退出。携带GP账本始终fresh初值，花费0；仓库4196989900仅T811已验历史引用，`freshly_observed=False`、`no_bank_requests=True`，不声称新仓库观察或新总财富证据。root如需存档核查另安排一次所选只读SQL，驱动不执行SQL。

报告记录observed/missing分支、精确停止原因、remaining319和`fully_accepted=False`。最终观察标记`observed_option_upgrade_confirmed_requires_root_asset_review`不替代root验收。NPC77当前服务/目录未取得且尚无购买时，原停止分类/完整资产不变证明沿用；不自动认定产品缺陷。异常保留报告、原包、截图并仅正常关闭当前自有连接。

## 请求和时间边界

|请求|最大次数|
|---|---:|
|login / select / logout|各2|
|move|24（两个商店接近步骤各至多12）|
|shop/open / close|各2|
|shop/buy|1，319×4|
|inventory/enchant|4，只有已确认保留可继续|
|resync|1，仅完成态|
|storage/*、购买201、使用311|0|

沿原900秒总边界、写前源hash稳定、单一次性arm、唯一UUID；未知结果不重放。首稿固定4，不增加可任意指定数量/目标的CLI；如root缩小批次，需相应冻结代码与检查，不运行中改变。

## 已执行的离线检查

```sh
python3 -B tests/browser/test_equipment_enchant_live.py --self-check --material319
python3 -B tests/browser/test_equipment_enchant_live.py --self-check --material311
```

两条均通过，且各包含原875纯检查。319专项覆盖fresh目标/受保护槽/拒绝既有319、当前精确零价目录及重复/异价/税、固定4数量、三证/缺证、1和4材料余量、四种后像、result3先到/重复删除、result4精确三字节、旧311不接受result4、零价同BE不能单证成交。纯合成内存包只在显式self-check内，不发送、不冒充真实随机样本。

静态AST核：单一固定四次循环、branch!=2立即break、一次材料购买和一次恢复，无bank/fund调用；参数互斥在执行入口前拒绝。`--help`及`git diff --check`通过。`var/t828-review`保存改前驱动、离线日志和有限静态检查；无实际运行报告。

root审后唯一执行命令（输出目录必须不存在，网关/租约由root登记）：

```sh
python3 -B tests/browser/test_equipment_enchant_live.py --execute --material319 --gateway-pid <root-owned-pid> --output var/t828-option-upgrade-actual01
```

未验证：真实319目录/购买、正常预览及升级实际分支、完成态恢复/重登/保存、真实拒绝/未决切点和Windows。未出现的随机分支、其它等级/目标/配方单独留验收欠项，不因本工具准备完成改成已验。
