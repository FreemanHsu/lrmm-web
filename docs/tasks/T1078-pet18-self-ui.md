# T1078 · 宠18施法宠自身目标 UI

共同基线 `78c5b95b`，独占分支 `codex/t1078-pet18-self-ui`。已实现、离线检查通过，待 root 集成与正常页面验收；完整1707客户端持续目标未完成。

读取 T1077完整合同、CURRENT、CONTRACTS有效索引及T1015/T923、FEATURES相关矩阵、T1076、t908/t923原证说明、现pet_positive模型/session/UI和相关JS/浏览器测试。只修改本任务归属的 UI、独占测试和本文，未改公共HTML、后端、其他工作树、配置或共享缓存。没有HTTP、实服、SSH、SQL、角色或服务/进程操作。

## 交互与证据边界

正常技能面板目标控件由root提供：`select#pet-positive-target`，值`owner`与`self_pet`。缺控件旧页面默认owner且不能通过selectTarget打开self。旧仅casters能力兼容；self必须明确self_casters数组及精确own-pet18-level3-self-pet-v1 profile。空、缺失、未知或畸形能力不能放行。切换目标取消预览，pending/unconfirmed禁止切换；当前caster、代际、完整属性、静止、普通战斗、共享锁/宠CD继续核对。

self目标精确四字段kind=caster.slot、id=owner实体、entry_generation=当前入图、generation=caster.generation。目标、caster、profile、位置及MP冻结，确认仍只POST原五个顶层字段。self实际目标距0，不以主人↔宠8格作为目标距离；owner仍原8格门。双方静止门不变，此差异已向root确认。

owner严格保留三证confirmed与当前完整效果表/空effect5。self收据仅pet_positive_self，成功必须status=result_observed、MP及99成功标志完整、raw_result=1、effect_observed=false；其他状态沿原分类。不能将owner45或当前世界状态补成self成功，不把完整owner表替代宠效果。界面明确施法宠当前效果未知，无当前效果计时/增益/动画操作。原owner表现隔离由root与既有严格Presentation负责。

owner/self共享请求ID排他和冷却，旧流、旧入图、换代、迟HTTP与历史不能重新发或改终态；未知传输/未确认只沿原一次同步。快捷栏仍三字段本机偏好，无新增目标协议，激活只进入当前面板所选目标预览，最终须确认；默认owner旧测试保持。

## 已运行检查

- `node tests/js/test_pet_positive_self_ui.js`：14组通过。含三槽UI选择/取消、精确单请求、完整预览失效、双证两序、错caster/代际/其它宠、全部256原码×证据位×7状态矩阵、无主人效果补证、终态/迟HTTP/旧流/新epoch历史、共享CD/ID排他。
- `node tests/js/test_pet_positive_ui.js`：23组通过，包括旧六种三证顺序与完整效果门。
- `node tests/js/test_pet_positive_quickbar.js`：14组通过。
- `node --test tests/js/test_pet_positive_presentation.js`：13通过、1跳过（可选原资产路径未提供）；不称全部14通过。
- `node --check web/pet-positive-ui.js`、新browser脚本AST语法及`git diff --check`通过。

本次未出现失败运行，无历史失败被覆盖。新浏览器脚本仅已语法核，不声称已运行：root集成公共HTML后可执行`python3 -B tests/browser/test_pet_positive_self_offline.py --output var/t1078-self-browser-01`。沿既有正常I页隔离harness，11项预期检查、桌面/430宽截图、实际共享dispatcher与self无owner表现；必须实际运行再验收。没有完整默认回归、实服、原视听/Windows、当前效果/自然结束/收益或保存结论。

## 产物与指纹

全部独有产物在`var/t1078-ui/`，manifest.json记录基线、检查边界与下列源码/日志SHA256。里程碑清理前须保留这些日志和manifest；本任务不清理附件或工作树。

- `web/pet-positive-ui.js`：`b5730b6592afbbcdb5317b1caf1846fe0cc163f36d53956d8f1c7184dde8ce7d`
- `tests/js/test_pet_positive_self_ui.js`：`f45557f9395d8c26c58d1cd19d295687e0f0792aa62bba35e89b10d9ae04d4d2`
- `tests/browser/test_pet_positive_self_offline.py`：`2e37d0c3dd3022d690df98a6f03478be37fee4d5e9662e1acba97e77830681c8`
- `var/t1078-ui/self-js-run01.log`：`fa5367f04f4ee4851ff9a0f6b5b2d55caa1abb05282d8b39997739068645c597`
- `var/t1078-ui/owner-js.log`：`7a0e17d0a42dee1e048db88e8f087b22e5f90fb03c0002fb066f8d2653e6dca8`
- `var/t1078-ui/quickbar-js.log`：`ab5eb540c9225834c58ec817845becda90c92eba9818925cbb632ca06440a80d`
- `var/t1078-ui/presentation-js.log`：`c3daf8a5c342e2328f7977048af8d83905ac8c07acaf2546458d46a687c11137`
