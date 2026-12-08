# T842 · 反击术3级别5独立原版表现

基线 `6ebfe41e`，任务树 `/Users/jun/.codex/worktrees/t842/lrmm-web`，分支 `codex/t842-counter-presentation`。本次只读原1707客户端，未联网、登录、API、SQL、Chrome、操作游戏或运行原Windows客户端；只修改本任务新builder/research/presentation/tests与本说明。未修改经济协议、原视觉模块、共享world-player/index/manifest/config/cache。成果为可集成的有限离线实现，不是完整反击战斗验收。

## 接线契约

- `tools/build_counter_assets.py` 的 `build_counter_assets(client_root, output_dir)` 导出 `counter-assets.js`（`window.LRMM_COUNTER`与CommonJS）及原字节`0091.wav`。只允许本checkout的`var/t842-assets`子目录或恰好`web/counter`，拒绝原client重叠、输出文件symlink/目录。子任务实际仅生成`var/t842-assets/assets`；正常完整构建/manifest与生产缓存交root。
- `new CounterPresentation(pack,{now,audioFactory,baseUrl:'counter/'})`；接口为 `reset(context)`、`observe(operation,context)`、`pose()`、`cancelPose()`、`draw(ctx,position,camera)`、`setSoundEnabled(bool)`、`setVolume(number)`、`destroy()`，与SelfEvasionPresentation相同。绘图应放在角色原pass1位置，不能画在地面pass4或借回避资源。
- `observe`只接受当前同一context对象、相同有效epoch的`self_effect/skill3/level5/target self/status confirmed/raw_result1`，MP/99/effect三证均true、`expected.cost=50/effect=3/mp>=50`，非prior_session及未见request ID。公共session仍是权威；presenter不写MP、效果状态、不发请求。45/66/HTTP历史/snapshot不能作为施放信号。reset把快照终态ID列为已见，256ID上限不淘汰重播。
- actor仅已核type0：原action3、direction0、20步交替50/25ms，750ms结束，使用现装备合成动作。root应沿既有角色类型门控应用pose；移动取消pose不停止附身视觉，后者以draw给出的当前坐标跟随。死亡/epoch/资源代次变化须沿现流程reset或destroy，停止旧视觉和声音。新资源不可覆盖现回避/治愈机制。
- 原声音0091一次，默认关闭，沿既有用户声音设置；音量0–1，异步play在上下文失效/超过1675ms未开始时清理，已开始播放可自然结束。声音不影响三证或资产状态。

## 原1707源证与有限结论

`skillinfo`第3行lv5→`spl124`。该script六槽仅slot0启用：active1/trigger1/attach2（目标）/direction0/pass1/action0/ticks_per_step2/offset0/stationary0/sound91/resource270。本人成功99的原处理经`404090`、`401470`、`41aab7`读取本人已学等级；skill3在`41ac7c` switch的索引是3−2=1，**`41b029`原字节0a，case10的`41b024`原四字节e7ae4100→41aee7**，创建单效果后`41af11`设置action3。不走其他技能的随机附加效果分支。self位置差0沿`4483b0`给方向0。

低级映射读取到lv1–2 ef414、lv3–4 ef290；它们不在此包，未借5级表现泛化。7号完全不在此实现。

原ef270 AN共17帧、188844稀疏写像素，INA action0共34步 `[0,0,1,1,…,16,16]`、单层flags32、无INA事件/旋转/额外层。原像素包络`[-81,-117,79,41]`，没有回避的空frame0。通用marked decoder原样复用；混合仍原RGB555贡献＋RGB565背景按keep/30、位移OR后u16写，不转alpha。此资源全部原像素没有白底溢出组合，但不修改既有通用算术。skip不写、keep30/source0仍写并截去目标绿色低位。

原40Hz timer`436180`在step>=count−1时归0/标完成；本包阈值2，因此**1650ms到step33时归frame0，1675ms下一tick清理**；最后正常可见frame16处于1600–1649ms，完整数组名义1700ms不可作为实际清理时间。归0帧非空，应保留完成tick的绘制。状态5500ms由服务器45/66决定，不能由1675ms视觉结束删除。原sound slot loader`4212f4`按91格式化`0091.wav`；22050Hz、双声道16位、29805采样帧，约1.352秒，不把Sound.sct的关联数当文件号。

共享代码窗口复用并逐段与原EXE重核`docs/evidence/t447-evasion-presentation.json`：script loader、target附件、pass1绘制、动作timer、RGB565原算术、声音loader、45状态处理及数字对象等。新增switch两锚点连同完整原资源SHA、script原行、每帧解码hash及生成hash保存在`var/t842-assets/evidence.json`，可以从已提交research脚本重建。完整EXE SHA仍`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`；原完整资源SHA固定在builder。

该结果仅实现成功cast视觉与声音。原99非零value数字表现未导出；反击实际受击反伤/MRAttack结果仍交独立战斗欠项，不预测伤害。缺少实服原包时不声称value必为0；T841后root可复用真实收据/原包做正常页面回放。服务器拒绝、未决断线、lower levels、其他actor类型、Windows逐帧/音频时序、多浏览器和最终正常页联动未验。

## 有限验证与可复现材料

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_counter_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output-dir var/t842-assets/assets
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/research_counter_presentation.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output var/t842-assets/evidence.json
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/assets -p test_counter_assets.py -v
node tests/js/test_counter_presentation.js var/t842-assets/assets/counter-assets.js
node tests/js/test_self_evasion_presentation.js
```

4项资源测试通过：原脚本/分派/全timeline、全部原颜色keep组合对独立x86寄存器oracle的7种背景、畸形/截断/错误原资源拒绝、可复现导出和输出保护。8组新JS检查通过：精确三证与技能边界、快照/epoch/去重不回放、全部67逻辑tick、动作取消/目标坐标、RGB565稀疏写与裁剪、坏包拒绝、声音异步清理、实际ef270包的17帧及完成帧。旧回避23组通过（未载其本地真实包）。未跑全套经济/实服检查，本工作未改这些路径。

生成哈希：

- `counter-assets.js`：`4032a35206c43473a0b7bb9426d7694fc40b8135808f1fc19a0f6fab1cd32894`
- `0091.wav`：`a0e406217a6262ea9742c0399ce480fc2f9b4bc14a2b70a2e2d54821f14b75b7`
- `evidence.json`：`37b80e6a6c9068b2ad0c8981c3c608095f210cfd66b80df1d8b36a6aadedeea5`

首次尝试使用主库venv的capstone发现未安装，随即复用既有原ASM与virtual_read，并未安装依赖。首次直接写worktree受沙箱拒绝，授权范围内的定向提权写入成功；两者不是产品故障。实现/专项首轮全通过；末次仅调整输出白名单以支持root正常全构建，未在子任务写生产缓存。

交付后停止写入；root里程碑先归档本树`var/t842-assets`（包含原包生成资产、source evidence与summary）和必要提交/bundle，核验已集成、已停止、无独有成果，再清理任务树/临时分支。归档前不可只提交本说明就删var。
