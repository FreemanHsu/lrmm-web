# 本地运行目录与回归数据

`var/` 由本机管理，已在 `.gitignore` 中排除。运行日志、防重记录、账号状态、备份和生成缓存留在本机。离线测试需要的固定输入放在 `tests/fixtures/`，需要回放的历史材料放在 `docs/evidence/`。

| 原本地文件 | 仓库中的位置 |
| --- | --- |
| `var/t1019/original664.json` | `tests/fixtures/t1019-original664.json` |
| `var/t1020/primitives-fixture.json` | `tests/fixtures/t1020-primitives-fixture.json` |
| `var/t1021/t1019-close-schema.json` | `tests/fixtures/t1021-t1019-close-schema.json` |
| `var/t1024/pack-metadata.json` | `tests/fixtures/t1024-pack-metadata.json` |
| `var/t1017/source.json` | `docs/evidence/t1017-growth/source.json` |

T1019 的回放测试从 `docs/evidence/t1019-actual01` 和 `t1019-actual02` 读取报告、数据包及复核记录。第二次回放的基线证明来自 `t1019-actual03/input-baseline-proof.json`。校验使用解压后的原始字节。

以下命令可离线复核 T1020 样本和 T1017 成长数据。T1017 校验需要本地 Git 历史，以读取交付提交中按摘要固定的旧版源码。

```sh
python3 tools/build_pet_positive_fixture.py | cmp - tests/fixtures/t1020-primitives-fixture.json
python3 tools/check_t1017_growth.py
```

旧任务报告和归档脚本保留当时的路径与摘要。复查历史材料时，可用 `git show 7a803e79:var/t1017/source.json` 这样的命令读取迁移前的版本。需要按旧路径重放时，请在独立目录准备输入，以免覆盖正在使用的本地状态。
