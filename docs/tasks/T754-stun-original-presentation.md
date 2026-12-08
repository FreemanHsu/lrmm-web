# T754 · 当前昏迷术两段原目标表现

状态待分派，与T752/T753共同基线（生产8678c85）。独立codex/t754-stun-presentation，树/Users/jun/.codex/worktrees/t754/lrmm-web。有限目标：原4lv6成功的ef170→ef171、0092/0093、caster姿态组件与可复现独有资源构建。复用T742既有真实成功/45证据，不实际施法。root接正常world/index和正式缓存；代理不改共享页面。

必读CURRENT/CONTRACTS、T750研究及evidence/t750-original-source、T735/T738/T741、现fireball_effect/build_fireball_assets/fireball-presentation及目标binding。T750原probe根重跑JSON完全一致：34帧223617像素，u16截断/keep30不可改alpha。slot0 trigger1/attach2/pass1/action0/speed2/completion25；slot1 trigger2/attach2/pass1/action1/speed2/completion78，前15隐藏step。创建串联且两声音各自创建时一次，45更新服务器状态不截finite动画，动画结束不清状态。离开不启动后继，同代移动附着；瞬时和同tick相位按原窗口最小实现并保留Windows欠项。

仅4lv6 confirmed/raw1且真实live event、mp/success证据及新request_id可启动；snapshot/HTTP/history不播，旧epoch/target/resource/generation不挂新actor；raw14不播第二槽/93，不为视觉改业务终态。抵挡ef308及目标373独立pose/21音轨留欠项；不要扩低级素材或更改已有火球lv5效果。

独占新tools/stun_effect.py、tools/build_stun_assets.py、web/monster-stun-presentation.js、相关new tests/unit/assets/js和本任务单；允许tools/fireball_effect.py仅提炼可复用纯像素decoder参数以避免复制，必须保留原profile边界并跑原资源/像素回归，先报root具体接口。不改其它tools/gateway/world/index/总文档/默认测试脚本/主缓存。输出只写本树var/t754-build（--output新目录），原资料只读；无config生成缓存是预期，必要原目录参照现设置/工具，可显式client-dir但不读秘密。

建议window.MonsterStunPresentation，binding沿T741，observe/retainTarget/targetCompletedCheck/draw(pass1)/casterPose/cancelPose/sound/volume/destroy；最终API先报root确认接线。资产window.LRMM_STUN_ASSETS保留原slot/trigger/pass/INA flags/events、completion及源hash，不能把5500ms服务器状态当素材loop时长。

验证：34帧/anchors/pixelhash、两段/隐藏步/末步归零、只触发一次音轨、目标离开换代/旧事件/newentry、45独立状态、原fireball渲染不回归。只离线unit/资源/Node，无Chrome/联网/API/SQL/账号/游戏/服务/共享缓存/旧目录写入。提交代码/记录、唯一构建产物及hash/未验边界，停止树待root验收。

## 2026-12-09 有限组件与资源交付（待root接线验收）

隔离分支 `codex/t754-stun-presentation`，共同基线 `3dcebd9`。只改本任务、新 `tools/stun_effect.py` / `tools/build_stun_assets.py`、`web/monster-stun-presentation.js`、三项专项，以及经root确认的 `tools/fireball_effect.py` 纯parser提炼。无world/index/gateway/共享记录/主缓存/旧资料改动；无网络/API/SQL/Chrome/游戏/配置秘密/服务操作。原证直接复用T750根验归档及T735/T738/T741，没有重启原规则研究或再次施法。

### 已确认接口与有限时相

`new MonsterStunPresentation(pack,{now,audioFactory,baseUrl:'stun/'})`；公开 `reset(context)`、`observe(operation,context,binding)`、`retainTarget(binding)`、`targetCompletedCheck(binding)`、`draw(1,ctx,binding,camera)`、`casterPose()`/`pose()`、`cancelPose()`、`setSoundEnabled()`、`setVolume()`、`destroy()`。context仍为稳定 `{world,epoch,generation:stream}`；binding沿T741真实actor与key/resource/entry_generation、ownerCell/targetCell/targetDirection/dead。无targetPose接口，不假造373动作或0021音轨。

observe只认固定 `monster_stun/4/lv6/confirmed/raw1`、同epoch、MP+success双证、非prior与唯一request_id；256请求fail closed，与相同会话reset后去重沿T741。额外拒绝显式snapshot/source=http|snapshot|history标签；**真实来源证明仍由root现有live event与snapshot-terminal gate负责**，不能让HTTP/普通snapshot调用observe。raw14不启动任何成功槽，不修改业务终态。完整状态和目标对象均不写入；45不传入本组件，finite结束不清服务器skill位。

slot0在observe创建；同代脚点随动、pass1目标本体后按原图锚点绘制。两槽50ms/步，ef170第25步1250ms完成归零。**只有 `targetCompletedCheck` 这一正常逻辑阶段创建slot1**，draw/casterPose只观察时间不会创建后继。创建瞬时slot1 step0且0093一次，前15步隐藏，750ms后可见；第78步3900ms完成归零后隐藏。长帧首次看到slot0完成时才创建后继，以该实际创建tick为起点；不补造暂停期间未执行的后继更新。每槽completed首次观察tick保留，下一实际不同tick目标检查删除；同tick幂等。连续阶段名义总5150ms，不是5500ms服务器持续时间或Windows动态相位声明。

离开/换resource/entry_generation/真实actor、epoch/stream/world失效清本地实例和待播声音，**删除不触发后继**；同代dead不截有限效果。施法动作保持type0 action3原20步50/25ms交替750ms、九格方向冻结，取消动作不取消特效。root仍需只向已证真实type0装备avatar提供该pose。

0092/0093各自在自己的槽创建时一次尝试，用户关闭时不播放、后来开启不补已创建槽；尚未创建slot1按届时偏好。开始的声音自然结束，不因动画删除截断；未开始的声音在自身效果完成时丢弃，迟到promise/playing不能复活；对象/会话/关闭/destroy释放沿网页既有策略。该立即释放及迟到期限是网页生命周期选择，非原Windows听测结论。

### 纯parser与固定构建

经root确认提炼 `decode_marked_an(data,*,max_frames,max_pixels)`：无profile参数/标签、保留原完整记录与稀疏像素验证。`decode_fireball_an`仍验证原profile并以8帧/100000像素包装；旧blend及严格es017/ef140均不改。stun固定profile `stun4lv6-ef170-ef171-rgb565-v1` 以26帧/210000像素包裹，不注册其他等级；RGB565采用既证原移位OR后u16截断、keep30仍实际写入。

builder只读10个固定原文件（EXE/skillinfo/Sound/spl135、两AN/INA、两WAV），逐一核T750 SHA；构建依赖版本化 `docs/evidence/t750-original-source/evidence.json` 且先核其完整 `5f11db0f...214` SHA。核全INA方向/层/原flags/events/transform/action，所有34原AN布局/锚点/稀疏digest，原PCM采样数/声道/位深。输出 `window.LRMM_STUN_ASSETS` 和CommonJS同值、两WAV及manifest；effects含原slot/active/trigger/attach/pass/action、50ms计数、completion、successor_trigger、creation_sound，完整steps和稀疏frames。sounds数组保持原92/93 SHA/PCM信息，不写本地loop_until45。

```sh
python3 -B tools/build_stun_assets.py \
  --client-dir '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --output var/t754-build/pack
```

`--output`必须是本checkout `var/t754-build`下的新目录，拒绝已有输出/越域/源重叠/symlink；全输入与序列化验证先完成，四文件stage完成后才rename发布新目录。重复复现须用另一个新目录；不读config。root若发布exact web/stun，应另审受控范围并接缓存构建，不由本代理改主缓存。新web文件force-add，未改共享`.gitignore`；root接线需追加唯一手写白名单。

### 专项验证

- 新 `test_stun_effect.py`：3 tests PASS，独立profile/caps、所有65536背景keep30/u16向量、稀疏结构/截断/异常/上限与旧fireball拒26帧。
- 新 `test_stun_assets.py`：6 tests PASS（6.665s），10源pins、34帧223617写像素、14433个keep30/14378白底溢出、全部帧锚点与digest，四背景原乘法移位逐像素oracle、两INA/隐藏flags/PCM、可复现字节和manifest/JS、逐源篡改/INA故障/输出域/已有目录/四文件stage失败无半包。
- 新 `test_monster_stun_presentation.js var/t754-build/pack`：12组 PASS，live收据与身份守卫、连续25ms链式/隐藏/归零/删除、同tick/长帧/回退/无render创建后继、45与状态独立、离开/换代/真实actor/移动/dead、会话去重、750ms九向pose、声音开关/每槽一次/自然结束/迟到promise/失败、固定pack拒绝、裁切/u16、真实34帧全像素渲染oracle。
- 原火球回归：`test_fireball_effect.py` 6 tests、`test_fireball_assets.py` 8 tests、`test_fireball_presentation.js`真实归档pack18组全部PASS；原11帧89347像素、原SHA和旧严格profile边界保留。资产测试在内存临时将测试builder ROOT与OUTPUT置于本树var/t754-build/fireball-regression，所有输出仍在本任务写域；未修改旧测试/生产builder。18组Node只读root既归档T738 pack。
- `node --check web/monster-stun-presentation.js`、`git diff --check` PASS。未跑整个默认suite（不属于本隔离范围）。

首轮新Node的全帧oracle把脚点设x100，ef170最左anchor−106导致画布裁切却断言全部像素；改测试脚点x150覆盖完整包络后通过。产品未为此改变，裁切专项仍单独保留；不称产品缺陷或原规则变化。

原火球资产回归隔离复现方法：

```python
# python3 -B，cwd为本checkout；只修改当前测试进程内变量。
from pathlib import Path
import sys, unittest
root = Path.cwd()
sys.path[:0] = [str(root/'tools'), str(root/'tests/assets')]
import test_fireball_assets as regression
regression.builder.ROOT = root/'var/t754-build/fireball-regression'
regression.OUTPUT = regression.builder.ROOT/'var/t738-assets/tests'
result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(regression))
assert result.wasSuccessful()
```

### 独有产物与验收边界

唯一未跟踪产物为本树 `var/t754-build/pack` 四文件；测试临时目录已自动移除，其余仅空目录。清理worktree前root应归档必要产物或按同输入重建；不自行删树/分支或推送。

|文件|字节|SHA256|
|---|---:|---|
|0092.wav|60548|1e708742211768dc9b736a8c2df5d33554655443cb529187fca6879436dc813c|
|0093.wav|79180|c765c3a0166316afbd7fc0e725c257306462dd6688ed489251ead64b79fa77bd|
|stun-assets.js|3638165|05377959502f2e1fda87cd6275137ef1e9aeba45adc7490d905ce5d0ce391222|
|manifest.json|1433|1958d102d45a2f7706cb45afbc530a1fec56c48d87e91053189134f139ee050a|

完成的是固定成功原资源和独立表现组件，**root尚需正常页面event gate/pass1/目标逻辑阶段/caster与声音/缓存接线及有限浏览器验收**。Windows逐帧/同tick新链相位/RGB555/音频听测、373完整pose与21音轨、抵挡ef308、低等级资源、远端及多实例覆盖仍未验。复用T742真实成功/45证据，不增加实服完成声明。提交后停止，等待root验收集成及里程碑安全清理。

## T754-B · 标准构建与受控发布追加（2026-12-09）

在原 `7356417` 隔离树上有限追加，仅修改 `tools/build_stun_assets.py`、`tools/build_preview.py`、已有新资产专项和本任务。root确认没有另一个manifest生成工具；未改共享web/index/world/.gitignore、setup_local或根assets-manifest，未写任何本树/主库正式缓存，未联网/读配置。

builder现在接受两种受控路径：原 `var/t754-build/<新子目录>` 仍拒绝已有目录；或**本checkout exact `web/stun`**，允许首次创建与重复发布。拒绝其他web目录/子目录、输出目录或四个固定文件的symlink、文件位置被目录占用、与原客户端源重叠。全部输入SHA/像素/INA/PCM验证和四文件暂存成功后才发布；已有web/stun仅逐一替换0092/0093/manifest/stun-assets.js，JS最后，保留无关文件，不替换任意目录。暂存失败不改旧包并清临时目录；沿fireball方式，不把四次文件rename声称跨文件事务。CLI保留 `--client-dir/--output`，增加同义 `--client-root/--output-dir`。

标准 `build_preview.py` 在fireball后调用 `build_stun_assets(CLIENT, OUT/'stun')`，沿现有资源位置配置机制；本树无config不视为缺陷，也未运行其他整套资源构建。测试通过假模块隔离无关构建、使用真实stun builder和已知原资源，验证标准脚本确实调用并产出四文件；所有测试写入均在本树 `var/t754-build/tests` 临时目录，自动删除。

```sh
# 仅root在主库发布执行；本代理未写正式web缓存。
python3 -B tools/build_stun_assets.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --output-dir web/stun
```

**manifest覆盖核查：**包内 `stun/manifest.json` 自动生成并记录原source pins、JS/两WAV输出hash。根 `assets-manifest.json` **不自动涵盖**新目录：`build_preview.py`不生成它，`scripts/setup_local.py`没有glob，而是按其`files`键逐项SHA验证/复制。root发布验收后需沿既有方式加入 `stun/0092.wav`、`stun/0093.wav`、`stun/stun-assets.js`、`stun/manifest.json` 四键与bytes/SHA；无需修改setup_local。隔离实际调用setup_local已验证含这四键即可导入，不在清单的文件不会自动复制。

验证：`python3 -B -m unittest discover -s tests/assets -p test_stun_assets.py -v`，9 tests PASS/8.855s；包含原6项以及受控web首次/重复发布、保留无关文件、逐个输出symlink/目录拒绝、错误源/四暂存失败保留旧包、标准预览真实builder调用、实际清单导入。CLI新旧模式及重建四文件逐字节一致；专项固定断言上述T754原四SHA，**没有更新或替换既有原样本hash**。`git diff --check` PASS。纯像素/renderer未变，本追加不重复完整默认或经济验收。

没有新增需归档的独有文件，仍仅上一节原 `var/t754-build/pack` 四件及空测试父目录。正常页面发布、根manifest四键、Chrome接线验收由root执行；原未验边界不变。本追加提交后停止。
