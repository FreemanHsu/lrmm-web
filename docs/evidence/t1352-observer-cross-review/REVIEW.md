# T1352 · 被动观察器有限交叉审查

根基线c3368ad311de101b8273c3979c1e9061fb0fd559，未部署。绑定observer SHA f6cee972d63cc1903e07f955b704b977307a383fb882e0be1130d4b87f6980e7，relay SHA dc2b3eb6b014a7d7568f113fae71529777c5a32ab05cc61317bee39741e85e5b。仅只读实现、纯内存小反例与本目录产物，无实现修改、全套重跑、网络/VM/服务/秘密或真实采集。

**需修一项合同防御缺口：** native_vitals_observer.py:100–125 的try仅覆盖parser调用，parsed字段读取、stats列表转换和identity事件构造在其外。纯故障注入让parse_pet_control返回{}或stats=None时，feed分别抛KeyError/TypeError；summary.stopped仍False，解码因子未清，body_records已增1。这不符合合同“parser字段错误亦只固定类别”。当前实际parse_pet_control/pet_entry源码返回字段固定，本审未证明普通网络字节能制造此返回形状，也未发现真实认证泄漏；relay会在自身feed边界停止记录，所以该问题不能描述为转发被中断或实服泄密。

最小建议：把所需字段的严格校验/提取及完整事件构造纳入固定malformed_pet_frame边界，成功后才递增正文计数；失败清因子/缓冲、只发一次不完整标记。无需扩大白名单、改现parser、改relay或引入通用schema。probe-01.log保留原稿行为，不用修后结果覆盖。

有限通过证据：

- RX未知opcode只解首字节，BC/BD任意非0..2 actor只解两字节后仅metadata；合法口袋67仅metadata；TX不解码。合成认证哨兵的文本/hex/密文hex未进入事件/summary/repr。
- BC可先于67且无凭空resource；67身份事件保持独立sequence，未覆盖此前BC。新实例仅收到BC时停于missing_early_anchor，不继承旧连接因子/身份。
- 双方向部分帧8/2字节只返回残留计数，双方finish后缓冲/因子清空；frame上限固定一次incomplete，后续正文停止。scope为活动宠BC/BD/67，不当全资产或保存证据。
- relay组合接口只用feed/finish/summary，双pump停止后才双finish，避免第一方向结束清掉另一侧合法尾部；observer事件原样安全复制，源自身不输出buffer/异常文本。观察器原save_ack键已移除，persistence=not_observed；normal_transport_close与观察完整性分别报告。

python3 -B var/t1352/probe.py：三组正向边界和两种parser字段故障复现全部符合本报告断言，执行日志probe-01.log；该脚本故意断言原缺口存在，不是产品全通过测试。未重跑既有17+11全套，未复制另一驱动。source-pins.json保存所审精确来源，sha256.json保存独占产物。根修后如需复验应另加日志，本报告不自动继承新SHA。完成停止。
