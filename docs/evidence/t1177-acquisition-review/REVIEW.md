# T1177 唯一201采购有限独立验收

结论：35项独立检查通过，未发现具体异常。仅验收本次取得普通201；不把原回城失败改写为成功，不宣称876已经使用、数据库保存或历史生命回退债务解决。

原报告 status 为 `observed_refined_acquire_requires_root_review`，未修改。report SHA256 `dd56488e1ccc9abd47222cfd1fd6ed216b231ab7614dc38bcb108a6370e497ed`；packets SHA256 `72dc3984963b909faa80d1bf854f5fd8a5a2086d985476853d8503c9a7fc640c`。

## 原包、交易与正常页面

共31行 capture：66×1、43×1、67×8、68×1、4A×1、46×2（原同时间/同内容双记录，逻辑1）、44×1、6A×12、9C×2、85×1、BE×1。用现有原parser独立重建完整entry，全部等于保存的实际投影；不只读取 flow 布尔。

两条9C全文解析相同，分别匹配两次原catalog，NPC实体8/resource33、tax100、目录slot7的201基础价2500。实际POST body完整对应当次revision3与quantity1。首空袋19，实际85为 `851301c90001000000000000000000`，完整八字段为 slot19/item201/count1/option0/option_level0/duration0/synergy0/synergy_level0。随后唯一BE为 `bedf257ff8`：GP4169084835→4169082335，恰减2500。

真实 OrdinaryPurchase 从完整前袋状态构建，只输入实际解析85与BE；85后仍pending，BE后confirmed，补原session身份字段后的整个 public 严格等于实际完整收据。离线重放序号1/2仅表达已见原包先后，不冒充实际RX sequence。原85是接收资产变化，不冒充发送9D；唯一采购命令由HTTP body、send157计数+1与隔离窗口共同约束。

8个HTTP200请求依次 login/select/open/close/open/buy/close/logout。零移动、回城、enchant、resync。取消前后 packet_counts 完全一致；正常页确认文字记录背包和金币同步。没有额外采购或重发。

## 完整资产及前缀衔接

797失败末态→799 fresh 的完整资产映射独立重算与root保存证据全同。657.077589秒观察区间内六个袋计时物分别减657、三个主人装备计时各减3；九条均属于已知timer、保持正数且符合累计上界，未把计时差异归为消失。八宠120B全部原样相同，本次无需96..99例外。

799同entry从fresh到末在线共6.276491秒，九timer读值均不变；八宠完整公开对象及120B不变。所有主人属性、HP/MP、XP、SP80、20技能、任务169:1、合成技巧、其它袋项和装备受完整资产helper核对。唯一可归一差异是实际201新增及2500GP扣款。876袋15×10全aux0、回城卷袋1×93均未动。10份真实arm/dispatch完整快照逐一核过，未发现部分状态或未分类资产变化。

末在线799/057/(94,107)，GP4169082335，目标201袋19普通×1，876袋15普通×10，可作为下一次prepared fresh完整资产比较前像；不能替代下一次实时入图与选择核验。主人14stats为 `[0,1116,907,716,705,153,83,235,239,0,39543,915,39543,915]`，不据相同当前值关闭历史生命保存债。

## 认证、退出、来源与尾部

初始独占offline798与已核回城terminal完整连接状态一致；一组799认证metadata、manager valid1、slot0/arlen1707/selection4，无拒绝/超时。最后商店catalog为空、pending为空且不uncertain，无当前pending/unconfirmed/conflict经济收据。正常退出800，last_close799完整login/manager/zone，world/pending为空、latest空、ready/connected false，zone_connections0，无root_action_required/errors。

归档capture止于实际BE，早于末在线；末在线→terminal全部receive计数相同，未见晚到经济或其它RX。此结论限已捕获原件及可信关闭计数，不声称额外抓取了关闭后的服务流。

570份执行源在本次审计时逐SHA与报告相同，运行commit `aced439a0788013d56489ee01a514b1a50fe11e5`；runtime/lease-active/报告SHA与source表绑定。加载backend独立使用git对象逐核212文件，来源为 `0e735bebb7d0582b368fb73e17f9586eed5b03f7`，未用当前HEAD冒充加载版本。未访问进程/HTTP/浏览器/SQL/服务或凭据；主库无写入。

可复现脚本 `audit.py`，完整解析/模型中间状态/资产证明 `audit.json`，首次执行日志 `audit01.log`。原件和审计输出指纹见 `sha256.json`。
