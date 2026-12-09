# T906 · 宠20原资源包与208完整基础图

基线为本任务与T907契约提交。只改新tools/build_pet_target_assets.py、新tests/unit/test_pet_target_assets.py、tools/build_gameplay_assets.py及自身任务记录。必读docs/research/t904-pet20-presentation.md、evidence/t904-pet20-presentation/source.json及probe.py、tools/build_area_damage_assets.py、build_gameplay_assets.py、docs/CONTRACTS.md顶部T906/T907包契约。原20源hash及19PE窗口root已重放一致；不用再查公式/目标机制。真实只有result0失败，不称资源真实1/14验收。

实现独立显式--client-root/--output-dir的固定20lv2包：061/185/007与090/091 marked、308普通零帧、97/148/190原WAV、269/208 action3元数据。原输入保留；输出只独占树var，禁止主web缓存/配置/凭据/联网/Chrome/API/SQL/游戏。参考既有builder的严格来源hash/完整INA引用核验、先验证后发布JS；manifest记录所有源/输出hash，未知/缺失/被换源拒绝。不能将RGB555普通308用marked decoder，不能丢零尺寸帧或隐藏步。

同时在现有gameplay builder有限注册208→mh067启用层1，T904钉AN/INA/SCT，加入默认演员集合；导出全部0..5/八方向复用已有实现。269既有输出不得变，不重新导出或改解析器。独占--output-dir可使用既有显式原资源机制，worktree缺配置/缓存不等于回归；无需复制账号配置。给root一条增量构建命令，root负责主缓存发布及旧演员字节核对。

验证默认无原文件纯测试+可选显式原文件构建，关键像素/隐藏/空帧、全部帧引用、208全部方向/clip、原音频和重复构建一致；避免大量镜像测试。交付commit、输出目录/manifest、已过检查和未验边界；所有必要独有var必须列出，里程碑归档再清理。无root公共接线权限，完成后停止。
