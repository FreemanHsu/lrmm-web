# T871 · 群体治疗12固定原资源构建

2026-12-09；共同基线 `b1dcb449afff73ca803236f57c433a26be554614`，独立分支 `codex/t871-area-heal-assets`。实现及有限离线验证完成，提交后停止，等待root验收/集成。没有网页接线、Windows对照或实服操作，不改变T747/T751/T870的HP恢复欠项。

## 实现范围

只新增 `tools/area_heal_effect.py`、`tools/build_area_heal_assets.py`、`tests/unit/test_area_heal_effect.py` 与本文；隔离产物仅本树 `var/t871`。公共marked decoder/INA解析器、公共缓存、manifest接线、配置、原目录和共享记录均未改。

- 固定profile `area-heal12-ef120-ef130-ef412-rgb565-v1`，三资源精确AN SHA门控，复用fireball的marked解析器与最终word截断运算；帧/像素上限为15/60825、19/126588、6/643202，不扩公共尺寸上限。
- `build_area_heal_assets(client_root, output_dir)`；CLI `--client-root`、`--output`必填，不读取凭据/配置或隐式选择原目录。生产builder直接钉住T869证据SHA，并检查完整12源SHA、完整INA解析结果、40帧原布局/记录数/payload SHA/解码像素SHA、keep计数、溢出数和边界。测试/复现脚本才从已有 `research_inventory.CLIENT` 取得固定只读原路径。
- 输出仅 `0095.wav`、`manifest.json`、`area-heal-assets.js`，后者全局 `LRMM_AREA_HEAL_ASSETS`。逐效应字段遵CONTRACTS，220/221为两级目标、222为中心；无后继、目标各一次95声、中心无声。保留全部原稀疏像素与INA步表，未用PNG/alpha替代。
- 输出仅允许当前checkout的 `var` 下新目录，或精确 `web/area-heal` 供root未来发布。拒绝原源重叠、已有隔离输出、文件/目录symlink和越界路径；所有源/内容验证后才stage。既有发布按wav→manifest→JS标记替换，此多文件替换并非跨文件事务；本次没有发布。

## 有限验证

主库解释器执行，默认不依赖配置/真实原资源，不把缺少原目录当回归：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p test_area_heal_effect.py -v
```

最终8项通过（0.016秒）：固定profile/pins/caps；损坏/截断/尾随/越界AN；稀疏skip、black、keep30与原字溢出；完整INA层/动作/偏移/事件/帧/transform/flags漂移；每帧摘要/像素统计变异；12源逐个损坏在解码前拒绝；确定性输出/manifest hash/原源不写；输出重叠/symlink/已存在目录及失败不写/发布标记顺序。

初次测试中合成AN损坏向量误把y偏移当width，已纠正为offset10；输出fixture重复返回同一可变文件字典暴露builder对返回字典的修改，已改复制后添加manifest。首个沙箱测试不能创建独立树var，后续仅对授权本树测试/构建申请执行权限，未扩大文件或外部操作范围。最终结果不是原版Windows表现证明。

真实原三资源只完整构建一次：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B var/t871/reproduce.py
node --check var/t871/build-real/area-heal-assets.js
```

`reproduce.py`逐源记录构建前后SHA/size/mtime/mode，全部相同；重新按 `<HHBH` 打包输出40帧像素，全部匹配T869；核manifest输出hash、原wav逐字相同、完整原步序及时间参数，内存再序列化相等。语法检查、CLI `--help`通过。

|资源|帧|稀疏像素|白底通道溢出|联合边界|
|---|---:|---:|---:|---|
|ef120|15|60,825|6,156|[-50,-159,50,-57]|
|ef130|19|126,588|13,514|[-56,-182,56,-68]|
|ef412|6|643,202|34|[-241,-188,242,198]|

总40帧/830,615像素；声音为原49376采样帧、22050Hz、双声道16bit PCM。输出未裁切、未通道饱和、未改声音或服务器状态。

## 产物索引与清理条件

隔离目录 `/Users/jun/.codex/worktrees/t871/lrmm-web/var/t871/`：

- `reproduce.py`：一次真实构建/独立审计脚本；输出目录必须新建，原目录存在时不会覆盖重跑。
- `index.json`：完整源前后核对、40帧摘要、工具hash和输出hash；SHA `ca173b22a0da2d28619a1e699c3120fde112e79cdfb6cc5bbf645ef7bcc6f598`。
- `build-real/area-heal-assets.js`：14,561,074字节；SHA `8dc91ebe68ddb95f272a1a786706ef704a7f2c9ee5c3b6d9a2908a386800667d`。
- `build-real/manifest.json`：1,559字节；SHA `d2cfc197bdab01de8d2c62c8c9a0a4f47caf062d8d98a2a0654f7d649b9bd052`。
- `build-real/0095.wav`：197,548字节；SHA `bfda132b4936c6ff754f2eb055ea39f82cc09c12bb7c50bb7c5eabc6713d69c8`。

缓存与上述var材料不入git。root验收/集成并核对补丁等价后，先归档 `reproduce.py`、`index.json`及必要产物/可复现记录，再确认无独有未保存成果才可清理本树和临时分支。当前尚未满足root验收/归档条件，不能直接删除。无本任务启动的长驻进程/连接。

下一步只由root接入和有限正常页验证；本任务不声称网页表现、Windows时序/声音混合、远端姿态、拒绝/死亡隐藏或HP持久化已通过。
