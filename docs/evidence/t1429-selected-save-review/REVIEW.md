# T1429 · 单7所选保存外壳有限审查

当前已读外壳未发现确定阻断，结论绑定 `var/t1428_selected_save.py` SHA `baa0a546bd01ff95f44f1432eb7ac67a562b6a0e959de4ea2574052241116365`。仅AST/文本及真实脱敏report的纯投影检查；未import/执行wrapper、main、--check、--execute、attest、credentials loader或SQL/网络/UI/服务。首读完整副本wrapper-reviewed.py保留。

## 真实前件与五列完整期望

第17–32行required pins覆盖实际report/raw/root-audit/583源archive及members/released、T1427独审、T1424实际expected/纯投影/query与原checker；逐SHA核同。独审必须明确 `independent_single7_actual_verified`，同时绑定report/raw/archive SHA、source_count、lease_released和offline_epoch。本轮未读取尚在准备的T1427最终产物或执行pins校验，不以缺文件判产品失败；root必须等待其最终结构/status与此严格接口吻合。

本次实际report、root-audit、released绑定已离线核：871→872→offline873，GP7982624→7978624，SP8；唯一新增7lv0/allocated0。released确为root/slot2/1707120702且绑定audit/report/raw与offline873。原583文件逐SHA仍全同，archive SHA与root-audit一致；本轮未解包重复全资产独审。

第33–43行复用T1424 expected_seven：严格完整五列、GP u32、SP/allocated u16、skill1..31唯一/升序、level0..9；原五技能1/2/3/4/8完整保持，唯一新增7/0/0，4000GP/0SP，单学习7及完整正常关闭。纯函数实际输出与root的actual-expected.json精确七行相同；旧技能仍1lv2/8点、2lv1/3点，3/4/8零级，当前新7零级。

固定SQL取T1424/query.sql，正文SHA仍 `32505de9946feaedd990044cef020554c820b56f9b1b5e2f320f7ed0236b91a3`；不是工具旧QUERY。uid1/slot2/type0/BINARY姓名；owner_count不由姓名过滤隐藏同槽重复，所有技能/逐skill COUNT、UNION ALL/ORDER BY1,2/LIMIT34。实际reply须真int五列及整表完全相同；缺、多、乱序、bool/float、COUNT错或7级别变化均不匹配。

## 一次查询、关闭与释放

相对已验T1364，修改限本次文件/status/目标7/纯expected；执行骨架保持。第50–61行check在查询前return，拒既存输出/租约后先写独占active，一console/retries0，只有一个run_fixed_query调用且不在循环，allowed_queries=(query,)。本审没有执行check，check本身仍含attest。

finally调用既有本次m.attest，比较真实terminal身份/完整close而不比较不断变化的桥时钟。result.complete要求完整匹配、console_logged_out严格True、源码/pins稳定与同一offline；关闭/来源不明不释放。匹配失败但正常关闭且源/离线稳定可释放，complete仍false。日志仅异常类型，不写异常正文、凭据或完整console reply；本次未读任何凭据内容。

必需pins尚由root最后生成；当前required未强制纳入本T1429审查文件，root可在最终pins中追加本REVIEW/checks作为审查溯源，不影响上述执行闭包。pins文件自身已进入source前后哈希集合。独审完成及pins冻结仍是实际执行前件，本报告不是SQL保存结果。

## 检查

`PYTHONDONTWRITEBYTECODE=1 python3 var/t1429/check.py` 首轮19项通过（check-01.log），含真实纯投影、实际已脱敏SHA/关闭绑定、一次调用/顺序/无重试AST、仅抽取matching表达式的7个错误行反例。纯expected仅编译既有函数节点，完全不执行wrapper任何语句。没有失败需要补造。

只写var/t1429，无提交/公共源修改。未代替T1427的原包、全资产、583归档逐成员独审，也不宣称SQL/全数据库/崩溃持久性或活动宠生命修复。完成停止。
