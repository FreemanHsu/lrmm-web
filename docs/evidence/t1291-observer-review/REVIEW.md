# T1291 零业务观察外壳有限复核

结论：所报告三项缺口已在最终外壳修正，未发现本次范围内剩余确定阻断。结论绑定 `var/t1290_observe_strength.py` SHA256 `8d10b7d993d56abc052c1ad3699efd83974f457505dcd0bde967565b8c7aa702`。这是执行前离线审查，不是实际观察/恢复/关闭验收；原824已确认施用但页面报错的 failed 报告没有改写。

## 修正与证据

1. 原草稿租约相等比较接受 bool/float 别名，且没有强制600秒有效期。最终源51–63行核真int、UTC零偏移、精确600秒、120秒内新鲜起始及runtime绑定。AST独立提取两条require：合法租约通过，bool槽/登录数、float秒、延长到1小时和非UTC偏移均拒绝。
2. 原外壳只有T1060 Base清理，意外自动恢复后新epoch会进入需要NPC283的旧分支。保留的纯Base.close探针得到 `Cleanup requires current dispatched NPC283 transition`。最终源复用既有anchor/state：fresh与post_resync先认领和保存anchor，完整认证后才adopt新entry；自动恢复设置cleanup_only，禁止继续resync等业务，只允许关闭/取消；close等待已接受恢复。该项为静态调用顺序/边界复核，没有执行认证或模拟完整认证栈。
3. 旧全资产投影本身不覆盖player.cell/budget并会移除map；保留的实际824前像纯比较显示这两个字段改变可被旧投影接受。最终protect在调用原完整资产守卫之前额外锁map、cell、真int budget、唯一owner latest budget、静止cell==target和有效位置。聚焦AST探针用实际824前像通过，并拒绝上述五种独立改变；此探针的下游资产比较器仅用记录替身，原资产模型覆盖不由本项重新宣称。

## 其余限定复核

唯一业务白名单为login/select/cancel/resync/logout；显式resync须已有硬刷新零POST标记、无errors/旧resync/close、无pending recovery，arm与dispatch均复核完整状态，dispatch前预留恢复归属。硬刷新谓词使用window全局；fresh与recovery在原包证明前认领所有权，避免证明失败失去正常清理归属。旧824前像取原root_failed_current，独立完整entry/timer跨代映射及实际尾包floor仍调用原审定路径；没有伪造before_close。正常关闭继续归属原Base，外壳不发C3、采购、移动、物品、技能或宠物业务。

root另行报告611源与5个实际原证pin核齐；本审查不将其宣称为自己重新执行的sources/attest结果。

## 运行与产物

- `python3 -B var/t1291/probe.py`：旧投影遗漏/原Base关闭分支及静态边界，输出probe.json、probe-01.log。
- `python3 -B var/t1291/final_probe.py`：13项通过，输出final-probe.json、final-probe-01.log。
- `observer-first-read.py`虽然名字含first-read，但复制时root已并发修正，实际是最终8d10版本；不能作为原漏洞草稿。原问题来自先前只读源码检查，旧Base/投影反例仍独立保留。
- 没有导入外壳、运行main/prepare/execute/attest、读凭据、访问网络/SQL/浏览器/服务，也未修改现有执行源。产物仅var/t1291。

有限复核结束；本报告不替代root后续实际原包、全部资产、恢复和正常关闭验收。
