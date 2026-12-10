# T1374 · 独立807普通购买provider

基线 `3e056a43a98c247c29b73c92cd39d7c9bb648ae9`；仅添加807普通购买资格，复用现有shop/session/API/UI。root已完成T1372当前配置核对；本任务没有实际807购买、染色、恢复或保存，也未访问SQL、网络、凭据、浏览器、服务或共享缓存。适用上级AGENTS为空，无额外规则。

`gateway/shop_purchase_profile.py` 独立追加 `ordinary-807-v1`：type2、raw_max_count0归一max_count1、普通count1与option/option_level/duration/synergy/synergy_level全零。完整22配置为807/2/200及19个零。源为T783原807行offset102690、原server/table SHA和原证SHA；没有继承806的证据字段。T1366已核普通来源、T1371为范围合同。当前配置引用T1372实际压缩归档及解压SHA：

- 归档 `docs/evidence/t1372-current-configuration01/t1372-current-configuration01.json.gz`：`109596e2da3596d0ee00492947d777cbef9fc2c2bf85244396ac40480f70fb77`。
- 原JSON：`ad32a59315a4d5cead59908c4e3533bd34b0fc03560627277ec12732b0aa1c2f`；完整1×27真int，item/effect各唯一1，效果5/200/23017，complete/console退出/source/evidence/offline稳定均true。仅配置事实，不是商店目录或购买实样。

历史目录slot1/14及100不写入provider；item.price200仅配置来源，现完整9C决定目录行、报价、税率。原NPC政策及tax100门保持；808等未知项仍不支持，旧806固定入口及所有原有交易机制保持。新provider无文件读取/解压/连接行为，证据核验只在离线测试。

旧76个profile保序紧凑JSON逐字相同，SHA `ee3333497b99ca47e97a6e34994547e3cfecff7b5516ff68b70f168ad0e7be48`，原输出封存 `var/t1374/old-profiles.json`。旧测试仅改三行必要期望：unsupported列表移除807，两处全量枚举加807；原806/3704及其它字段和语义断言不变。

新增 `tests/unit/test_dye807_purchase.py` 8项：原证/实际全字段与双SHA；旧输出/副本隔离/类型与未知ID；动态报价/count1；双证两顺序/不堆叠/首空；五aux与非目标/GP异常/终态锁存；真实Standalone普通API分派合成9C→9D→85/BE；现身份/税率/数量/未知商品门；完整68不得补部分807收据。重复807目录的合成slot1/2分别211/137，实际选择slot2发原9D；旧袋0已有807、袋2为806，新记录必须首空1。全部事务数据明确synthetic，未mock生产provider/普通模型/dispatcher，也不冒充新色实际页面验收。

本树早于root归档提交231836ba，测试只读逐SHA复制归档至独占var，不重复提交docs证据。新测试默认读正式归档；本树使用显式测试环境变量，集成后可省略：

```sh
PYTHONDONTWRITEBYTECODE=1 T1374_CURRENT_CONFIGURATION_ARCHIVE=var/t1374/current-configuration.json.gz python3 -m unittest discover -s tests/unit -p test_dye807_purchase.py -v
PYTHONDONTWRITEBYTECODE=1 T1374_CURRENT_CONFIGURATION_ARCHIVE=var/t1374/current-configuration.json.gz PYTHONPATH=tests/unit:gateway:tools python3 -m unittest test_dye807_purchase test_shop_purchase_profile test_ordinary_purchase test_shop_purchase test_ordinary_purchase_session test_shop_purchase_session test_shop_integration -v
```

`new-01.log`：8项首轮通过；`related-01.log`：95项首轮通过（含新8）。没有测试失败，不制造失败记录；没有跑完整默认套件。`git diff --check`通过。正常页面、部署加载及唯一真实购买/染色由root另验；本任务不扩大NPC权限、808、其它染料或全保存。所有交付文件与独占原日志/来源副本指纹见 `var/t1374/SHA256.json`。有限单提交后停止待root顺序审查，不自行集成。
