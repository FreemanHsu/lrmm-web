# T1365 · 单3所选保存外壳有限审查

**当前草稿未发现确定阻断。** 结论绑定 `var/t1364_selected_save.py` SHA `ccc732a3e37f9ba249a91814c531561809e62ae430c0075d59fa1dc3402394e3`。这是AST/文本与隔离纯匹配表达式检查；没有import或执行wrapper、main、--check、attest、loader、SQL、网络、浏览器、服务。未读取凭据文档或研究目录。只写var/t1365，未修改任何被审源。

## 前件和完整所选范围

第21–39行绑定真实passed/non-synthetic、正常退出/source stable、root_single3_actual_verified、report/raw SHA及released记录，要求唯一fresh/recovered、原未学3→新增3lv0/0点、GP精确减4000/SP不变、唯一学习请求目标3。`expected_rows`只承担恢复状态纯投影，其不足由本次root/独审和pins承担，未被当作原包审计器。

第28–32行在旧expected_rows结果之外限制真int/五列/GP u32/SP与allocated u16/skill1..31/level0..9/skill唯一/新3零级；与T1363完整expected相等。当前T1363实际准备为六行：GP7982824/SP8，完整1lv2/8点、2lv1/3点、3/4/8各lv0/0点；这是已读实际恢复投影，**不是SQL结果或保存通过**。T1363 matcher更显式检查升序；wrapper由原expected_rows排序并逐行精确匹配，二者在此已核输入上等价，无需另造匹配器。

固定query字符串SHA `32505de9946feaedd990044cef020554c820b56f9b1b5e2f320f7ed0236b91a3`，与T1359proposal及T1363/query.sql一致：uid1/slot2/type0/BINARY name；首行COUNT核owner+slot全部角色记录，不由name过滤隐藏重复；全部u_HeroSkill行，不过滤skill3，逐skill重复计数；UNION ALL/ORDER BY1,2/LIMIT34。最多合法32行，额外/缺行/乱序/重复COUNT/字段差异必须不匹配。没有SQL插值、可选账号或任意query入口。

## 一次执行、秘密和关闭

第48–49行--check在唯一SQL调用前返回；它仍调用attest，本次没有执行。第51–57行先拒既存输出，再写独占active单console/retries0记录，随后仅一个run_fixed_query调用，不在循环或重试分支。query只能为已核固定SHA字符串，allowed_queries=(query,)。仅此时调用既有loader；不输出凭据、异常正文、原console transcript或完整reply/diagnostic。

复用owned_console_query的50秒/2MiB边界与现有REMOTE：拒占用shell，echo关闭后传密码，唯一mysql命令，查询后exit并看到login才console_logged_out；不明prompt只关闭自身transport，不盲退别人的shell。这里只静态读取既有代码，未重建或运行认证链。

第41–46、61–70行查询前后沿本次deployment attestation，核实际terminal相同身份/phase/world/pending/transport/ready/connected/latest、recovered+1 epoch及完整login/manager/zone close；不把bridge当前时间强行要求相等。finally仍做后验attest；源或证据复核异常只记固定类型并置不稳定。complete必须整行匹配+console正常退出+离线/source/pins稳定。匹配失败但正常关闭且全部稳定时可释放、complete仍false；关闭不明不生成released。这与既有T1325释放/成功分离一致。

## 最终冻结仍由root负责的已知条件

当前草稿第16行只逐项核pins映射，不自行解释T1362独审状态，也不自列所有必需pins。root已明确将在最终生成pins时补入T1362状态语义并冻结实际proof；本轮不把尚未生成pins判为产品失败，也不声称当前草稿可绕过该最后环节执行。最终集合须实际涵盖本次report/raw/root-audit/released、T1362接受结论、T1363 expected/query及准备来源；T1363 metadata目前仍明确independent_T1362_review=pending_not_claimed。

同样，wrapper第26行直接核released/close/report/raw，额外owner=root/slot2/name/offline_epoch/root-audit SHA等在T1363 prepare.verify已核并应随上述pins封存；当前实际released对象与此一致。本报告不是替代root最终pins生成或T1362完整原包/581源独审。没有要求改共享产品或扩大查询。

## 离线检查和指纹

`python3 -B var/t1365/check.py`首轮13组通过，日志check-01.log；仅AST检查唯一调用/不在循环/--check早返回/active顺序/固定SQL归属与整行范围/关闭释放条件，另仅编译抽取的纯数值匹配表达式，使用明确synthetic六行测试正常与缺多行、乱序、bool/float/string、错列、错值/duplicate count/None拒绝。没有执行任何wrapper语句/函数或加载凭据。

全部所读来源SHA和检查项见checks.json；本次没有测试失败或代码修正。完整产物SHA见SHA256.json。完成即停止，不提交，不扩矩阵。
