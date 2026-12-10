# T1297 · 普通879后端交付

共同基线 `523af639b715d3540777feece63e8512e04d2b0e`，分支 `codex/t1297-refined-agility-backend`。按 T1297/T1293 冻结合同有限实现，无实服、SQL、网络、凭据或服务操作。

`enchant_profiles.py` 在旧六能力末尾追加 `refined-agility-stone-879-v1`：普通879×1，普通201/5910，固定 option16/level1/randomfalse；完整源字段、普通目标与最大999材料数量沿现守卫。直接复用现 EquipmentEnchant、session/API/共享锁/dispatcher，未修改其源码。

`enchant_purchase_profiles.py` 追加 `ordinary-879-v1`，完整22生成字段由 T1284 原49字段 offset112275 投影，唯一 effect3/1/4。绑定 T1296 当前3×54完整配置报告 SHA `bbf22a153369c5b173a3eda45f39113bb643622960445121b89f490e14f08f8d`，T1284原证与T1182既有普通生成证据分别核SHA。沿现普通购买，fresh目录控制可用性/槽/税/价格；没有新增商人或5910销售授权。

旧六能力与所有旧普通购买provider逐对象及规范化SHA保持。旧测试仅更新五文件的严格全枚举/历史provider切片，以及原未知879反例移至未知880：`test_refined_attack_enchant.py`、`test_refined_evasion_enchant.py`、`test_refined_strength_enchant.py`、`test_option_upgrade.py`、`test_shop_purchase_profile.py`。原历史SHA常量/旧业务断言未弱化。

验证命令（独立树，全部纯离线）:

```sh
PYTHONPATH=tests/unit:gateway:tools python3 -B -m unittest test_refined_agility_enchant test_refined_strength_enchant test_refined_evasion_enchant test_refined_attack_enchant test_equipment_enchant test_equipment_enchant_session test_nonstack_purchase test_option_upgrade test_shop_purchase_profile
```

首轮147项通过（20新、127旧），日志 `var/t1297/tests-01.log`。涵盖两目标、单件/多件/999、材料85→C4→目标85、错option1/2/4/8、result2/3/4、拒绝/部分/缺证/恢复68不补ACK，以及真实Standalone的唯一C3/UUID、owner/代次/共享锁/死亡/完整源和真实普通购买唯一9D/85+BE。无需新的模型或假实现替身。此次无失败运行，未制造失败记录。

`var/t1297/build_public.py` 从真实模型生成 `public-fixtures.json`：15个synthetic cases、30个public快照，含201/5910×count1/2完整阶段、拒绝与固定分支冲突、错误option及三种缺证结束。明确标记 `synthetic_real_model_not_actual_game`，未冒称实际RX/施用/保存验收。后续root负责正常页面组合和实服授权。

原对象前像、兼容核验、生成器、测试日志与全部来源/交付文件SHA保留 `var/t1297/`；最终源码冻结后仅写本交付文档和产物指纹。单提交待root审验，不启动任何实际业务。
