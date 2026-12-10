# T1504 — 双技能驱动和完整资产守卫有限审查

最终结论：所识别的一项发送前组合缺口已由 root 修复并通过六项窄复验；此有限范围没有剩余确定阻断。只审源与纯合成原包，不运行浏览器/登录/网络/SQL/实际入口，不修改公共文件或历史原件。

## 一项具体发现及修后验证

原 driver SHA `42bccdaa82b4a61a49d30c8ed19421bd412212d726d1f618eedcdf3192f5f6ea` 的 `run_owner_pet_positive` 在校验 assets 方法存在之后，未核 driver 所选 profile 与 guard 构造 profile 相同。实际公共函数的纯反例：driver7 + guard2（反向同理）都能过 target/fresh observe，直到已形成合成施法结果、独立 cast_proof 才拒绝。此是发送前配对检查缺失，不是错误99能形成成功收据。`profile-mismatch.json` 保留两方向反例，没有执行发送。

Root新增三行入口 require：精确 JSON 比较 assets.profile 与所选 profile；仅默认2/7兼容完全无profile属性的原T1475守卫。位置在读host、started标记或DOM之前。`profile-binding-after01.log` 六项直接调用真实run入口：两方向错配均在触host前拒绝；两个正确新guard接受该门后立即测试停止；原T1475无profile仅旧2接受、新7拒绝。全部零DOM/零POST，不把接受入口门称完整flow通过。

原源按读时已记录SHA从新源逆去这三行精确重建，存 `driver-reviewed-before-profile-bind.py`；其SHA与原读时42bcc…一致。最终文件仅这三行差分，未机械重复22项。

## 实际检查范围

`check02.log`：22项纯本地检查通过。

- 复用原T1475八组资产检查，分别对默认2和显式7运行（16组）。只去掉旧check导入时注入旧proof的步骤；调用真实公共driver proof、新pure模型、完整assets和PetLifecycle/owner reducer。旧函数对象变partial的身份断言改为检查其真实`.func`，没有替换资产门。
- 双顺序相邻MP/99：旧60MP、skill2与新50MP、skill7分别通过；错99技能/错成本/错body/错receipt/缺99拒绝。两种完整结果、自然尾与原T1475默认2重放输出精确相同。
- 全八宠原120B/当前投影/代次、九个时效物品、全部库存装备、GP/XP/SP/旧技能、预算、任务、44、主人effects与身份保持；未知包、宠下降/非生命/synergy/时效变动、源丢包/重复/未来边界/异epoch/额外请求均拒绝。尾部只接受实际自然BC/BD归约，明确不是后来完整快照。
- 同毫秒新原包不能借before边界归属；自然主人MP上升后按新的真实前像恰扣50可过。未将前后净差当相邻消费。
- profile被partial冻结；后续换为另一技能收据、撤销能力或篡改成本均拒绝。新能力集合未知/重复/乱序/非法不能回落旧能力，新7缺集合拒绝。不存在宽松任意profile。
- AST核所有原driver非本项函数/类和顶层CLI分派不变。仅新增封闭profile selector并改target/proof/run三函数；无新增CLI、登录、恢复或close调用。assets除constructor与成本参数化的_replay，其余方法AST不变。

两组fixture使用已归档866派生完整entry和现生产decoder/intent生成未来合成包，不是实际新施法/真实7结果。T1473历史check内会注入旧模块，因此本轮复用了其公共proof边界而未原样导入该旧注入脚本。没有模拟ACK替代真实纯证明。

## 原失败保全

`check01.log`：首轮自然上升正例误从已满MP直接+1，真实living-owner门正确拒绝；另循环class变量使一组旧检查被重复发现。已保留首源 `check-before-fixture-fix.py`。仅修本地合成夹具：同步原66中的唯一14stats段与公共前像降低5MP，再观察真实BD+1；删除重复class引用。`check02.log`为22项通过。不是产品缺陷，不改历史actual。

## 限制和交付

这里只核同entry完整保护、profile配对与双证，不提供新的历史885→fresh资产桥、实际租约/认证/close证明。自然回复/原尾仍不证明宠增益效果或保存；原主人MP差异和活动宠生命债保持。正常UI选择/取消/刷新整流程由root隔离Chrome验收；本审未运行它。

文件：`check.py`、两轮日志、`profile-mismatch*`、`profile-binding-after*`、两份 source SHA。`source-sha256-after.json` 为最终读时pin，`manifest.json`覆盖原失败和全部本次产物。完成停止。
