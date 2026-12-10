# T1286 · 首次878正常取得独立有限验收

结论：本次两笔正常取得原证闭合，未发现资产或执行源码异常。只读离线审查，不导入root runner、不调用attest/网络/SQL/浏览器/服务；原report保持`observed_refined_acquire_requires_root_review`，没有改写任何原件。**仅取得201/878，未发生878施用；不是所选SQL保存或力量收益证明。**

## 本次实际

- 执行/加载commit同为`5e34d5a6eda4417936bf020e0c58de7908c1a9b5`。新网关部署offline821/last_close=None，独占登录822，正常退出823/last_close822完整login、manager、zone；这是已保存部署/runtime/lease实际值，不能沿用历史offline820常量。
- 13次POST全部200：login/select、两组open/close/open/buy/close、logout；零move、零return/切图、零C3、零resync。预算600秒内，无错误或自动恢复。两个预览取消期间send157不增；每笔只一请求ID/一实际send157。位置始终057/(94,107)，latest与原66一致且cell=target。
- 普通201×1落动态首空21，2500GP；普通878×1落随后首空22，5000000GP。真实余额`4164079835→4164077335→4159077335`。两新行五aux全0，真实完整前像/收据/后像均核；没有使用历史目录槽或旧首次空槽猜值。
- 四份9C从本次原包解码，两张NPC33目录和两张NPC57目录分别全等；资源/动态实体/税100/revision/目录槽/两唯一购买body与UUID逐项匹配。原经济四包为`851501c90001000000000000000000`、`be17c732f8`、`8516016e0301000000000000000000`、`bed77be6f7`，真实OrdinaryPurchase从pending经85保持pending，到BE后confirmed，最终完整public与实际operation相等。

## 完整保护与原事件

独立重算所有steps、20个root写前快照、32个driver资产观察及两receipt前后，共74份在线完整快照（含原重复观察，未人为去重）。每份先按真实已完成交易归一独立副本，再调用原冻结helper；全player额外按原66+逐BD/BE完整重放，而非只允许HP增长。八宠完整decoded/generation/raw120B/hash全程逐对象不变，九个原timer及所有已有库存完整记录不变。旧201袋19 option2/1、袋20 option4/1、876袋15×9、8593袋1×93及1018/1027、9003/9004等全保留；GP以外XP/SP/quests/原44/skills/effects/budget及其它保护字段无额外变化。

42条raw完整分类：66×1、43×1、67×8、68×1、4A×1、46×2、44×1、6A×12、BD×7、9C×4、85×2、BE×2。两条46是同received_ms的既有双捕获形状，原样保留；没有将重复捕获或raw序号当实际SSE序号。

原66主人HP38397/MP915/maxHP39543，7个精确owner BD03字段10依次到38463、38529、38595、38661、38727、38793、38859，MP与其余13统计值不变。每条原BD均匹配真实vitals事件及快照截止；最后BD在`refined_before_close`之前，末完整快照后无raw。close_tail准确为空raw、完整derived_player等最后player、`actual_snapshot_after_tail_available=false`，不造新尾快照。此前819独立尾HP38397下界及原68/CROSS时界映射也重新计算，与本次保存的predecessor_fresh_mapping相同。

从既有journal原认证offset到terminal时界只提取安全metadata/资产事件，未导出认证载荷。25条metadata证明822 login→characters→selecting→entering→online、manager result1/retry0，最终823 offline事件142；normal transport完整close与独立offline-after一致。实际购买SSE顺序：

| 物品 | 初始pending | inventory_delta | 库存pending | gold | confirmed |
|---|---:|---:|---:|---:|---:|
| 201 | 111 | 112 | 113 | 115 | 116 |
| 878 | 127 | 128 | 129 | 131 | 132 |

两次delta.before均None，item为完整新行；gold.received_ms精确绑定对应BE，confirmed完整receipt与请求ID/快照事件上限一致。纯模型重放的1/2序号仅局部推演，不冒充以上真实事件ID。normal logout原接口body为`{}`，epoch归属由root context和完整close证据核，未伪造body字段。

## 执行源、归档、关闭

601源tar成员集合/数量/文件类型与report.source_sha256逐一匹配；其中579个tracked文件再对执行commit git blob逐SHA，22个其它var/生成资源按实际冻结SHA核。当前执行源全部仍同；report/raw归档gzip无损回读逐字相同。runtime、activelease、wrapper、deployment与report源/指纹链一致，lease预算均真int且实际起止处于600秒有效期；released记录绑定同report/raw与offline823。

- report SHA `a3edd5a948c0391d45627b5a52784f08f38241f4d9b616d34ccb8bbd1bfb865b`
- raw SHA `f2d1f45af6249763f249804e81260e0b21e31fe0133d1daad624b2425c03b8f2`
- 执行源tar SHA `7486d4bf2fba80d4570af7e46c67d0a43cb0fc6e3e636f645187982f70bced42`

独立脚本沿T1205仅作本次必要适配，不执行旧脚本入口。主证据在`audit.py`、`audit.json`、`asset-events.json`、`metadata.json`；`audit-05.log`全通过。root-audit仅在独立解码/模型/资产重放后作结果核同，没有用其status替代原证。

## 原适配失败及边界

保留`audit-01.log/audit.failed01.py`（误沿用offline820，实际部署/runtime/lease821）、`audit-02.log/audit.failed02.py`（新增全player重放遗漏局部entry变量）、`audit-04.log/audit.failed04.py`（误给原logout空body加epoch假设）；修正均依据已有真实原件/既有源码，未改变产品或原报告。`audit-03.log`是完整资产/601源先行通过，最后补真实SSE后`audit-05.log`再次通过。

本次未另作截图视觉验收，不声称SQL前后像、878施用、实际力量收益、随机失败、Windows、全库/崩溃持久化或活动宠历史HPMP债务已解决。取得完成且操作权released，不授权子agent下一实服动作。有限独审结束。
