# T1378 · T1377 807 root执行边界有限独审

本轮发现两处确定遗漏，root已作最小修复；修后有限复核未发现其它确定wrapper阻塞。**不等同于最终helper/flow组合或实际执行验收**：T1375 helper尚未交付，本次不虚称已重放其完整原包/六宠/首before-after时间窗。后续最终源差异另核。只写var/t1378，没有导入wrapper或执行其main/prepare/attest/loader，无SQL、网络、浏览器、服务、凭据读取。

首读原稿已真实保存 `root-draft01.py`，SHA `f1d9692d1f409414d24359f71d1aa6e09b13260075c46f62027d6873af1b1db4`，不是复原稿。修后探针源SHA `284cfa0dcc7b39d530fcf7f37e3e14e225d204c4ceaf2dce59345a29cf6ac65b`；随后root仅在sources加入自身任务文件。保存的最终 `root-reviewed02.py` SHA `21a2ba8af85315d82b8a057078fecca36fcc39ad1acbe621568e3f40314d2dac`。

## 发现与修正

1. **新业务prewrite绕过原租约文件指纹门。** 原稿82–89行override只核SELF，对move/shop/buy/dye/resync不调用旧LearningOwned.prewrite；旧租约SHA检查因而只在auth/logout继承路径生效。sources也没有把活动lease作为静态输入。纯提取原方法的探针将lease文件SHA视为已变更，原稿仍准许move且sha_calls只有wrapper；修后50行捕获初始lease_sha、86行所有prewrite核LEASE，完全相同探针在派发前拒绝 `Frozen root wrapper or lease changed`。原失败行为与修后结果均保留checks-01/probe-01；没有改原稿。
2. **初始选择HTTP成功后缺完整入图等待。** `OwnedSession.select_owned_character`（live_owned_session.py:120–138）仅等待选择POST响应；当前T1376草稿Flow构造先fresh snapshot/boundary后调用ready。原root main直接run807存在正常loading时误拒窗口，不能依赖响应时序。修后184行 `select_owned_character → x.wait(complete) → flow.run807`；采用现 `test_pet_heal_live.complete:14–17`（ready/online及pets/skills/quests完整标记）。静态顺序检查通过。该wait不是完整原包证明；fresh helper仍必须验证66/67/68等实际原证。

## 其余有限核对

- **继承globals与动作门。** build_session:49把legacy.LEASE/RUNTIME/SELF重绑定为当前外壳，m.SLOT/CHARACTER沿legacy初始化的slot2/1707120702，CHARACTER_PROFILE改为当前807。业务调用新override；登录/选择/取消/退出才进旧LearningOwned及T1060认证/正常关闭路径，因此旧学习3 CAPS不会误阻shop，也不会授予学习API。无递归。600秒真int预算、UTC精确期限/120秒prepare时效、PID/source/runtime/deployment/当前offline绑定保留。24moves总额、每代12、1buy/1dye/1completed resync、GP≤500等由root单次门控制；没有新认证栈。
- **派发前回滚。** 用AST仅提取实际三层guard方法，以纯终端route取代浏览器，核12个bookkeeping字段：下层拒绝、尚未进入continue_时全部恢复；进入continue_后即使OSError也保留，不能把可能已发送当没发。新purchase_before/dye_before/transfer_before/anchor_state与旧recovery/resync/lastmove/lastnpc/closing/learn_before均覆盖。OwnedSession.guard本身仍在continue_前记录请求、清armed；已尝试请求不盲重发。
- **283切图与自动恢复分离。** select283/choice2仅057；dispatch时保留真实s为transfer_before并清anchor，避免旧Learning.state把正常切图期间phase变化当自动恢复。transferred调用原T1060.transition:212–241，要求旧context、原283动作、epoch+1/retry不变、B0/B1及完整entry计数/transport，成功后adopt并立新anchor。普通自动恢复沿旧state只进入cleanup_only/errors，不能继续消费；completed resync另有独立auth_progress和close证据。若transfer尚未完整/无法归属，close仍可能fail-closed并留下root_action_required，不能宣称所有中途故障都自动退出成功。
- **商店真实字段，不猜接口。** 已读Standalone:1445–1456、ShopCatalogSession.receive:87–92、ShopSession:156–174、ShopPurchaseSession。普通路径是 `/api/shop/buy`；catalog实际键为npc/mode/tax_ratio/items/resource/revision/request_id，item行slot/kind/resource/base_price，纯真实catalog对象复核通过。root:117–126按当前选中slot（不是按807去重）、resource66、mode0、tax100、revision与实时quote重建body；close使用目录request_id。没有固定历史slot1/14或价格100。未改NPC政策，配置price200不作为当次quote。
- **前像与receipt。** root:57–62只对唯一已派发body、同request_id、非prior confirmed公共结果调用purchase_proof/dye_proof，并用完整rows独立重证，不信driver字典。root:124/132的before在实际dispatch门从fresh s封存；arm前像不会取代它。后续asset_gate再用实际封存证明观察全资产，部分/不明不能进入染色或resync。root:129–134只使用购买receipt真实新slot的普通807及旧色8569；唯一正常shop close后才染，双证齐全后才resync。**证明函数是否严格处理first-before→dispatch-before的合法零变化窗口/截断rows/全部六宠与自然BD，须在T1375最终代码组合时核；本次不能以函数调用存在代替验证。**
- **历史与来源。** prior_fresh固定T1360实际848/849、rootaudit/独审、released及T1364所选保存/T1372配置pins；比较唯一recovered完整稳定资产、完整主人stats/budget/位置、六宠集合和raw transfer等价。历史849主人stats `[0,17,5,15,5,3,3,1,5,0,73,15,73,15]`、budget4、057/[105,106]与T1362记录一致。历史本身不授权新登录。当前实际fresh、当前目录/头像、全原包仍由后续独立门核；本轮没有读取当前账号现场。
- **source闭包与正常关闭。** sources纳入两层外壳、原auth/filter、loading入口、所有browser Python、新flow/helper EXTRA及全部固定pins；OwnedSession在每个非logout POST前核source_hashes。新helper尚缺不算产品失败，但最终必须完整解析sources并冻结实际依赖。main保留失败报告、raw归档、source终核；旧close沿认证所有权而非资产success决定安全退出，未决业务不会重放。释放操作不在本脚本中，不把normalclose自动称为lease已released或保存ACK。

## 检查产物与边界

`probe.py`只执行AST抽取prewrite/guard与纯ShopCatalogSession，未加载wrapper顶层依赖；`checks-01.json`/`probe-01.log`保留原租约遗漏的允许结果、修后拒绝、两类回滚及真实catalog字段/初始wait顺序。脚本本身首轮运行通过；原业务缺口用明确负例输出保存，不伪造测试崩溃。最初一次工具调用在派发前被新消息中断，未写脚本/未运行，随后完成实际检查。

所读文件SHA见source-sha256.json，产物见SHA256.json。首次封存因这一个source清单增补检测到SHA变化而停止，记录freeze-01.json；删除该单个字面量即精确还原已测284cfa…SHA，行为方法没有变化，无需重复运行。当前结论绑定最终21a2ba…源；不评未冻结UI/driver/helper全部实现，不部署、不prepare、不运行真实流程、不声称已购807或已染23017。有限审查完成停止。
