# T906 · 宠20原资源包与208完整基础图

基线为本任务与T907契约提交。只改新tools/build_pet_target_assets.py、新tests/unit/test_pet_target_assets.py、tools/build_gameplay_assets.py及自身任务记录。必读docs/research/t904-pet20-presentation.md、evidence/t904-pet20-presentation/source.json及probe.py、tools/build_area_damage_assets.py、build_gameplay_assets.py、docs/CONTRACTS.md顶部T906/T907包契约。原20源hash及19PE窗口root已重放一致；不用再查公式/目标机制。真实只有result0失败，不称资源真实1/14验收。

实现独立显式--client-root/--output-dir的固定20lv2包：061/185/007与090/091 marked、308普通零帧、97/148/190原WAV、269/208 action3元数据。原输入保留；输出只独占树var，禁止主web缓存/配置/凭据/联网/Chrome/API/SQL/游戏。参考既有builder的严格来源hash/完整INA引用核验、先验证后发布JS；manifest记录所有源/输出hash，未知/缺失/被换源拒绝。不能将RGB555普通308用marked decoder，不能丢零尺寸帧或隐藏步。

同时在现有gameplay builder有限注册208→mh067启用层1，T904钉AN/INA/SCT，加入默认演员集合；导出全部0..5/八方向复用已有实现。269既有输出不得变，不重新导出或改解析器。独占--output-dir可使用既有显式原资源机制，worktree缺配置/缓存不等于回归；无需复制账号配置。给root一条增量构建命令，root负责主缓存发布及旧演员字节核对。

验证默认无原文件纯测试+可选显式原文件构建，关键像素/隐藏/空帧、全部帧引用、208全部方向/clip、原音频和重复构建一致；避免大量镜像测试。交付commit、输出目录/manifest、已过检查和未验边界；所有必要独有var必须列出，里程碑归档再清理。无root公共接线权限，完成后停止。

## T906交付 · 2026-12-09

已完成独立 `tools/build_pet_target_assets.py`、`tests/unit/test_pet_target_assets.py` 和 gameplay builder 的208有限注册。固定profile、20源hash及原证hash不变；运行包严格冻结字段，manifest承载完整三INA/帧布局与像素hash、两宠动作元数据、SCT和声音审计。JS在全部来源/引用/声音核对后随新目录原子发布，输出只允许本checkout的全新var子目录；不读配置/凭据、不写共享缓存。普通308逐u16保留像素，不调用marked decoder，空帧不删。208固定mh067/layer1，沿原export_actor导出0..5/八方向，不改解析器或269注册/产物。

原证精确序列勘误已按root通知落实：ef308 action0是frame0×17、frame1..7各一次、frame8×6，首可见step17/第34阶段/名义850ms；旧研究800ms不能作为运行依据。source.json完整INA本来正确，未修改原证或包字段。ef308其它action1..8为frame=-1/flags0无图占位，完整INA仍严格相等；校验器只允许这种无引用占位，所有实际引用逐方向检查。首次构建对此过严及单测macOS临时目录别名假设均已修正，非产品回归，未因此触发实服重演。

验证：

- 默认 `python -B -m unittest discover -s tests/unit -p test_pet_target_assets.py -v`：9项，8通过，1显式原文件测试跳过。默认不需要原文件或配置。
- 加 `LRMM_PET_TARGET_CLIENT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端'`：9项全通过；两次资源包构建的全部5文件字节相同，20源pin、完整INA/帧hash、隐藏步/空帧、原WAV、换源/缺失/未知profile和输出保护覆盖。
- `var/t906/check_outputs.py`显式原源复核：208真实48clips、432步引用、196纹理逐像素与原AN相同；全部0..5/八方向解析相等；208 action3与独立包八方向相等；两次208增量导出全部6文件字节相同。原色值范围96..32767，普通解码合成测试另保留65535高位字值，未按名称裁剪。
- `git diff --check`通过。未联网、Chrome/API/SQL/游戏；没有真实1/14、Windows音画、目标物种action2或根公共接线验收声明。

复现（使用主库只读venv；各输出目录必须尚不存在）：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_pet_target_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output-dir var/t906/pet-target-01
LRMM_CONFIG=/dev/null LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' /Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_gameplay_assets.py --actors 208 --output-dir var/t906/gameplay-208-01
LRMM_CONFIG=/dev/null LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' /Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_gameplay_assets.py --actors 208 --output-dir var/t906/gameplay-208-02
LRMM_CONFIG=/dev/null LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' /Users/jun/Repos/lrmm-web/.venv/bin/python -B var/t906/check_outputs.py
```

给root的增量构建命令即上述`--actors 208`一行。其gameplay-assets.js只有208，root发布时应合并208条目并核旧演员字节，不能整文件覆盖主现有演员集合；共享发布和269现有产物不变检查由root独占执行。

必要var产物（均在独占 `/Users/jun/.codex/worktrees/t906/lrmm-web/var/t906/`，清理worktree前先归档）：

- `pet-target-01/`：manifest.json、pet-target-assets.js、0097.wav、0148.wav、0190.wav。manifest SHA256 `c0357f93bd3feea20599c66410cb52a0d93b88e9cf7eeb6a7156593357e050fd`；JS `8dbe2155a067e559284fedaed97c630b5a2f6b05f6a7cd75a7a43d1b9e51e81a`。
- `gameplay-208-01/`：gameplay-assets-validation.json、gameplay-assets.js、gameplay/208.png，及既有builder附带game-catalog.js/.json、gameplay/items.png；208 PNG SHA256 `8b1de4e97b52d794491d9caf509184fd5a946c6d9c35609add25459486993720`。
- `check_outputs.py`、`verification.json`：可复现逐像素/全引用/重复构建检查及全部产物hash，尤其脚本是未跟踪必要材料。
- `gameplay-208-02/`是重复构建的逐字相同副本，可在归档verification及第一份后删除。原源测试的临时重复包已由TemporaryDirectory清理，无其它独有var。

本子任务到此停止；root验收、归档、集成、发布与阶段清理。真实1/14、Windows播放、208正常页展示及目标姿态欠项仍在主线验收队列，不能因资源包通过而标完整实服验收。

2026-12-09 root有限验收：见evidence/t907-pet20-visual/result.json。对应原证、快捷栏、原资源或表现子范围已集成并核实际代码/正常Chrome；不代表真实1/14或Windows完成。执行者已停止，必要var归档后进入本里程碑安全清理。
