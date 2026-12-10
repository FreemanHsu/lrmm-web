# T1386 · 已购807显式染色接续

基线 `2b5f82b6`，独占codex/t1386-dye807-prepared-flow。仅改既有 `tests/browser/test_dye_item_live.py`、对应 `tests/unit/test_dye807_live_driver.py` 和本任务；没有改公共helper、产品、认证、缓存或原actual。无网络/SQL/游戏/浏览器/服务/配置凭据权限，未执行这些操作，也未跑默认全套。

新增显式 `run807_prepared(x,raw)`，没有CLI入口；root先完成已授权slot2认证和独立fresh原包/资产核验。沿原 `dye807_boundary(fresh/resync_before/recovered)`，复用当前染色取消→唯一use-dye→FC/85严格proof→精确头像→硬刷新零POST→一次completed resync→完整entry校验。300秒，流程只允许已记录login/select前缀及一个dye、一个resync；零move/283/NPC/shop/buy/学习/其它经济，root仍负责最终退出。

prepared fresh严格固定111、1707120702/type0/色8569/空装备、六只口袋、GP7982724、唯一袋13普通807完整八字段；不提供任意ID/目标/价格模式。`_Dye807Flow(...,prepared=True)`调用真实 `Dye807Assets(...,prepared=True)`；purchase保持None，不构造purchase receipt，也不将新报告称为完整购入路径。新状态名 `observed_prepared_different_color_recovery_requires_root_review`，原默认run807状态保持。

业务结果通过新增result方法收集：匹配实际request_id的非pending结果或entry变化时，先用明确的 `OwnedSession.snapshot` 原样保存 `dye807_purchase_candidate_unvalidated` / `dye807_use_candidate_unvalidated`，并在dye807_candidates保存before、body、request_count、validated=false。此记录只绕过可能提前抛错的宿主snapshot资产检查，**不绕过接受条件**；随后照旧terminal、真实raw模型proof、one_command、flow guard及root接受snapshot。confirmed/public但缺原FC仍必须失败；partial/rejected/conflict也先留档后失败，不能借候选记录补ACK或续做。默认购入路径同样获得该记录修正。原failed没有被改写，原缺失actual after没有被构造。

原T1377 report仍failed/Exactly one transaction write required，仅到before_buy，未有成功购买后像快照；before→正常offline末尾计数为157+1和None+1。现flow导入的 `test_equipment_enchant_live.one_command` 使用 `test_pet_heal_live.writes`，已经排除None；错误文本来自资产helper另一严格计数门，本任务没有多修公共计数方法。该helper由T1385修正真int/有界/同连接单调/恢复清零，T1386只按冻结依赖组合。计数窄测用真实前/末数字包裹synthetic同epoch对象，只测函数口径，明确不是补造actual purchase后像。

旧806实现从文件开头至T1376标记逐字相同，SHA `d727cbfe94977b495ab0c15bddbcd5d09bc8f9182bab33c0a1cdefebf403959c`，五旧函数逐字测试也通过。默认807仍走原购入/导航，除明确候选记录修正外无新增动作；EXTRA807加入T1385合同、本任务及对应窄测试。

## 离线验证

- `var/t1386/flow-01.log`：旧16+新6控制/候选/计数检查22项首轮通过。
- T1385冻结依赖：helper SHA `1817f78b156e9f45a89c56641c9fa28776cf68fd7b4e6a806a1546c4d2cf4bf9`；fixture SHA `00de1b95992a94a5c3d2bbb6efa3fd43d738afbc9e9496fbec6cc195f7805f59`，提交 `c85eb3c274f1b3aae3b1ccc231461f2bacb40f3f`。逐SHA复制至独占var/dependency，以明确模块overlay组合，不改本树旧helper文件、不提交stub。
- `combined-01.log`：flow23+helper13共36项通过；新增缺FC原证留档反例后 `combined-02.log` 同36项通过。两轮原日志保留；没有测试失败，不制造失败文件。
- 真实prepared组合不mock资产/receipt/raw入口：用明确synthetic完整entry fixture和真实DyeItemUse/guard，覆盖FC/85两顺序、None+1、source13清空/23017、cancel/reload零POST、新完整恢复，无purchase proof。UI/页面等待/头像及root认证钩子只用纯内存对象，不称页面或真实所有权验收。缺FC但public confirmed时，after仍完整留档，proof拒绝，零resync/重发。
- `git diff --check`通过，无默认全套。实际prepared尚未执行，root须另核新fresh与原已证85/BE全部资产/六宠/主人位置及完整退出。

本树组合命令（独占冻结依赖，不读取活跃树）：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 var/t1386/run-combined.py
```

root集成T1385和T1386后可直接：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:tests/browser:gateway:tools python3 -m unittest test_dye807_live_driver test_dye807_assets -v
```

原计数/806字节核查见source-compatibility.json，所有源/日志/冻结副本指纹见var/t1386/SHA256.json。完成有限单提交，clean后停止待root审，不自行集成或实服。
