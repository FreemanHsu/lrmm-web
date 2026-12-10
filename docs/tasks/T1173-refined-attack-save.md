# T1173 · 876 首次流程固定所选保存模式

共同基线 `06530953`，按 T1173冻结合同、归档T1172及T1165/1166/1174实施。仅原 `tools/check_enchant_result_save.py`、新unit及本文；独占 `var/t1173`。只读理解T1176外壳，不导入/执行临时外壳，不查询或读取凭据。本批没有实服、HTTP、SQL、浏览器、服务、主库或公共缓存操作。现祖先AGENTS为空。

显式互斥 `--material876`，沿既有参数 `--setup-doc/--report/--output`。main仅增加flag及独立early-return，默认875/311/319/5910所有原顶层AST节点和main其余语句保持原样，兼容证据 `compatibility.json`。新mode才lazy加载已集成实际 `refined_enchant_proof`、资产helper及模型；旧mode不依赖新增报告/归档存在。

固定SQL与T1172文本精确核同：5167 UTF-8字节，SHA `1dc81ee82f44a9ea72ec4c4d790f4939cfe51fe12c1d36109563f8330d98210a`。仅id1/slot0/type0/BINARY arlen1707携带GP，8593/876/201跨socket COUNT/SUM、真实socket_type/socket_num和完整8存储字段，41整数列。无bank/auth/其他owner，不拼报告/CLI数据到SQL，不硬编码物品当前槽。返回0或2行、重复item、float/bool、错误位置/数量/aux/GP均拒；耗尽0行、total0及其余10列-1，201唯一正serial，普通876/8593 serial0。隐藏serial实读只核原MakeNew规则，不声称与网络前像等同或全库唯一。

凭据前验证：

- prepared sibling `root-audit.json` 必须 `root_prepared_enchant_verified`，完整report/raw SHA核同；report固定 `observed_refined_prepared_requires_root_review`、真实/无错误/源稳定/完成/正常退出标记真类型。
- `acquisition_fresh_mapping.reference` 只允许ROOT/var内report.json相对路径；实际解析取得report/raw/root-audit，必须 `root_acquisition_verified`，引用report/audit SHA及原raw SHA核同。取得仅057采购一件201，完整NPC33/tax100/唯一当次报价<=2500/首空及真实85→BE由OrdinaryPurchase重放，before/after/完整收据/请求绑定。
- prepared仅一次enchant、一次完成后resync、零移动/回城/采购及正常认证/关闭；真实原始三包严格材料85→C4成功→目标85，按原epoch/时窗/顺序复用真实EquipmentEnchant，完整proof与封存report核同。缺包、重复、错序、恢复后代次补ACK拒绝。
- 每个实际完整saved snapshot和root_write_preimages都再次运行T1174已修纯资产守卫，包含九timer、八宠原120B、全部非目标资产。刷新前后业务发送计数相同；恢复只64/69认证，旧confirmed operation清空。取得final和prepared fresh三物/GP及epoch映射核同。此次链不含T1170失败回城，不复核其SQL前像、不重发历史业务。
- 正常terminal：最后online epoch+1、worldNone/latest空/readyfalse/connectedfalse、zero zone及完整同epoch login/manager/zone关闭。执行前后 `refined_offline` 严格核fresh offline与同一完整last_close。
- report中冻结执行源逐文件SHA先核，验证中同一文件不得改变；当前工具与实际加载的repo Python依赖、必要helper/transport/test/task来源再做独立SHA。报告、原包、audit、引用及source全部在查询后重核。

只调用原 `run_fixed_query(load_credentials(...), REFINED_QUERY, allowed_queries=REFINED_ALLOWED_QUERIES)` 一次，无重试。console退出、after offline、41列全核和全部源/证据稳定才complete。查询或after检查异常仅保存error_type，不输出异常文本/凭据；已返回rows保留供root审查。actual_game_server仍为false，表示本工具所选数据库读取，不冒称执行了游戏。新输出显式描述保存范围和serial限制，不声明崩溃耐久、完整数据库、Windows或vital债验收。

离线验证：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway:tools:tests/browser python3 -B -m unittest test_refined_attack_save test_enchanted_equipment_save test_option_upgrade_save -v
```

`unit-03.log`共31项通过（11新项+20旧项）。使用历史完整793资产作为明确synthetic基底，真实模型产生采购及强化收据，所有查询/凭据/offline网络调用mock；不是实服audit。覆盖首空19/5/1动态、876剩余/耗尽、8593缺省、完整41列/serial、重复/类型/字段差异、原包缺失/错序/旧代、报告请求及关闭拒绝、root-audit/source凭据前失败、一次mock查询/最终offline/脱敏错误/查询后原包漂移、互斥/help零外部调用及旧模式兼容。

首轮 `unit-01.log` 10项中5错误：test临时ROOT使用macOS `/var`别名而工具已resolve为`/private/var`，导致合法夹具relative_to失败。修复仅test的临时ROOT.resolve()，原失败和原test源码 `test_refined_attack_save.unit01.py`保留；第二轮10项过，后补边界与旧回归31项过，没有放宽产品路径限制。未跑默认全套。

交付SHA256：

- 工具：`e83a13985f036c2ea16aaeff49985a86f9a0b640514d078251f9bad81c0a1a19`
- 新unit：`6f8abd2e087c01a592b2c0b1ecb2511dde2203ca349fda6d16c4615df625b019`
- 原失败日志：`b8a8242e2c63ac5f1ba2039d01d65d5916941d57289bbdc81894b314f01b2ef8`
- 31项日志：`ac4a629ddab11cbf80dc1905a1a723a715b9f85501849bd6ad3928c5ad466082`

完整指纹 `var/t1173/sha256.json`。有限提交后停止；root单独审查、准备fresh独占offline并决定是否运行真实所选读取，不因本交付而授权查询。
