# T398 · 单次受伤药水正常浏览器驱动

离线实现交付，供 root 冻结、复核并执行；本任务没有浏览器、HTTP、SQL、凭据、进程或缓存操作，未提交。基线 `ec29cd8d1c8261a08d0a11f441401d4375c3c0fa`。只新增工具、专属单测和本文，不修改生产。

`tools/check_injured_potion.py` 复用 T392 的真实选角、完整公开资产校验、静态实际字节指纹、bounded read、single owned cleanup；自行实现药水预算、发送边界、资产变化核验和正常流程，不继承装备候选或两步装备验收条件。目标显式限制 slot0/arlen1707/type0/level200，普通源18的3704，数量和完整附加字段均 fresh，不固定历史GP、HP、物品或宠物数量。

正常流程仅 login → select → 打开背包、选18 → 点击使用一次 → 双确认、网页结果 → logout。唯一POST白名单 login/select/use-hp/logout 各一次；84总数严格1，无其它游戏发送（仅登录/入图/心跳）。不重做T013取消、防重、故障、刷新或重登。源数量1时允许正常消耗至槽空，不继续其它动作。

HTTP实际放行前重新读取当前owned ready状态，检查无移动、战斗、拾取或其它pending/uncertain操作；普通源记录必须与UI expected完全相同，HP必须0<hp<max<=65535。入图后自然HP更新可以发生，前像在此边界冻结并保存SHA256；已满HP则零发送，源变化、旧epoch或源码变化均阻断。冻结后不得改写前像。参数与runtime不硬编码，当前PID/loaded由root独立证明。

成功必须当前world内同request_id、完整源的use_hp confirmed（当前网关内部HP+源减量双观察契约），fresh同epoch/singlezone，实际84恰1及85/BD增加、源数量恰-1、HP达到边界max并确有净增加。药水收据本身没有epoch或hp_observed字段，不捏造字段或不存在的history；归属由fresh context、发送前空当前收据及唯一请求预算限定。实际页面检查confirmed文字、health文字、权威角色和库存及源格dataset，同时保存前后bag截图。

完整角色、宠物原始record/hash、装备及背包保留。仅允许角色HP/MP数值投影、出战宠物带递增revision和stats/stat_delta来源的HP/MP投影、已保留非源物品正duration的严格减少；每项完整before/after/path变化均保存，duration到0/移除、增长、未知新增字段、max变化、GP或其它属性变化均失败。没有宽泛剔除stats、pets、duration；宠物装备timer或原始record变化不在白名单。自然vitals不归因为药水，原包计数不能证明BD/85顺序或排除同期自然回血。

fresh-start支持刚启动网关 `last_close=null`；否则要求指定前次close完整。根目录var直属全新`t398-injured-potion-*`目录，拒symlink/覆盖。失败只进行一次owned cleanup，已尝试logout绝不重复；替换会话不清理并报告root_action_required。最长正常预算240秒、状态/route预算900、每次等待25秒；清理独立35秒/8次预算。源码包含所有gateway Python/web JS、T392 helper依赖、T397和本任务三文件，tracked逐字核commit，生成资源与实际HTTP字节另核；loaded gateway独立commit核，不能用磁盘HEAD冒充runtime。

root参数模板（占位，不是执行记录）：

```text
.venv/bin/python tools/check_injured_potion.py --exclusive-root-lease \
  --source-commit <完整当前工具commit> --source-digest <离线print-source-digest> \
  --loaded-gateway-commit <实际loaded完整commit> \
  --gateway-owner-pid <root核实PID> --gateway-owner-cwd /Users/jun/Repos/lrmm-web \
  --expected-offline-epoch <fresh epoch> --fresh-start --expected-zone-connections 0 \
  --output var/t398-injured-potion-<全新后缀>
```

非fresh-start改用 `--expected-close-epoch <offline-1> --expected-zone-connections <前次0或1>`。`--help`/`--print-source-digest`只离线；未提交的工具不得执行live。无新一瓶SQL或后续登录保存证明、无故障注入或泛化其它物品结论。T013既有恢复证据继续复用。

离线验证：专属12项单测通过（首次冻前像测试误将safe_error字典当字符串断言，修正测试后通过）；覆盖单次预算、旧context、源变化、满HP零发送、fresh HP更新、双确认、最终数量、未知资产、timer/vitals差异及冻结hash。正常退出的实际HTTP边界再次核本次完整确认及最终数量，防止截图后变化漏检。本任务无独立分支/worktree或必要var产物，交付后停写，由root验收归档并按里程碑清理规则处理。
