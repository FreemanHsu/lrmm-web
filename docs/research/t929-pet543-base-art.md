# T929 · 543基础演员的有限来源审计

结论：543卡鲁昆的基础演员尚未接入；不能沿当前单层普通AN导出器直接注册。root收到双层事实后明确允许本任务以固定来源、拒绝测试和欠项收束，19正常入口继续推进。未修改builder、默认44演员、公共decoder/renderer或主缓存，未产出可发布543 PNG/JS包，也未声称离线图像、实服或Windows显示已验。

## 固定来源

共同基线 `3a632ce9ff7d7e715adf0828e6821ab702cb0d2d`。T919 `docs/evidence/t919-pet15-actual01/report.json` SHA256 `6c55f72899ed5c419c4ee6f0eda65bfba634cfae69cf25f1c9bcb04f8e91b818` 的 `initial_assets.pets` 仅抽取543三只：slot0/1/2、Lv200、variant0。不做账号、状态或资产修改。

原monster.sct行：`543 卡鲁昆 124 124 0 10 2 550 0 0 2 0 0`。SCT附加effect为0；但这不意味着INA内部只有普通本体层。

| client-root/data相对来源 | SHA256 |
| --- | --- |
| script/monster.sct | accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820 |
| sprite/mh124.ina | cb87af80fce0df873af6e07e958f2c5af6d54337afa636937718269cdad7d631 |
| sprite/mh124.an | 86ac134552d0df95119797f68424200d5383c89230310773e261160ef393c2e8 |
| sprite/mh248.an | ef7e70e3f1a797a002d2e0f4e8caf21dc0939c64607e667d2f8ad80a26ef374b |

mh124.ina启用layer0=mh124、layer1=mh248，都是八方向、五bank，stride分别29/68。其余六层关闭。mh124是145帧普通AN，21空帧；mh248是340帧marked AN（0x7531）与72空帧（0x7530），非空部分共1,349,088像素，keep覆盖0..30。不能以普通RGB555解码第二层，也不能丢弃它或借其它物种/技能效果。

六动作0..5分别24/16/24/24/12/25步，48 clips、1000步；逐方向独立重算bank与镜像后，1984可见层引用均有效且无引用原空帧，16隐藏层引用均为action5末步双层frame−1/flags0。空帧存在于源文件但被动作5方向偏移避开，不能误判为实际动作缺图。动作2和3的零起始step6各有event175，其余事件为−1，未播放声音。

动作0..4的layer0层序为 `[0,0,0,1,1,1,0,0]`，layer1互补；动作5分别全0、全1。动作4两层都含非零raw_aux `(-3,0,0)/(3,0,-9)/(-2,0,-10)/(2,0,-11)/(-1,0,-12)/(1,0,-13)`。动作5方向偏移 `[1,0,1,0,1,0,1,0]`，其它动作全0；rotation均0，可见步flags32。

## 复用判断与下一实施边界

现 `build_avatar.py` 已有多层排序、可见flag、镜像与普通AN合成；`build_character_creation_preview.py` 有原45b900顺序证据，但对非零raw_aux明确拒绝。两者没有混合普通/marked层与543动作4位移的可直接复用实现。`effect.py` 的marked解码器限制256帧且不接空帧；`fireball_effect.py` 的参数cap最高26。审计脚本按原容器边界逐个完整非空帧构成单帧输入，调用现marked parser核像素，空帧单独记录；没有修改或绕过生产构建器限制，也没有发布新运行资源。

最小后续方案需要独立授权的有限543 mixed-actor路径：保留两层各自源格式、逐步层序/镜像/锚点/隐藏字段；运行绘制时按原序交替绘制普通层和依赖目标像素的marked层；先核明action4 raw_aux的原坐标语义，再接动作4。不能预先烘焙成单个透明RGBA图集并宣称与所有背景等价。需要对动态背景、前后层交换、空末步及全部引用作像素/锚点核对，再由root正常页验收。原战斗速度、声音175、19技能效果和Windows对照仍独立欠项。本任务不进一步扩张框架或PE研究。

## 验证与交付

新增 `tests/assets/test_pet543_assets.py` 三项通过（原源实际存在，零skip）：固定自有样本/SCT/AN/INA来源和结构；543不进入默认演员、不破坏现注册；`builder.build([543], isolated_output)` 抛出 `unsupported enabled layers [0, 1]`，且未创建输出目录。没有生产或旧资源变化，因此不重复全套旧演员图像与经济验证。git diff --check通过。初版审计脚本假定marked容器没有空帧而失败，原日志保留；调整的是源审计脚本，未改产品或原源。

所有独有材料仅在 `/Users/jun/.codex/worktrees/t929/lrmm-web/var/t929/`；清理前须归档以下六个文件（tests仅空临时目录）：

| 文件 | SHA256 |
| --- | --- |
| audit_sources.py | 1c0a1f32505799afaf8da46418f671225db2c844690ee556e10f834dabb962d7 |
| source-audit.json | 2679a3c453083b00c5902d4494d3cffce3d15dd687070e3c74ffaa1252412229 |
| source-audit.log | be80b3f922d38a522ab03fb24f43282a691ef1232048900be8a3aeaa40a265b3 |
| source-audit-initial-empty-frame-assumption.log | 972c9e8d2bbdcdf675bd11242d9ef4053b31070a27192ebcf5b88c16242b8af8 |
| pet543-tests.log | a528513a855e679da70d408aa7bc9f524b9363b4cfd0592123f76cc13be929ec |
| artifact-sha256.json | 上述五文件的路径、字节数与hash清单 |

`source-audit.json`含完整INA、340 marked帧布局/逐帧解码hash、2000层步骤引用和计数，不含凭据或额外角色私有信息。原AN/INA只读，未复制进交付。

复现（本checkout、主库venv只读、输出仅本任务var）：

```sh
LRMM_CONFIG=/dev/null LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' /Users/jun/Repos/lrmm-web/.venv/bin/python -B var/t929/audit_sources.py
LRMM_CONFIG=/dev/null LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' LRMM_ASSET_TEST_TMP="$PWD/var/t929/tests" /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/assets -p test_pet543_assets.py -v
```

只提交有限研究/任务记录/测试；root决定有限验收、归档和本里程碑清理。没有主缓存、游戏/API/SQL、Chrome、网络或服务进程操作。

Root723791c2有限集成；新3资源检查零skip，独立重跑完整审计与原source-audit.json逐字一致。必要审计器已移入可追踪tools/audit_pet543_sources.py，使用`--output var/t929-root-audit`等fresh目录；原var工具和失败日志留待归档。543尚无可发布演员，后续T931仅这一混合演员实现，不用研究完成冒充功能。
