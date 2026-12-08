# T825 · 319升级配置只读核查工具准备

2026-12-09；root分派基线f4c40523。**工具准备完成，待root审查/提交/唯一执行；没有实际查询、部署配置或游戏证据。** 本任务无API/SQL/SSH/Chrome/网络、凭据读取、进程/配置/缓存/游戏操作，不提交。

## 固定范围与兼容

`tools/check_random_enchant_configuration.py`新增`--material319`。保持原默认311的`QUERY`、`FIELDS`、`EXPECTED`及67列报告字段/结果形状，旧查询SHA256仍为`ea02a2c5ec0f3f3cc6f50c6e4c0a2bfdfd8182c824475138180dbfcc7ea36f27`。新增T822证据仅在319模式中读取；默认导入/311模式在新证据不可用时仍可用。319模式源hash记录选中的T822文件，继续复用工具/transport/原解析器及T790源hash前后稳定、严格整数匹配与`console_logged_out is True`门槛。

319模式固定一个有界SELECT，2314字节，SHA256 `af2e02049db6fb7f0823f8e827dc4355030d1825829a61c3b18e921ff2136f78`。精确allowlist只有所选query，没有任意SQL入口，复用`owned_console_query.run_fixed_query`的12000字节上限、单次传输和退出证据。

精确60列，顺序为：

1. 1–49：T822原319行除name的全部数值字段（保持原字段顺序与大小写，包括`maxCnt`）。唯一非零值idx319/type4/maxCnt999/equip_type2，其余0。
2. 50：319物品行数1；51：rank0行数0；52：rank3行数1。
3. 53–55：`s_ItemRankInfo.ect_up_rate=130`、`ect_up_down_rate=34`、`ect_up_broken_rate=40`。
4. 56–57：`s_OptLvInfo`中`opt_lv=2`行数1及`enchant_rate=25`。严格取下一等级2，不查当前等级1，不查未参与本流程的gamble_rate。
5. 58–60：`s_npc_sale`中npc_idx77/sale_idx319行数1、sale_type2、buy_ratio50。

各标量缺行/NULL输出-1不通过；物品缺失返回空表不通过；物品重复最多返回2行并检查count，子表重复也由count拒绝，不能靠LIMIT1隐藏。201/5910完整配置、NPC77本体继续复用已有可靠证据，SQL未重复查询。

## 有限离线检查

新增`tests/unit/test_option_upgrade_configuration.py`，7项通过：固定只读单SELECT/作用表/真实投影列数与长度、精确期望、缺行重复/畸形、全列异值和非严格数值（包括bool）、默认311兼容、可选新证据懒读取，以及完全mock的CLI选模式/单allowlist/登出和源hash门槛。mock测试不读取凭据、不调用console/SSH/git、不写实际报告。

```sh
python3 -B -m unittest discover -s tests/unit -p test_option_upgrade_configuration.py -v
```

`var/t825-review`含改前工具、默认311基线JSON、`inspection.json`（query/fields/expected及字节数/hash，明确offline_only）、`tests.log`。没有实测配置报告。`git diff --check`通过。

## root唯一执行命令与后续限制

以下仅作为reviewable命令，T825未执行；root遵循现有唯一操作权与正常登出约束，填写既有私有setup文档路径，使用新鲜且不存在的直接var输出：

```sh
python3 -B tools/check_random_enchant_configuration.py --material319 --setup-doc '<既有私有setup文档路径>' --output var/t825-option-config-01.json
```

省略`--material319`仍执行旧311模式，不因新模式改变旧范围。当前配置一致只能说明配置，不能证明加载内存、实时库存/9C、购买、升级随机结果、恢复或存档。真实319普通取得及三证确认/相关恢复仍由root后续安排，不能据本任务标验收完成。

## root实际配置核查

源1385626下唯一固定60列SELECT实际通过，console正常退出，源hash稳定；报告docs/evidence/t825-option-config-01.json。没有游戏会话/资产操作，不能据此声称真实目录、购买或随机结果。root据完整319行与已证普通MakeNew/零价双证接入精确商品profile。
