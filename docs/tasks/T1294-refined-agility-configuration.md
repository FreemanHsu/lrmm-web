# T1294 · 固定879配置工具

共同基线`41ac191c05a819f96d1373f55523f3ba5330c593`，分支codex/t1294-refined-agility-configuration。按T1293仅改现配置工具、新879窄测试、旧配置测试的一处CLI枚举及本说明。原878真实消费/独立恢复/所选保存已完成，offline828/released只作边界事实，本任务未重放或接触实服。

`configuration(*, material876=False, material877=False, material878=False, material879=False)`追加严格bool且四选一的material879；CLI追加互斥`--material879`，没有任意item/SQL参数。新`_agility_configuration`只在879显式模式惰性读取：

- T1284 `docs/evidence/t1284-next-mechanism/evidence.json`固定SHA `4243f4a9819953456800c4ed93ab1cae484c60d5a1586c9f5fa81d7c14ebb5ae`：879完整49字段、item offset112275、唯一effect offset36388/3/1/4。
- T1182 `docs/evidence/t1182-evasion-source/source-evidence.json`固定SHA `5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1`：只取201/5910两目标，核T1284内原目标映射与原source pin一致。旧包不含879，未从878猜补或复制当前878配置。

固定SELECT仅201/879/5910的49原数字字段、item_count及唯一879 effect_count/type/subtype/value，3×54，末五`1,1,3,1,4`，`ORDER BY i.idx LIMIT 4`保留溢出拒绝。查询仅从旧默认模板做两个固定literal替换。原classify_rows按唯一idx和全部真整数核同，不根据SQL返回排序推断；缺行/多行/重复/NULL/任何一列不同均不通过。来源结构、顺序、数字字符串与唯一effect在凭据/transport前核验；报告沿原形状与源前后稳定门。

旧875/876/877/878四个configuration返回的source相对路径、SQL字节、fields、expected全部与改前保存值相同；缺失879证据不影响旧导入与四模式。`_evasion_configuration`、`_strength_configuration`、`classify_rows`原文逐字保持。main新flag使用getattr兼容旧Namespace调用；旧测试只在`test_refined_attack_configuration.py`的CLI AST参数集合末尾追加`--material879`，其余原SQL/字段/effect断言没有修改。

## 有限验证与冻结材料

`PYTHONPATH=tests/unit:tools:gateway python3 -B -m unittest test_refined_agility_configuration test_refined_strength_configuration test_refined_evasion_configuration test_refined_attack_configuration`：**7新+23旧=30项首轮通过**，`var/t1294/tests-01.log`。新覆盖固定双原证/完整49与54列SQL、各列错误与真类型/唯一身份、旧四pin/lazy缺包、源SHA和结构/effect拒绝、四mode bool/互斥CLI、真实main解析下全mock唯一查询、closeFalse/伪bool/source漂移/异常失败与秘密不输出。凭据loader、console查询、subprocess取HEAD与输出均mock；没有运行任何真实main命令/SQL/网络。

与root独立`var/t1296/fixed-query-proposal.json`（SHA `3bb6110deb5359fd774f578a6e51c6e7669b1fff086794d0d7d29ea6ddc80402`）的query/fields/expected_original精确一致；这是独立本地提案，不是当前查询结果。新query SHA **`7ddf9eaf8fba0fe962178605e91feeb7cb428126bc7e3b0db36f6d491c709fcb`**。工具源码SHA **`86a99c372480f17693975cf8ac3218670c7e7a9c3f6996263248b1b4935eea88`**。

独占`var/t1294`保留tool-before.py、old-modes.json、configuration879.json、compatibility.json、首轮日志和sha256.json。没有本轮失败，不制造失败记录；此前原错误报告保持。未修改产品、公共文档、共享缓存或其它树，没有凭据读取/SQL/HTTP/浏览器/服务/游戏权限。单提交后停止待root验收；当前879配置核对、后端加载/正常入口/实服/恢复/保存由root后续分别执行，不能把工具交付当玩法或当前配置已验。
