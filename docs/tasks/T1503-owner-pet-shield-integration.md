# T1503 · 主人遮蔽术对活动宠公共集成与离线验收

共同基线33f4502492714e10361dbc672b87161539d7d038，冻结接口T1499。T1500纯模型、T1501共享会话、T1502正常I双技能选择由root集成；T1510只核归档与更新本文/CURRENT，未修改公共实现或提交。

## 实现与边界

保留主人2lv7默认入口，新增主人7lv5→自己的当前活动宠。共用唯一API、原私有sender/Connection写锁、主人CD、请求ID与历史。Standalone从已核T697可信provider逐项核两行后公开复数capabilities，旧单能力仍只2。UI增加skill选择，预览/发送冻结skill、level、cost、profile，发送中两个select锁住。7只认主人相邻50MP与匹配99双证，结果为result_observed、effect_observed=false；没有宠倒计时/self动画/收益推断。

root将T1475有限完整资产守卫升为tests/browser/owner_pet_positive_assets.py并复用原self_effect_family driver显式7/5。T1504发现的driver/assets profile错配门已在任何UI操作前补齐；旧2历史无profile兼容保持。原驱动及集成前源码副本保留在证据目录integration/*.gz。

## 已读取的验证

- model01：23项通过；positive-family01：44项通过（组合包含纯模型23、旧会话18与原公共集成3项，按原日志逐项保留）；shield-session01：新增9项通过；public-integration01：5项通过。
- ui01：16项通过；ui-model02：带旧pure轨迹17项通过。monster-integration01原日志保留。
- 正常Chrome离线新7报告16 checks，旧2报告14 checks；passed、errors/forbidden空，source_hashes_stable。报告明确真实浏览器、合成事件/生产纯模型收据，actual_game_server=false、actual_server_receipts=false。四张预览/结果截图已按原报告SHA核对并原样归档；T1510未新增视觉检查，不虚称重新目视验收。root随后目视new7两图的独立记录root-visual-review.json一并归档：预览50MP915→865/7秒冷却与结果宠增益未知分别可见。
- T1504有限资产/原包审查及T1506公共审查已单独归档；T1506无执行阻断，另独立当前真实7模型10条合成轨迹/29份public送UI通过。它不代替实际施放证据。
- 默认：`sh scripts/test.sh`，UTC 2026-12-10 16:40:35至16:48:10，整命令exit0；Python运行8843项含7skip，后续JS/地图/canvas完成，另1可选JS skip。T931末尾为mock Canvas 3000 full-canvas +8 clipped directions，不是浏览器性能或游戏通过。1885源和HEAD期间保持，完整source_sha256在default/start.json。

默认日志SHA：`0f2bc4178ee8139dcb11facff5faf1b185e93c958b5672e5235567a75fbb7185`。原result.json和完整gzip日志均保留。

## 默认之后唯一修改

当前1885源逐SHA比默认起点，只有web/world-player.js不同。以基线原件复核恰好一次字符串替换：“请先结束出战宠物强击选择或同步结果”→“请先结束出战宠物技能选择或同步结果”；没有分支变化。原SHA3ef11748…改为f623979a…，完整值在checks.json。post-default-text-change.json、monster-integration02的6组通过和playshell01通过归档。不把后改文案说成已在原全套内运行。

## 归档与下一边界

证据目录：[t1503-owner-pet-shield-integration](../evidence/t1503-owner-pet-shield-integration/README.md)。34件来源文件逐字归档，日志/旧源码用确定性gzip，全部解压核同；来源路径、原bytes/SHA、归档bytes/SHA在archive-manifest.json，可用verify.py复核。

T1505候选已冻结：绑定885完整末态和三条真实BD尾，15项离线检查通过；实际部署、独占租约、fresh前像与首次唯一7由root另行负责。当前运行后端仍旧af15487f；本任务没有部署、登录、施放、SQL或服务动作，绝不标实服7已过。原880→882主人MP差异及活动宠生命债保留，局部UI/模型/离线资产验收不修复这些债务。
