# T1192 · 877精炼回避石后端与普通购买profile

基线293f5d4f，遵循T1192/T1186冻结合同。仅在既有provider末尾追加 `refined-evasion-stone-877-v1`，普通877 count1..999/五aux0，对普通201或5910 count1产生固定option4/level1，消耗1。模型、会话、API、锁、结果/恢复与发送器均复用原实现；878仍未知。旧875/311/319/876完整能力对象及旧enchant购买profiles逐对象不变，含默认875形状，测试保存规范JSON SHA锁定旧内容。

新增 `ordinary-877-v1` 显式列出原22生成字段、maxCnt999/type4/restrict326与五aux0。来源为T1182原s_item offset112003，原49数值逐项与T1191实际3×54核同，唯一effect3/1/2；当前报告SHA `6b056c7c0c52eab1b3eab8a9c87a048d67fb19d2aa9fdea4c40a4abd02f23989`。source/evidence/current/generation元数据均独立列明，没有借用875偏移或旧核验报告。原22字段与同一49行投影测试相等。当前9C仍独立决定营业、槽与价格，877只接受正价；不把历史NPC57报价当当前报价，不增加5910购买能力。

文件仅两个provider、新 `test_refined_evasion_enchant.py`、本任务，以及root逐项批准的三处旧测试兼容更新：

- `test_refined_attack_enchant.py` 能力集合末尾追加877，原非法877负例改为仍未知878（两行）；其余旧876断言保持。
- `test_option_upgrade.py` 精确期望集合追加fixed877 option4/level1，原四能力对象保持。
- `test_shop_purchase_profile.py` 两处完整枚举追加877，原provider断言保持。

新23项离线检查包括两种target、count1清槽/2与999减1、option4/1完整三证；错误option1/2/8及随机结果2/3/4拒绝；缺包、迟到终态、同值完整68、新entry/旧owner无法补ACK；真实Standalone/Connection假传输唯一C3、写前来源与身份复核、共享锁/请求ID。普通购买通过原真实API/dispatcher的85与BE确认及唯一9D、完整68不确认、旧代unknown不重发；精确来源/旧对象指纹、堆叠与首空、非法真类型/aux/未知878/正价和报价变化均有窄例。

有限相邻命令（无默认全套）：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -B -m unittest test_refined_evasion_enchant test_refined_attack_enchant test_equipment_enchant test_equipment_enchant_session test_random_enchant test_option_upgrade test_option_upgrade_session test_enchant_purchase test_nonstack_purchase test_shop_purchase_profile test_ordinary_purchase test_ordinary_purchase_session -v
```

结果159项全部通过（新23项及旧136项），日志 `var/t1192/related-04.log`；git diff --check通过。原失败保留：`before-01.log`为实现前12项/44子例unsupported errors；`narrow-02.log`为新增最初19项通过；`related-03.log`159项仅两处旧完整枚举期望失败，之后按root授权更新，未删失败或放宽产品。`legacy-before.json`保存旧对象完整前像，`sha256.json`保存本批源码/原证/日志指纹。

全为本地纯模型与真实会话的合成传输；T1191真实配置由root先前执行，本任务仅读取归档。没有网络、SQL、凭据、浏览器、服务、共享缓存或主库修改，未宣称877已部署、取得、施用、保存或收益已验。未改通用购买规则；已有附加201不妨碍正常新购普通201的T801行为经相邻回归保持。有限提交后停止待root顺序验收。
