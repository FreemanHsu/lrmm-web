# T876 · 技能13当前固定配置核对

root独占只读SQL；基线为提交时HEAD，来源T875与归档t875-area-damage-source。目标：核当前13两级全部20列与原版精确一致，再冻结实施契约。不登陆游戏、不修改DB/规则/存档、不输出凭据。复用check_area_heal_configuration新增固定damage族，heal默认查询不变；LIMIT 3识别多余记录，完整唯一性计数防重复；严格整数/20列/两行，拒绝bool和多余值。

输入：原13两级70/100MP、距8/range4、CD6000/4500，property target t0000001 / PK t0000111。输出var/t876-area-damage-config-01.json与根审归档。两个配置族专项已通过；当前SQL尚待执行。实际成功/随机失败/多目标与恢复均不由配置检查替代。

当前61e7a66源执行固定SELECT：两行20列精确相等、source hashes stable、console正常退出，complete true。归档docs/evidence/t876-area-damage-config-01.json SHA256 0e957543b3937ce01eff64e9b7186a755b18be0eed6b0ba657d898ba38bcb788。无游戏连接，租约已释放。
