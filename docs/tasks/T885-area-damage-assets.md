# T885 · 技能13中心原资源构建

目标：按冻结契约构建唯一新中心ef296完整13帧/56步，引用旧低火球目标资源。修改范围仅tools/build_area_damage_assets.py、tests/unit/test_area_damage_assets.py、tests/assets/test_area_damage_assets.py（如需）、本task；不改公共decoder/scripts/ignore，root接线。

输入T883固定22源pins/AN/INA/三个SCT/声音缺槽事实；输出CONTRACTS精确schema、JS全局LRMM_AREA_DAMAGE_ASSETS、manifest，无219音频文件。沿area-heal builder的显式源/输出边界/临时构建后发布/源漂移拒绝；默认无资源单元测试与显式本worktree var/t885隔离真实构建。不得复制原低火球33帧。

完成标准：全源hash、完整INA与AN各帧decoded hash、562739像素、keep0..30及溢出17358、step18原219事件、无音频219，真实生成结果对原source逐项一致；合理畸形/漂移/路径测试。无需Chrome或经济测试。产物记录manifest，root会自己发布并核同输出。

共同代码基线：本任务单/CONTRACTS同一提交（分派时给完整hash）。必读README、CURRENT、CONTRACTS顶部T885/T886及docs/research/t883-area-damage-visual-delta.md、归档source.json；复用T766/T770/T869既有证据，不扩大静态研究。root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。禁止登录、网络、写原资料/公共缓存/其他agent文件；缺配置非回归。只本worktree离线检查，产物var/t编号，凭据不读不输出。完成交付本地提交、测试/源hash、必要原产物位置与未验证范围，更新自己任务单；然后停止，待root验收。完整系统不因此完成。

## 实施交付（2026-12-09，待root验收）

- 新增 `tools/build_area_damage_assets.py`，API `build_area_damage_assets(client_root, output_dir, *, profile=PROFILE)`，CLI 显式 `--client-root --output`；固定 profile/schema/global 与契约一致。只输出 manifest、JS；目标仅引用两级 low-fireball family，不复制旧33帧，不生成219 WAV。
- 构建前核固定T883证据SHA、全部22源SHA；重新解密7份新旧SCT核全槽等价/中心槽、skill13映射、189行声音表及219缺槽。复用公共marked decoder，完整INA和13帧布局/payload/decoded hash逐项核对；保留56步、第18步219事件、562739稀疏像素、keep0..30、17676个keep30、17358个白底溢出及原范围[-214,-145,199,195]。
- 输出沿area-heal边界：仅本checkout var下全新隔离目录，或精确web/area-damage发布位置；源输出重叠、符号链接、既有隔离目录拒绝。全部字节验证后暂存再发布，JS最后替换；现有发布目录多文件替换不声称跨文件事务。
- 8项无原资源单元测试通过：完整INA/帧摘要漂移、畸形marked、22源逐项漂移、SCT/映射/声音缺槽、profile/库存、确定性manifest/源不变、路径与symlink、失败无输出/发布次序。4项显式真实原资源专项通过：完整schema/22源与mtime不变、INA全56步、原13帧全部像素逐项及摘要/keep/溢出、manifest与Node CommonJS/browser global一致。资产专项默认缺显式环境变量即skip，不隐式打开本地原客户端。
- 实际隔离产物：本任务树 `var/t885/original01/{manifest.json,area-damage-assets.js}`；测试原日志 `var/t885/original-tests.log`；结构交付记录 `var/t885/verification.json`。22源完整hash在manifest和verification；清理本树前须归档这些独有产物，或root已复建同输出并保留日志/verification。
- 复跑：`LRMM_CLIENT_ROOT='<原客户端>' LRMM_AREA_DAMAGE_OUTPUT="$PWD/var/t885/<新的目录>" /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/assets -p test_area_damage_assets.py -v`。单元专项：同python `-B -m unittest discover -s tests/unit -p test_area_damage_assets.py -v`。
- 尚未验证：root公共发布/接线、网页实际播放/生命周期、Windows混音与tick相位、中心完整state2姿态、多目标场景调度、实服与经济操作；这些不在本子任务权限和交付完成断言内。未读凭据/配置，未改原资料/主库/公共缓存/公共decoder；首次默认沙箱写入被OS拒绝后仅对已授权独立树执行工具提升。完成本地提交后停止，待root验收。

本次真实输出SHA256：

- `area-damage-assets.js`：`03dc606878db0952a20d9eb15841f46de7e25210418d32daf92710f69ce7d1e0`（10077608 B）。
- `manifest.json`：`9e146f2202d44fd1364193fab02344e52adc7c3f03b75cfa8f43718adef7a370`（2452 B）。
