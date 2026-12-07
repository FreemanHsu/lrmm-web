# T436 首个技能学习、SP 分配与独立重登驱动

隔离基线 `3c88ca046938494e1c9d078291ad8d153d0e220a`，仅新增本工具、unit 和本文。root 唯一实服权；开发仅离线读取现有报告与代码，不访问18800、凭据、实际journal、SQL、进程或主cache。复用T418路径、T420费用和T412阈值，不重启研究。当前完整生产接线由root集成冻结后再运行本工具。

固定T429 reentry01 SHA `20d144acec4855fd41e181d268d2449c639afc8aed342bd76accccd45bef13ad`，只选slot2/name1707120702/type0，057/lv6/free24/GP12000/SP5/空技能，12物品和六variant1宠物全部所选公开字段逐项核对；旧两角色完整02保护。跨会话只排除已约定动态宠物来源/代/原始record字段，保持真实公开资产、成长、title等；本次真实cell/entity/budget保留，不以旧值冒充当前。会话内所有无关公开资产和成长保持。

`--mode run`：实际可见kind5/resource267/id0..63，当前完整collision、两端reported_near16且cell=target=本人当前格、无移动才允许打开。静态(89,118)只背景依据，不猜实体ID；NPC不可见或不近即停，不扩移动。正常原菜单open1→53→72→82→121，每一步当前A7/request/revision与唯一下步选项验证。201只正常网页预览→取消零POST/包→再预览→唯一学习确认。必须当次46+BE+49和匹配A7、current confirmed收据齐全，GP9000/SP5/skill1 level0 allocated0及其它资产完整不变；A7文字不判经济成功。

只有上述通过才能正常I入口选择skill1/3SP，预览→取消零POST/包→再次预览→唯一分配。确认实际48一次、47+46、current confirmed收据及GP9000/SP2/skill1 level1 allocated3；其余资产/成长保持。所有实际HTTP静态body hash、正常截图、菜单、阶段意图/前后态和计数留档；不采集原49或47尾4B。不声称计数证明真实原包顺序。

`--mode reentry`：必须固定完整成功run报告SHA，严格核完整执行、旧02、两业务精确收据/后态/预算和正常单区close。独立只login/select/logout，核所选资产/成长/GP9000/SP2和level1 allocated3保存。**部分失败报告不能作为此模式输入；root需另调度只读被动恢复，绝不能复跑run、201或48补造结果。** 历史收据不作为本次确认，新entry不倒填旧ACK。

每调用一个会话，180秒/1800检查，异常独立35秒/8检查同属正常cleanup。完整复用root独占租约、fresh offline/close（前会话可来自跨服）、PID/cwd/loaded树核对、HEAD/source digest、仅本地HTTP/真实静态白名单及新输出目录。正常本次只单区。HTTP未知/业务未确认/资产变化立即停止后续业务；已尝试close不再POST重试。输出保留failed_stage、已捕获意图/后态与cleanup，root决定后续恢复。

运行模板（仅root集成审核冻结、fresh核验后，不是已执行）：

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/check_first_skill_live.py \
  --mode run --exclusive-root-lease \
  --source-commit <FULL_HEAD> --source-digest <PRINTED_DIGEST> \
  --loaded-gateway-commit <FULL_LOADED_COMMIT> \
  --gateway-owner-pid <FRESH_PID> --gateway-owner-cwd /Users/jun/Repos/lrmm-web \
  --expected-offline-epoch <FRESH> --expected-close-epoch <FRESH_CLOSE> \
  --expected-zone-connections <LAST_CLOSED_ZONE_COUNT> --output var/t436-run-01
# 独立重登重新填fresh参数，替换mode/output，并添加：
# --mode reentry --output var/t436-reentry-01 \
# --run-report var/t436-run-01/report.json --run-report-sha256 <EXACT_SUCCESS_SHA>
```

新进程无last_close用`--fresh-start --expected-zone-connections 0`并省略close epoch。help/digest/tests不执行网络。离线结果交付后补记；实服、正常保存、故障中断和SQL耐久不由离线测试宣称通过。每里程碑root确认子任务停用、验收集成/补丁等价、无独有未存成果并归档必要var后，统一清理本任务worktree和临时分支；不推送、不改main推进方式。

离线交付：18项T436定向测试通过，合并T419/T429共43项通过；复用跨服close前态14项另通过，共57项。16个内联只读浏览器表达式经Node语法验证，help/source digest通过。覆盖完整旧02、角色/epoch/资产/技能精确核对、实际动态NPC及stationary/reported_near、逐页预算、取消零业务、一次学习/一次分配、未知不得继续、缺46/BE/49/A7或47/46拒绝、成功run SHA/失败或错误报告拒绝、独立cleanup预算及换代零POST。未运行浏览器或网关，未采集实服证据，无本树var产物。只读核过root已冻结199783b的NPC267公共choices顺序；不依赖未提交会话实现。

初次工作树写入遭沙箱权限拒绝，随后对明确授权的三个任务文件进行了工具级安全审查后写入成功；无用户审批节点、没有扩展实服权限。完成提交后停写，供root审查；root最新fresh进程的瞬时PID/epoch等不硬编码在工具中。
