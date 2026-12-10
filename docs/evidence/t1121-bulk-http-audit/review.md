# T1121 · actual02 HTTP限长失败有限独审

结论：原运行仍为failed/TimeoutError。已提交并预留唯一HTTP付款意图，但冻结HTTP入口的确定限长检查阻止其进入api_post，因此没有游戏C7派发。本次不是一次真实付款后重试；也不能把后续修复后的新流程算本次成功。没有费用扣除、复活结果或恢复保存结论。

## 非仅凭缺包的阻断证明

执行源fff00b28b6b3086b2eac490d216c4944caca18a4，加载源90abddd8249d2f2eb57bc1cc2134661f5d466ea4。已核545执行源/207加载源逐文件SHA全部相同；runtime/lease/report/RX绑定一致。冻结gateway/bridge.py SHA为14b111ab2c2edca0954366d23bec7e64f68f41e692c129c913288f4b9252736c。

web/live-connection.js:58以JSON.stringify(data)提交正文。唯一PAY report.body完整20槽及全部quote精确等于bulk_before_confirm选择；compact UTF8正文7468B。Bridge.http:141–145先取Content-Length，要求0<n<4096，不满足即ValueError；此处位于读取body和api_post之外。外层153行吞该异常，finally关闭writer，无HTTP错误响应。不是后端复活intent或游戏规则拒绝。

audit.py AST提取该冻结真实方法（保留frozen-bridge.py），只使用纯内存StreamReader、fake writer及api_post spy，传入actual02完整PAY正文和合成合法本地header。结果：7468B，api_post_calls=0，body_reads=[]，response_bytes=0，writer_closed=true；13B小正文控制进入api_post一次、读取13B并写161B响应。未构建Bridge实例或服务，未开socket/HTTP/浏览器，未使用真实token。该复现与源码使判断不依赖“原包没有出现”的单一否定证据。真实网络Content-Length头未归档，正文长度依据冻结序列化代码与已记录实际UI body重建；没有编造网络抓包。

## 实际边界与资产

00:21:14.620731Z至00:22:05.795057Z，共51.174326秒，在600秒lease内。780离线前像→781选择id4/slot2/1707120702；无本次manager拒绝或认证超时，retry1沿前态。5个POST依次login、characters/select、revive/open、revive/all、logout；除PAY无HTTP状态（等待响应超时）外其余200。零移动、零resync、零重复PAY，预览取消已在原报告记录零POST。PAY的request_id仅预留HTTP may-send，不代表任何游戏包已写。

32行原RX：66×1、43×1、67×6、68×1、4A×1、46×2、44×1、6A×17、9C×2。9C为已核通用/专用双capture，同一次实际接收计数1。无BE/A4/85/BC/BD/B6/B8/6E/75。终态完整业务发送计数仅64×1、69×1、9B×1；heartbeat opcodeNone=1单列，符合<=24界，不计业务。C7/9F/C3全部0。收包计数、完整world期pet_revive_all_operation=null及operations=[]均一致，原single/scroll操作也为空；PAY并未创建gateway receipt或reserve请求ID。

所有7个有world快照从fresh至root_failed_current，完整受保护资产逐次比对通过；初始原66/六67/68/4A/46/44由真实parser重核。六宠完整120B原记录/hash、代次及所有投影逐值不变；槽3资源341/Lv38/variant1、槽4资源327/Lv38/variant1未复活。金币始终8004626；主人14项stats始终[0,17,5,15,5,3,3,1,5,0,73,15,73,15]。库存/装备、技能/SP、任务、技巧/原44与宠物资产不变。无收益、退款、全存档或SQL结论。

## 拥有权与关闭

原authentication_boundaries与限定offset、id窗口的sanitize journal metadata逐条交叉相符；未输出认证payload。所有world期epoch781/entry_generation/transport不变。正常logout后offline782/retry1，world=null/latest=[]/pending=null/ready=false/connected=false，zone_connections0、handoffs[]；last_close={epoch:781,complete:true,roles:[login,manager,zone]}。终态packet_counts与失败前最后world一致，无清理期间新增游戏业务。normal_close_verified=true/ended_offline=true/root_action_required=false/errors=[]。

协议metadata仅选择性保存部分zone opcode，因此零游戏C7判断还结合完整计数、收据状态、已证明HTTP限长前置阻断和资产；不冒称有出站C7原始字节抓包。无需重发这份未知HTTP意图；修专用有界HTTP长度、重新加载后，应按root新fresh前像/新lease/新ID准备单次流程，不复用旧epoch/source。

## 产物与限度

命令：PYTHONDONTWRITEBYTECODE=1 python3 /private/tmp/t1121-bulk-http-audit/audit.py

audit-01.log一次通过，evidence.json为完整只读计算结果；SHA256.json绑定输入与输出。只写本tmp，未改main或原failed，未接网络/浏览器/游戏/凭据/SQL/服务。root拟修HTTP专用上界不属于本只读审查的实施或验收。完成停止。
