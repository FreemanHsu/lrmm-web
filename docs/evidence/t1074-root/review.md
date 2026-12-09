# T1074 route continuation 有限复核

当前指定范围未见阻断。实际03准备+route01根审引用通过，返回已证最新epoch751/map057，以原normal offline752接续；没有把失败route01改为成功，也不重走003前缀。

## 引用和fresh门

实际preparation_baseline保留原准备完整成功/八口袋/根审SHA条件；新增固定var/t1068-route01/report.json及root-audit引用，核原failed timer原因、准确login/select/四move/logout、零NPC根审结论、原准备引用相同、03→750/003→751/057→752链及完整资产。新fresh必须与返回前像同057并经过原完整asset_observation；原003不再作为新fresh通过条件。

定向反例：route report SHA错、audit SHA错、额外NPC、末态地图错、close epoch错均拒绝。正例：实际引用通过并返回751/057，合成新fresh057通过；合成新fresh003拒绝。所有写前仍重验准备/route材料，cleanup仍按既有归属正常关闭。

## 累计移动和时间预算

RootOwned实际prewrite将历史四move计入140：当前已有135次时再发一笔为总140，允许；当前已有136次时再发为总141，拒绝。使用同一个最终dispatch=True路径复验，非只检查UI局部计数。

原route01 observed区间12.288054秒；新lease最多1787.711946秒。只抽取并执行main中实际continuation-budget条件AST，未运行main或preparer：精确剩余时间通过；额外1秒总超1800、谎报prior duration为0均拒绝。另实际prewrite expired lease反例拒绝写入。preparer静态核route sequence2必须--resume-route固定route01，原route sequence1不得携带续作；新lease从issued_at起扣前段，后续启动耗时也消耗此预算。

## timer最小改动

tree diff只移除错误step_elapsed定义及prev-value<=step_elapsed+5条件；保留1800秒有限单调时间戳、累计initial-value<=elapsed+5、正整数/正值、current<=previous<=initial、已知item、位置及全部其它字段精确比较、宠物/生命守卫。没有新driver或计时猜测。

真实route01的原三个快照直接重跑修后helper通过，九项timer被完整记录，原report仍failed。只运行两个窄测试：缓存timer正例/超累计/增长拒绝，以及NaN/倒退/超1800拒绝，全部通过。未重跑大套。

## 产物与固定SHA

- probe.py / probe-01.json：实际引用、错误材料、fresh地图、累计moves及main精确预算片段，共14个判定场景，结果全部符合预期。
- actual-timer-recheck.json：原真实三快照的修后分类。
- timer-targeted.log：两个窄测试通过。
- root SHA256：38d952aefa1e21a9b7920e8fd231bb161279f0f3feb2750230f68a839ffb3c7a
- preparer SHA256：e37814bc88c6a35fcbf305fad31d53a99ba3888b9631f0b7af50636a636a4766
- tree helper SHA256：1d86d1b2f019ca8bfe54722370adf4f568c4825f86ebac1dd101496065296481

仅离线tmp探针/只读实际材料。模拟写前预算时仅root脚本/假lease文件SHA固定为测试pin，引用文件仍真实核SHA；没有POST/实服/HTTP/进程/主库修改。新源码SHA不替代原route01运行源证据。本结果供root冻结调用，不是续作实际成功声明。
