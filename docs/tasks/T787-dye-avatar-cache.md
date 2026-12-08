# T787 · 已知type0装备组合的三固定发色资源

任务基线由root给出。目标在现有hair-layer4-v2精确渲染规则下，给806/807/808颜色8569/23017/22176导出已知type0原装备组合及type0空装备组合；不能染全body、猜其它造型或重写渲染器。必读T783研究原FC→layer4映射、tools/build_supported_avatars.py、build_avatar.py和已有对应资源测试。已有颜色算法/动作映射证据复用，不重查所有资源。

修改范围tools/build_supported_avatars.py、tests/assets/test_dye_avatar_cache.py、必要tests/unit/test_dye_avatar_cache.py及本task。为build(client_root=None, output_dir=None)增加独立输出能力，默认仍web；所有构建输出自有worktree var/t787-build，实际不写root缓存。最小新增是两已证组合×新增两个固定颜色，保留原未染65535和8569。index严格真实组合、旧缺图回退规则保持；不要把新颜色造型离线可用说成实服颜色使用通过。

有意义检查：生成index唯一精确key、各组合像素只由既有hair-layer4规则变色、源素材和未染层保持、重建确定性；可复用已有shader测试。禁止读取私密配置/联网/API/SQL/Chrome/游戏/进程控制或旧目录修改。独立树提交代码、测试与manifest/hash，root归档并重建共享缓存后验收。完成停止。

## 实施交付 · 2026-12-09

基线 `d8009d84ef11cbf99562138f023550ae4c72ab13`；独立树 `/Users/jun/.codex/worktrees/t787/lrmm-web`，分支 `codex/t787-dye-avatar-cache`。root明确收束为最小七包：`0:9315:9001:{65535,8569,23017,22176}` 与 `0:0:0:{8569,23017,22176}`，不新增空装备65535或其它造型。root另明确授权仅更新 `tests/unit/test_avatar_empty_profile.py` 中旧builder测试，断言完整精确key和七次唯一构建，不只是修改数量。

`build(client_root=None, output_dir=None)` 默认仍为web；独立输出与CLI `--client-root/--output-dir` 已接。已有 `build_avatar.py` 的 hair-layer4-v2 算法、collect_catalog的旧profile排除和缺组合回退都未改。旧三包的build_basis也保留；新增颜色说明仅资源支持、非实服状态。

验证通过：七项unit（旧六项与独立输出一项），四项原资源assets；均零skip。七包每包72个clip按原AN独立读取重组所有唯一帧，非头发层沿原RGB555，头发layer4按T197已证RGB565算术；metadata/动作/镜像与既有8569基线相等。源文件hash前后保持。两次完整构建22文件全部字节相等；旧三个包的九个文件与 `docs/evidence/t197-avatar-hair-offline.json` 历史hash全部相等。未新增渲染器算法研究。

产物仅本树 `var/t787-build`：`first/` 可供root归档/重建核对，`second/` 为确定性副本；另含 `validation.json`、`unit-tests.log`、`SHA256SUMS`。无主库或共享web缓存写入、私密配置、网络、游戏、API、SQL、Chrome或服务进程控制。

- `validation.json` SHA256：`1a75dda26e07ab0c73244a117cedd9ad72d46038e4f94997573780134ae353fd`
- `SHA256SUMS` SHA256：`0fc719d551aec73efcfd42e2b100afe1ebec94ad7b91c0ccb3353c87f8ba741a`
- `first/avatar-assets.js` SHA256：`373765d99b7690c0be508e47dcb6e16406501ecfdb432523eb899dd4427f6cfd`

复跑assets（会同时生成first/second）：

```sh
LRMM_CONFIG=/private/tmp/t787-no-config.json LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/assets -p test_dye_avatar_cache.py -v
```

unit使用相同隔离环境，导入 `tests/unit/test_avatar_empty_profile.py` 和 `test_dye_avatar_cache.py`；仅将旧测试模块 `OUTPUT` 重定向本树 `Path('var/t787-build/unit-legacy')` 后以unittest运行两个模块。详情及七个测试名见unit-tests.log。执行前确保隔离LRMM_CONFIG路径不存在；源码默认配置从未读取。

交付仅离线资源可用，不代表三颜色药物实际消费/恢复/存档或Windows视觉通过。真实使用、根缓存清单/索引发布由root验收。其它精确组合仍缺图；不降级旧色，不泛化其它造型。待root归档独有var和集成后按里程碑清理，此代理完成后停止。
