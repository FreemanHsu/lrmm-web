# T1491 · 057 原 BGM 构建集成候选

结论：T1483 最终生成器未发现本次接线阻断，无需修改。候选保留其完整原件/decoder/code-window SHA 门、原始 MP3 字节、`057→101`、volume130/loop参数999。没有推断或更改重复策略。T1490 的同版 consumer 研究及 T1492 播放器接线由 root 单独集成。

## 可应用文件

`integration.patch` 覆盖五文件，逐文件副本在 `candidate/`：

- `tools/build_map_bgm_assets.py`：与 T1483 冻结版逐字相同，不再造生成器。
- `tools/build_preview.py`：world-map 构建后增加 `build_map_bgm(CLIENT, OUT/'map-bgm')` 的 import/call 两行。移除这两 AST 节点后与原入口完整 AST 相同，旧构建顺序不变。
- `assets-manifest.json`：仅追加 `map-bgm/{101.mp3,map-bgm-assets.js,manifest.json}` 三条及说明，279→282。原279条 bytes/SHA完整保持，真实旧缓存279文件逐个核同，检查前后未变。根manifest不由build_preview自动生成。
- `tests/assets/test_map_bgm_assets.py`：三个有限原资源测试，真实builder、标准preview调用和既有缓存导入链；其它preview构建全为显式stub，不以此声称全构建通过。
- `tests/assets/test_stun_assets.py`：仅增加新builder的隔离stub。旧标准preview测试将OUT指向临时项目，新builder若未stub会按固定输出白名单拒绝；这是新增接线必须同步的测试隔离更新，不削弱旧stun检查。

`.gitignore` 已覆盖 `web/*` 生成目录；无需增加map-bgm例外。手写播放器的例外/HTML顺序属root公共接线，不包含在本补丁。`scripts/test.sh` 当前只自动发现unit及列举JS，不运行任何原资源assets组；不为此把需要原客户端的检查插入无资源默认组。沿README既有 `python -B -m unittest discover -s tests/assets -p test_map_bgm_assets.py -v`，可用 `LRMM_CLIENT_ROOT` 指定明确原根。builder CLI仍要求显式client-root和output-dir；test缺原根skip不等于资源验收。

## 验证与发布顺序

`check01.log` / `checks.json`：3新测试首轮通过，真实原源解码、MP3原字节、两次幂等输出含mtime、三条manifest精确值、额外输出条目拒绝、正常preview只调用一次新builder、既有setup_local在错误音轨时写入前拒绝且正确三项可导入。测试setup只使用无config/launcher的独占合成项目，无主库配置或凭据访问。T1483已有20项日志本轮只读核验，不冒称重新执行20项。

`package_check.py` / `package-checks.json`：固定Tar头与gzip mtime=0，两次本地打包字节一致，并逐成员重核三项 bytes/SHA。`map-bgm-cache.tar.gz` 仅新三项，不是完整282缓存包。不同Python/zlib平台的压缩流字节不保证相同；成员原字节/清单确定。

root应在允许共享更新时只运行新builder到精确 `web/map-bgm`，再核旧279仍原样和三项新SHA后应用manifest。不需要为新增BGM重跑整套资源生成器（这轮也没有运行build_preview的其它真实构建）。标准完整build_preview的兼容性为本次AST与隔离调用证明，完整原资源重建另行执行。完整缓存迁移仍沿setup_local的manifest白名单；完整导入必须有全部282项，不能把本三项增量包直接当完整缓存来源。

## 原证与边界

T1480 `docs/evidence/t1480-map057-bgm-source/source-evidence.json` 固定SHA 764e606451aa313dd178252f0249e829e893cd5d77f7128dccd40c38b8db6482；原057完整8列表行绑定原EXE loader/消费链；101.mp3 1281779B，SHA85483ce5c917e89f48ecd7090f4ec20079432375698b713d6c53b6c190a7fc62。T1483三来源与三个纯decoder固定SHA、六代码窗由本轮真实builder再次检查；没有转码、重新采样、生成替代音轨或读取登录文件。

生成器在共享目录三个文件逐一os.replace，属于单文件原子替换，不是三文件事务；完整发布由root控制无活跃使用窗口。生成器保持局限输出目录web/map-bgm或var/t1483新子目录，测试仅通过独占合成ROOT验证共享分支，没有扩大白名单。builder不修改任何其它缓存。

初次候选文本替换把真实 `CLIENT, OUT` 的空格遗漏，精确断言停止。`prepare-draft01.py` 与 `prepare01-failure.txt`保留，修正候选生成脚本后通过；不是builder、原音频或实服故障。未修改任何公共文件、旧源、共享缓存；无浏览器/播放/游戏/SQL/网络/Windows/听感、重复耗尽或无缝播放结论。
