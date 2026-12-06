# T145 · 召唤单意图纯证据模块

2026-12-07，离线实现完成，**待 root 验收**。分派基线 `ade9a2c`，分支 `codex/1707-complete-client`；生产仍为既有 `551e7ee`。本任务仅新增下列三个文件，不提交、不修改公共文件或其他任务成果。

- `gateway/pet_summon.py`
- `tests/unit/test_pet_summon.py`
- `docs/tasks/T145-pet-summon-intent.md`

已读 `docs/CURRENT.md`、`docs/CONTRACTS.md` T145、`docs/research/pet-summon-storage.md`、`pet_control.py`、`pet_view.py`、`pet_lifecycle.py` 及 `inventory_transfer.py` 的终态处理风格。

## 实现及证据边界

`PetSummon(request_id, pocket_slot, active_slot, lifecycle)` 仅接受实际 `PetLifecycle`，严格整数槽位、有效请求ID、空 retired、空目标和存在的 variant0/equipment_slots3/hp>0 源。捕获 epoch、原源完整 projection/generation、当前 sequence/revision；`public()` 返回契约规定六字段的独立深拷贝；只读 `payload` 为既有 `summon_request` 生成的 immutable bytes。没有网络或公共世界写入。

`observe(body,before,after,epoch,sequence)` 先处理终态锁存，再严格校验 epoch/sequence 类型和旧上下文短路。新事件要求实际前后模型、同 epoch、`after.last_sequence == sequence`、`before.last_sequence < sequence`、revision 恰好递增一次，且 before 不退回已观察版本。对 before 作独立浅拷贝，将**原收到 body** 交给实际 `PetLifecycle.apply`，比较完整 after snapshot。这会核验所有容器记录、代际分配、属性、duration、projection revision 和 provenance，不能通过换一个形似的 after 冒充对应包。浅拷贝安全依赖 lifecycle 每次 apply 原子替换 `_State` 且其记录/视图不可变；本模块不写调用方模型。

确认需要精确 pocket/active 的 8F，源为所捕获完整记录、目标原空、转换为新代且保留原 origin，随后同目标代的完整 BC。仅 8F、14 个 BD、其它宠物 BC、未观察到8F而只有最终快照均不确认。不同宠物的完整67、属性、53/8E/8F、90/91可穿插；本源替换/移除、目标移除/复用、未交付给意图的目标投影变化均 conflict。部分阶段原源槽被新67复用也保守 conflict。

匹配90在完整原前置下 rejected，8F之后匹配90为 conflict；其它口袋90无证据。root 已明确：**rejected 等终态锁存优先，后来8F不得改写结果**；实际 lifecycle 仍独立应用迟到服务器资产，不回滚。本任务不宣称 origin/hash/resource/原生对象为永久身份，也不把同值BC或属性增长当作独立因果证据。

非法新输入抛 `ValueError`，不推进 barrier、阶段或结果；合法旧 epoch/sequence 在解析坏包/坏模型前忽略。`finish_unconfirmed()` 锁存未确认，所有终态后任何输入均不再验证或升级结果。纯模块不重发、不补偿、不造67、不从新epoch快照倒填成功。

## 离线检查

运行环境为本机 Python3，所有宠物包均为单测中明确构造的合成样本，通过真实 codec/model；不是实服抓包或管理操作证据。

|命令|结果|
|---|---|
|`python3 -B -m unittest discover -s tests/unit -p 'test_pet*.py'`|125 tests，PASS；其中 T145 为33项测试方法|
|`python3 -B -m unittest discover -s tests/unit -p 'test_inventory_transfer.py'`|20 tests，PASS|
|`git diff --check`|PASS，现有已跟踪工作树差异无 whitespace 错误；新增文件另经测试实际导入|

覆盖：20×3全部60种请求槽组合（含满20口袋及另两active占用）、满3 active/空源/任意retired禁用、profile限制、严格类型/边界、原数据不变、公开拷贝隔离、无合成67、8F-only/BD-only未确认、同值完整BC、BC-before8F、同origin不同generation、精确前后转换不符、遗漏和乱序事件、旧epoch/seq、destination移除/复用、源槽复用、匹配与错槽90、全终态锁存、错误原子性及相同sequence重新提交有效证据。

最终新增代码 SHA-256：

|文件|SHA-256|
|---|---|
|`gateway/pet_summon.py`|`f4b0d4873b05edc0668fc711c72b0afe741c328813f02fa9a4f70e65b67d8a55`|
|`tests/unit/test_pet_summon.py`|`aa6ce520830da640b235f01885c7ecfb5b4043f07b618ebda810a0f30e2c75ee`|

## 未实施及验收要求

没有 API/session/网页按钮/网络发送接线；未检查完整ready屏障、用户expected选择、共享资产锁及 client/world/zone 归属，这些由未来 adapter 负责。variant0/HP>0/三装备槽只是有限profile，不能证明等级、时效及全部服务器条件可用，合法请求仍可能静默拒绝。

没有实服、SQL、凭据、资产读取或操作，没有部署、重启、管理请求、召回或腾槽。当前8宠全部受保护，不能把自然419视为已授权试验对象。本模块离线通过不等于网页功能完成、实服召唤成功或存档成功；后续仍需 session/可操作UI、授权样本、真实正常/拒绝/中断及存档验收。召回和83宠物移动交换不在T145范围。


Root主审：已阅读实际交付源码及独立T149审查；相关77项离线回归通过。T147原源19窗口及三文件指纹、4类本地名称/每类3头像再次复验通过。仅接受各任务明确的离线/静态范围，未开放管理或创建、未声称实服验收。
