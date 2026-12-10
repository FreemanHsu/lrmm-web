# T1611 追加：可默认发现的公开测试候选

新增 `test_fireball_low_level_driver_public.py`，拟安装到 `tests/unit/`，正常 `import test_fireball_live`；不读var、原源码、AST或旧31B错误行为。独立8项，未重复运行原7项测试。原15项日志、报告和SHA清单均未覆盖。

保留真实Fireball模型/codec、1与5级能力/成本、权威已学级/错收据/目标代际、完整33B ownerBC与31B拒绝、BD/BC相邻扣费、取消零请求及prepared单cast/恢复/close控制链；页面和transport仍仅合成。原AST兼容测试替换为默认run确实委托原prepare+level5的可观察控制测试。

root已集成的公共driver SHA `d7f983af7d604524849ca17721ac02077675bcd741ed0017f6d4a340658afba8` 下，执行：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:tests/browser:gateway .venv/bin/python -m unittest discover -s var/t1611 -p test_fireball_low_level_driver_public.py -v
```

首次8项通过，日志 `public-tests01.log`；新增指纹独立放 `public-tests-sha256.json`。测试候选 SHA `b3e4695e7a1dde53343117035b6322a97ec8b5ecbea36e94d7ce2aa5bc88f14c`。未修改公共测试或其他源码，无现场操作。冻结停止。
