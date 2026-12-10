# T1615 默认发现测试候选

新增 `test_slot2_exit_assets_public.py`，安装目标 `tests/unit/test_slot2_exit_assets_public.py`。正常 `import slot2_exit_assets`，ROOT按tests/unit标准父级解析；无var依赖、不加载root脚本、不读凭据、不写任何产物。独立unittest类共17项，没有导入旧TestCase导致重复发现。

原877取 `docs/evidence/t1444-completed7-actual01/report.json.gz`（核解压原SHA）与 `packets.ndjson`；原1582仅取 `docs/evidence/t1582-normal-gate003/var__t1582-exit01__report.json.gz` 并核解压原SHA。每个fixture先重放完整877与零尾，随后所有75/B0/新003/HTTP均明确synthetic。原17类正反检查全部保留，返回值/账本不变检查继续。

本轮 `.venv/bin/python -B var/t1615/run_public_test.py` 以sys.modules显式载入原冻结完整候选，不mock守卫；正常测试本身仍用公共模块名。17/17首轮通过，日志 `public-test01.log`。root安装正常import版本后可执行 `python -B -m unittest discover -s tests/unit -p test_slot2_exit_assets_public.py -v`。

原slot2候选SHA eae9d951dc761316b1380537d09755502bdba0de72aad3389ef921ecfcddabf7、原counter候选、原check01/02/03、原README与manifest均未改。本附录及public-test-manifest独立记录新增文件。不宣称现场出城通过。
