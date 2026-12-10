# 只读检索说明

初查旧unit时误用不存在的 `tests/unit/test_pet_leaf_growth_live_driver.py`、`test_pet_growth_live_driver.py` 和 `test_pet_leaf_collection_live.py`，sed/rg分别返回No such file。随后 `rg --files tests/unit | rg '(growth|leaf)'` 找到实际 `test_slot2_growth_live_driver.py` 与 `test_pet_leaf_collection_live_driver.py`。这只是检索路径错误，没有运行这些缺文件测试，不归为产品失败。两次纯候选测试均首轮通过；原log保留。
