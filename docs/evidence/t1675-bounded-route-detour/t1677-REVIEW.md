# T1677 已接受927前像的有限纯审

结论：本范围未发现确定阻塞。`reentry_assets.py` SHA256为 `a8179e5335a08df6f31c280229a5d45497b2aeb2185f1b2966d8b446f583ede1`；完整来源/审查结果见audit.json。没有调用root wrapper、重新运行65步全审或11个future例，没有实际新entry/网络/SQL/浏览器/Git操作。

## 位置与原证绑定

独立用生产decode_update读取原最后75：`756f8f748e2acada1f`，epoch927，received_ms2370559135.741416，C=[111,143]，T=[116,142]。它与第12个已接受proof.raw75、body目标、末latest及时间完全相同。原player.cached cell=[23,178]保持原样。

loader从原末完整state的deepcopy保留state，另行构造expected owner副本，唯一位置替换为已证latest.target；compare_fresh再以原新66解码player66核对，故不拿旧cached点或原75起点当保存点。去除entity_id及hp/mp派生别名没有删14stats；旧原66若HP/MP较低、之后BD补回仍不能绕过初始66比较。当前snapshot还须由原66/BD及完整entry重放相符。它验证的是将来新66是否与已接受目标一致，不提前声称服务器已到达/已保存。

## 资产、尾与来源

247个固定pin全部实读SHA核同；report/raw/rootaudit/released交叉SHA一致，原执行tar整体SHA与rootaudit一致（本轮不重跑647成员检查）。原status仍failed/路线未完成；正常928关闭927且lease released可核。

独立首末保护比较通过，六个完整120B宠记录及全部18库存记录（含duration）逐值相等，主人14stats相等；_protect继续保护完整技能/SP、GP/XP、装备库存/计时、44及quests。新entry要求六原67与真实PetView、完整68/43/44/4A/46，208口袋1 budget3及零业务；跨entry宠原字节仅沿既有96..99例外，非生命字段不宽免。8326计时没有新增豁免。

末完整快照后的四条原远端尾仍原样保留：6d1084、78fa8002877b8176a5dbda1f、781e80026d90698e59dcda1f、6d0080。loader核固定原tail并复用remote_visibility；不存在尾后fullworld快照，不能把本次审查叫完整尾后world重建。也不证明保存或解决生命回退债。

## 验证与局限

`PYTHONDONTWRITEBYTECODE=1 python3 var/t1677/check.py` 首轮通过，日志check01.log：固定输入、原last75生产解码、首末保护/六120B/18库存、原四尾、15HTTP200及正常关闭释放。没有执行loader的65步重放；已读取其逐saved proof精确重放代码及原T1676日志，11项未来例始终是synthetic。完整源指纹在audit.json，产物在manifest.json。

非阻塞文案：fixed_bytes报错仍写“Pinned925”，此为沿用诊断文字；实际路径、固定SHA和所有接受断言均绑定927，不能据该文字误认为用了925前像。
