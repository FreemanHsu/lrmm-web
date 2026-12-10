# T1373 · 普通807当前配置外壳有限独审

**一项确切pins稳定性遗漏已报告并由root最小修复；修后未发现其它确定阻断。** 最终wrapper `var/t1372_current_configuration.py` SHA `ce209a37b28ebb2cd7d2bdf217546e24cdd44a17559711bc438ea9ead619f975`；pins JSON SHA `c1bb03ccbd5b5c75c9e6cb7edad7c145f5a9dd490f82d962c9c7da2af4cb453a`，19项逐文件核同。当前主HEAD7fec2f42。本结论是只读源码/归档及纯matcher检查，不是实际配置查询、provider批准或807取得/染色验收。

## 原发现与修复证据

首读草稿全局只加载一次PINS，结束evidence_stable仍按内存映射核被指文件，names未含`var/t1372-proof-pins.json`。如果查询期间仅pins文件改变，源hash和evidence_stable都可能保持True。这是不满足“pins前后稳定”的具体缺口，已立即给root定位。

root仅将该JSON路径显式加入names，后续source_sha256_start/end会检出文件漂移。纯反例模拟只改变pins文件：修前watch集合未变化，修后集合hash变化，均在check-01.log/checks.json记录。

**首读原wrapper未落盘，只存在首读工具结果和发root的定位消息。** `wrapper-prefix-reconstructed.txt`是按root确认的单行修改，从修后源码去掉names内新增pins路径所作的明确复原，不冒称复制原件。check.py严格核复原↔修后仅此插入；checks.json写明original_file_copied=false/reconstructed_input=true。原发现未被改写为原草稿已通过。本任务未修改wrapper或pins。

## 固定807字段、查询与匹配

纯matcher无import/I/O/main。FIELDS前22名与现`check_ordinary_purchase_configuration.py` AST中的完整FIELDS顺序一致；逐项从T783归档原807 item_row核同，不以物品名或相邻806猜测。值为807/type2/price200，其余19字段0。后五列item_count/effect_count/type/sub_type/value为1/1/5/200/23017；原effect_row同值，schema/expected/query与matcher逐字/逐列一致。

query正文SHA `eee0720346766e9c7dc422b65ac9b9bf131cd36356693f3bdb4e090cdece5c80`。单条固定807 SELECT、1×27结果、LIMIT2；22个item字段和3个effect字段COALESCE -1。LEFT JOIN全部对应effect，两COUNT仅按item id计数，不按合法效果三值过滤；因此额外/缺失/重复/错误效果不会被WHERE隐藏。无账号表、动态ID、任意SQL参数或插值；原item.price200不等于未来NPC目录价格/税，目录实样另核。

纯matcher正常副本通过；27列逐项改值/float/bool/string/None均拒；缺行、多行、tuple/宽度异常拒。所有测试行明确synthetic，没有把matcher成功当作SQL当前值。

## 外壳前件、单次与关闭

第21–30行核必需pins、全部source hash、固定query hash/expected；既有T1364 complete/console/source/evidence/offline全部True及released作为前件。此次只读另核真实prior lease.owner=root、result_sha256精确指向saved结果，实际offline850/完整close849三角色一致；wrapper本身对prior release只直接核status，其他关联由已逐SHA冻结的这三份实际证据承担，不能在未来换文件时借用本结论。

当前attest沿T1360→T1082.local：绑定deployment purpose/产品源码/manifest/资源/加载HTTP hash、PID启动时间/cwd/唯一loopback监听/无占用、offline空world及zero zones；wrapper再与T1364实际terminal身份/transport完整相等，且限定850/close849。这里仅静态审调用和源码，未执行attest、HTTP、进程检查或读取任何登录资料。

--check仍会调用attest，但在唯一SQL前返回，本任务未执行。execute输出/active/released防重；先落active、maximum_console_sessions1/retries0，再唯一run_fixed_query(...,query,allowed_queries=(query,))，不在循环，不自动重试。loader只在该调用参数处运行；当前审查没调用它。复用T1331既有有界transport，不另造认证；错误仅type(error).__name__，不输出异常正文、凭据、原console transcript或完整reply/diagnostic。

finally复核offline；complete必须配置匹配、console_logged_out is True、source/pins/offline一致。正常关闭且其它稳定时，配置不匹配仍可释放、complete保持False；关闭不明不生成released。末尾源核若文件缺失会抛出而保留active、不会误称成功或自动重试；本轮没模拟删文件或另造恢复。查询前后稳定检查现也包含pins JSON本身。

## 产物与界限

`python3 -B var/t1373/check.py`首轮通过：纯matcher/完整原字段及effect/query核对、AST唯一调用与loader位置/防重/--check早返回、精确pins漂移反例与修后门、19pins和实际prior release绑定。未import/执行wrapper/check/main/attest/loader、未SQL/网络/浏览器/VM/服务、未读取凭据或研究目录。所有源SHA在checks.json，完整本目录产物SHA在SHA256.json。

原发现是静态检查失败，不制造一条曾实际执行失败的SQL日志。只有明确标注的复原反例和修后纯检查。完成停止，由root独占决定并执行唯一当前配置查询；配置匹配也不直接开放807购买能力。
