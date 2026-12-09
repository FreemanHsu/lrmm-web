# T921 原15/21四family资源包有限验收

2026-12-09；实现基线 d8f702cc，隔离树 `/Users/jun/.codex/worktrees/t921/lrmm-web`，branch `codex/t921-pet-family-assets`。本交付只完成固定原资源 builder 与离线核验，等待root验收/集成；未发布共享缓存，未运行浏览器、网络、API、SQL、SSH或游戏。原源只读。

builder API `build_pet_family_assets(client_root, output_dir)`；CLI显式 `--client-root` 和 `--output`，仅接受当前checkout `var`下未存在、无symlink、与原源不重叠的目录。先固定核53个原源hash、T920证据hash，再解析/校验，全部成功后才暂存并发布新目录；无cache模式、无覆盖现存目录。

复用T906普通308解码器与INA全引用校验、现有marked解码器和protocol crypt。输出独立 `PET_FAMILY_ASSETS`：四family、13资源（12 marked和1普通）、四actor及四WAV。资源完整保留hidden steps、空帧、原anchor/尺寸和像素word。15后继action1与21的3/7级六个随机候选均按固定SCT；`successor_trigger`仅15 base为2，其余null（root明确的运行包约定）。manifest保留完整选中SCT/INA、帧布局与像素hash、actor引用及WAV metadata，运行包不包含反汇编。

## 已运行检查

```sh
python3 -B tools/build_pet_family_assets.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --output var/t921-pet-family-assets-01
LRMM_PET_FAMILY_CLIENT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  python3 -B -m unittest discover -s tests/unit -p test_pet_family_assets.py -v
python3 -B docs/evidence/t921-pet-family-assets/verify.py \
  --pack var/t921-pet-family-assets-01
```

真实原源构建通过：192帧，939354稀疏像素；四actor action3×八方向共472个解析引用，四份WAV均原PCM22050Hz/双声道/16bit，帧数15126/19784/37703/9565。六组测试全通过、零skip；原源测试另外两次fresh构建全文件逐字一致，检查前后53源mtime/hash未变。53个逐一错hash拒绝、缺源/证据拒绝、完整INA/越界引用、fresh路径/symlink/源重叠、失败不发布、manifest hash、输出转义均已验证。早先未给原源环境的测试为5过/1显式skip，随后原源全组已补齐；不混报为两次完整验证。

独立 `verify.py`从实际JS载荷重新计算192帧像素hash并核anchor/尺寸/完整steps，对照T920固定原证；同时核四actor、四WAV PCM及全部输出hash。结果归档 `verification.json`，只声称自身执行的serialized audit；测试和构建执行事实记录在本README。另用Node执行生成JS，核CommonJS导出与global同对象及四family/13资源/四actor/四声音数量，通过。

独有持久var仅 `var/t921-pet-family-assets-01/` 六个输出文件。临时测试目录已自动删除，无共享缓存写入。完整文件hash/大小在verification.json；JS SHA256 `a9b0ee5603b4b15c0c94c0be9cac2e3a9ac597ade860d8856a730dec142f3381`，manifest SHA256 `5c139c8195a3cf238a8db8a12edba4c8799894d4ebc4d1ce57c39b488dab0842`。root验收后可按本命令重建，清理worktree前须确保已重建相同hash或归档这个目录。

## 未验边界与停止

没有Windows实际画面、音频/mixer或同tick相位对照；目标物种action2/声音未导出；无真实0/1/14、MP/恢复/资产验收；无前端模块/正常页/总构建接线。这些均由既有欠项或root负责，静态通过不能标成产品已发布或实服通过。未扩全部地图/演员/动作。开始写入隔离树时sandbox拒绝，随后仅针对已授权任务路径的自动审查升级通过，没有改写原源或改变权限边界。交付后停止。
