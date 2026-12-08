# T780 · 原群体眩晕固定资源构建

任务：实现T779已确认ef150/ef161/ef411固定包，完成宽图全帧解码，严格按CONTRACTS最新T780–T781接口。共同基线由root分派给出。必读docs/research/t779-area-stun-presentation-scope.md、对应evidence、tools/build_stun_assets.py、stun_effect.py、fireball_effect.py、tests/assets中相邻测试。已确认原脚本及输入hash、声音相同；唯一未知是宽图解码后的全像素，必须检查完整payload、尺寸/记录数与像素。不可重新调查技能规则。

文件归属：tools/area_stun_effect.py、tools/build_area_stun_assets.py、tests/unit/test_area_stun_assets.py、tests/assets/test_area_stun_assets.py及本任务。允许在tools/fireball_effect.py加入显式维度上限参数（默认原512不变，只有固定ef411 wrapper按原SHA+资源名使用更宽上限），不得放宽旧profile。若不需要改共享parser则保持。输出仅自有worktree var/t780-build，不写root缓存。新tree无配置缓存，不当回归；客户端路径可从既有研究常量只读取得，禁止读取私密配置或联网。

交付：可审查提交、测试结果、构建产物manifest/hash和边界。测试需验证实际全部原帧/像素/INA、截断/越界和旧parser限额不变，按风险只跑相关，不全套。原件只读，禁止实服/API/SQL/Chrome/进程控制、修改公共接口或其它任务文件。root独占真实会话。完成停止，root核验后进入待验收。

## 交付 · 2026-12-09（待root验收）

基线d6692d8，独立工作树`/Users/jun/.codex/worktrees/t780/lrmm-web`，分支`codex/t780-area-stun-assets`。实现固定profile、原ef150/161/411全帧及两PCM构建；公开`build_area_stun_assets(client_root, output_dir)`、`--client-dir/--output`与既有`--client-root/--output-dir`别名。支持root将来正常发布到精确`web/area-stun`，本任务实际写入均为本树`var/t780-build`（测试发布路径也模拟到该目录内）。未读配置、联网、实服、API、SQL、Chrome、主库或共享缓存。

共享parser唯一改动是显式`max_dimension=512`参数，默认和旧profile限额不变；固定wrapper先核资源名/原AN SHA，只有ef411传入712排他上界。原8帧完整读到1575971字节，未裁切；ef411 493543像素，最大711×517，整体边界[-361,-238,350,279]。ef150 18帧154213像素、ef161 11帧22188像素，总37帧669944像素。全部像素以独立逐记录读取、每行EOL/完整payload、记录数/字节位置/像素digest以及黑白背景原RGB565 OR/u16结果核对；全部INA逐步及事件/图层、隐藏11步核对；声音原字节及PCM参数保持。

验证（均无skip）：
- `python3 -B -m unittest discover -s tests/assets -p test_area_stun_assets.py -v`：6通过，15.273s；包括13个源pin逐一拒绝、宽图逐帧截断、全部INA、可复现CLI、window/CommonJS一致、失败staging及输出保护。
- `python3 -B -m unittest discover -s tests/unit -p test_area_stun_assets.py -v`：3通过；宽图显式限额、坏记录/截断/越界/像素预算、原SHA门禁。
- 相邻`test_fireball_effect.py` 6通过、`test_stun_effect.py` 3通过，默认尺寸/帧/像素上限与原算术保持。`git diff --check`通过。
- 首次新unit的零宽fixture构造因负unsigned skip报错；已修为合法构造坏尺寸头以实际测试decoder拒绝。是测试fixture错误，无产品失败或更改拒绝期望；完整通过日志保留。

产物（均在`var/t780-build`，清理worktree前由root归档必要证据）：
- `delivery/area-stun-assets.js` 11830284B，SHA256 `cd1fc88b72b481e9bd92ff4d9917e9d3f5904150075944ddf06595a94d00f50a`。
- `delivery/manifest.json` SHA256 `a8c6efe2ce00dfd7223610e27c767ed90adbc550239df499ab3223cf659e51d4`，内含13个原输入及三个输出hash。
- `delivery/0092.wav` SHA256 `1e708742211768dc9b736a8c2df5d33554655443cb529187fca6879436dc813c`。
- `delivery/0093.wav` SHA256 `c765c3a0166316afbd7fc0e725c257306462dd6688ed489251ead64b79fa77bd`。
- `verification.json` SHA256 `0ff40e7a819089d273ba5061b5233deaef2a045737806df167e5f63b8b029b14`，完整时序、全部帧payload/像素hash和产物/四份测试日志hash。

T781已获真实包目录供`AREA_STUN_PACK_DIR`测试。只交付正常行1资源；ef308抵挡、Windows显示/时相/听测和多目标混音、页面接线均未冒称完成。未重新调查原规则或重做已通过MP/95/45实服。交付后停止，等待root有限验收/集成。
