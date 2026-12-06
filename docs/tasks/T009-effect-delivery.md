# T009 · es017 有限效果解码交付

状态：实现完成，待主 agent 验收；2026-12-06。隔离 worktree `/Users/jun/.codex/worktrees/t009-effect-codec/lrmm-web`，分支 `codex/t009-effect-codec`，共同基线 `688a40c`。本提交仅六个分派/批准文件；主 agent 已批准 `tools/ina.py` 的 bytes 入口提取。未联网、未调用实服/浏览器、未修改原资源或主缓存。

## 接口与边界

- `decode_effect_an(data: bytes) -> dict`：`profile=es017-rgb565-v1`、完整源 SHA、文件大小、`pixel_fields=[x,y,keep,rgb555]` 与 `frames`。帧含锚点 `x/y`、宽高、声明 `records` 数、`record_stream`、稀疏 `pixels`、绝对 `source_offset/next_offset`、payload 大小/SHA、`<HHBH` 像素流 SHA。记录流保留 `skip/run/source_offset/next_offset`，EOL 另含 `row_width`。缺失像素是“不写背景”，有记录的黑色仍执行混合。
- 只接受逐帧 `0x7531`、非零正尺寸且各小于32768、high skip word为0、正run或EOL、keep0..29、RGB555 bit15=0、全目标范围不溢出的颜色贡献。标记后 x=0x7530 的原 loader 空帧哨兵也拒绝。严格消费帧payload/记录数/行宽/行数/全文件，无跨帧借字节。操作性上限为文件8MiB、帧256、记录像素总数100万，明确不宣称覆盖其他效果。
- `blend_rgb565(source_rgb555, keep, destination565) -> int`：逐5位通道 `s + floor(d*keep/30)`，输出 `r<<11|g<<6|b`；目标低绿色位按原565绘制器舍弃。拒绝不支持的keep、色值、输入类型及任何可能溢出的source/keep对，不发明饱和规则。已知例 `blend_rgb565(0x21,28,0xffff)==0xe75d`；黑色keep29为0xef5d；skip仍保留整个目标565值。
- `parse_ina_bytes(data, source='<bytes>')`：从普通解析器抽出的纯结构函数；`parse_ina(path)`继续相同schema、source basename、完整严格尾部验证和原路径错误诊断。
- `parse_effect_ina(path)`：普通INA严格解析；仅全文件SHA `5b9b9f10301255a81b38529895e81bc7f0a72a577acc8e500179fcd6e52a6184` 且6419字节、6416之后恰为三零的样本显式兼容，增加 `source_sha256/consumed_bytes/trailer_hex/compatibility`。不按文件名或任意零后缀放宽；同内容改名仍接受。`size`保持原文件总长。
- `build_effect(client_root, output_dir)` / CLI：只构建 AN与INA SHA均固定的es017，生成路径限本checkout的 `var/effect-build`，拒绝与客户端资源根重叠。导出 `pixels.json` 原始贡献/keep及记录；`effect.json` 保留原始INA、80个logic步对应20帧、共享效果计数、方向0、逻辑偏移(0,85)、action0在人物前、缺失action1在人物后no-op、越界步no-op。`milliseconds_per_step=null`，不套普通人物计时。

## 验证结果与复跑

使用主仓库已有只读虚拟环境 `/Users/jun/Repos/lrmm-web/.venv/bin/python`（Python标准库与Pillow13.0.0），从上述worktree执行：

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest discover -s tests/unit -p 'test_effect.py' -v
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest discover -s tests/assets -p 'test_effect.py' -v
```

10项unit、5项asset全部通过，无跳过。覆盖人工有效帧、多帧、纯skip行、每一个截断前缀、未知/普通/空帧标记、尺寸/skip/run越界、高skip字、零run、记录数不足/过多、EOL错误/过早/过多、payload和文件尾部、keep/颜色/溢出拒绝。960组目标通道与keep组合以T008原x86 signed magic除法独立复核。

完整20帧、101649个像素各以独立提交内 `docs/evidence/t008-effect-offline.json` 校验 `<HHBH` 重打包SHA、源边界、锚点、尺寸、记录数和首记录；不以被测实现反算期望。参考图每一像素在0、0x4208、0xffff三个背景以独立x86式计算对照；0xe75d、黑色压暗与skip不动均有硬编码断言。两次构建三份产物逐字节相等，伪造INA尾部/未知AN或INA散列拒绝。

原普通INA解析器的四项非缓存回归亦通过：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/assets \
 LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
 TMPDIR="$PWD/var/effect-build/tests" \
 /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest \
 test_ina.InaTests.test_source_sequences_and_nonuniform_holds \
 test_ina.InaTests.test_direction_and_death_offset \
 test_ina.InaTests.test_timing \
 test_ina.InaTests.test_corrupt_input_rejected -v
```

另将 `git show 688a40c:tools/ina.py` 的原解析器在内存执行，与当前解析器对 hg000、mh001完整输出和es017严格尾部错误比较，全部一致。原 `test_export_complete_and_consistent` 依赖正式animations缓存，本任务未生成/读取该缓存，也未声称执行此项。`git diff --check`通过。

## 生成物与接触表

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python tools/build_effect.py \
 --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
 --output-dir var/effect-build/es017
```

已执行exit0。产物均在本worktree被忽略的 `var/effect-build/es017/`，未将原素材/缓存提交。接触表为1240×684 RGB PNG：5列×4行，每帧灰底0x4208/白底0xffff一对；直接显示最终RGB565整数结果扩展到RGB8，明确标注参考而非原客户端截图。已打开检查20帧和标签无裁切。

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| effect.json | 234965 | d8ae5555c23711cd2bcb0644cbe6a44546936fe2549023126a0f6b7328ac2a16 |
| pixels.json | 1809606 | 3d41dbd6df679e94e50cb6b9f09a6735275d85df26c1ae281e405ba1422945e0 |
| rgb565-reference-contact-sheet.png | 206720 | e512f8047e9d4c862f72a4c9424214c0d23ede46ee6e90e9d0be2959512336f0 |

接触表本地路径：`/Users/jun/.codex/worktrees/t009-effect-codec/lrmm-web/var/effect-build/es017/rgb565-reference-contact-sheet.png`。

未知与未验证项保持：555运行显示分支、原版实际显示模式、刷新周期、对象+0x268业务语义、其他效果、网页混合呈现、原客户端同场景视觉对照。当前交付是离线有限解码与RGB565精确参考，未接入网页或宣称完整效果还原。
