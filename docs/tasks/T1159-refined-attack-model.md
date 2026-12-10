# T1159 · 普通876固定附加属性后端准入

共同基线64defce1，独立树t1159/分支codex/t1159-refined-attack-model。已按T1158全文与T1157原证实施，交付待root集成/验收；不是部署或实际使用证据。实际AGENTS核读：/Users/jun/.codex/AGENTS.md为空，树内未发现额外AGENTS。

生产仅修改`gateway/enchant_profiles.py`：追加精确`refined-attack-stone-876-v1`，targets201/5910、quantity1、option2/level1、randomfalse；能力顺序保持旧875/311/319在前、876最后，旧各profile字段及默认875不变。普通876材料count1..999，完整8字段、五附加字段全0；目标仍普通单件201/5910，170及其它ID/非零附加/时长/协同不放行。

现EquipmentEnchant本来按可信profile生成expected_after并区分固定/随机，所以**equipment_enchant.py无需改动**。原C3请求与C4解码、三证、终态/缺证/full68行为保持；876 option1后像冲突，C4结果2/3/4走原固定分支conflict而非借随机结果确认。没有扩新API、owner、锁、重试、随机算法或公共adapter。真实Standalone原api_post/on_packet和send_guarded离线测试证明876通过同一适配接口与写前屏障。

## 有限验证与原件

- `var/t1159/baseline01.log`保留改前876能力拒绝，以及T1157归档SHA核同；原13检查与170匹配失败归档未改写。本任务无测试失败。
- 新`tests/unit/test_refined_attack_enchant.py` **12项**首轮通过，见tests01.log。真实模型核精确能力/源/目标边界、两目标和count1/2/999、材料85+C4+目标85、错option/错量、result2/3/4、每类缺证/full68/迟包不补确认、拒绝前后差异。实际Standalone API/dispatcher核三证全排列/单UUID去重、末件清槽、共享互锁、全部owner及双源写前guard、请求锁等待epoch变化和旧归属包隔离。
- 相邻旧875/311/319加新876共 **77 tests / 4.268s / OK**，见related02.log：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -B -m unittest test_equipment_enchant test_equipment_enchant_session test_random_enchant test_option_upgrade test_option_upgrade_session test_refined_attack_enchant -v
```

旧`test_option_upgrade.py`仅更新精确能力列表期望以追加876；原三profile逐字段保持校验。没有把旧875后像替换876预期。git diff --check通过。测试transport为既有内存fixture，无真实端口、网络/SQL/浏览器/游戏/服务/配置凭据或共享缓存访问。

## T1160交叉入口和待验边界

T1160可只读通过本树gateway路径导入真实EquipmentEnchant，或tests/unit中新`make(count=1,target=201)`与`observe(intent,pocket,event)`（event=material/result/target），每步取真实public副本。profile SHA `a64fd83b0c7d127367966cd84a2f4a2e8ce8356706f3c379eaf2a37f59cb9eac`；未改模型SHA `3362c0b8100dceda5f45577bd2db83437c9c340d5ddc25b082c58d441f3027f1`。不能将这些离线轨迹称实际服务器结果。

root仍须完成当前876完整配置核同、公共/UI集成、fresh合法目标取得与有限真实三证/完整资产恢复验收。已有876历史持有不是本次fresh源；170不替代201/5910。不宣称攻击收益、可穿戴、持久保存、真实拒绝/未决或Windows。交付后停止，不修改旧t1144或主库。
