# T1684 optional current-monster resource filter

有限候选已冻结；仅var文件，无公共/Git改动，无浏览器/HTTP/SQL/实服。

API：`approach_visible_monster(x, s, *, walker=None, resources=None)`。

- 默认None保持原实体筛选、原JS字符串、report.approach_hint形状、save和返回walker结果。除新增kw和两个显式resources条件块外，原函数AST逐项相同；其它源码AST完全相同。
- 显式resources必须非空tuple、每项严格真int1..65535且唯一；重复拒绝，不静默去重。root可传`(197,)`。筛选只遍历实际`s.world.entities`现有存活kind4记录，不复制/改写world、不插入历史实体、resource bool不作为1。
- 显式无匹配实体在page.evaluate前拒绝；planner返回null仍沿原拒绝且不save/不调用walker。非法scope零page/零walker。正常只调用既有walker，limit=4。
- 原24格、17点goal、原内侧metadata和双native路径/代次守卫保持；没有新增导航算法、认证、资产或攻击链。
- `approach_hint`里的key仍仅为当时选择导航goal的来源提示，不是可缓存攻击身份。返回后root必须从新快照再调用current_target并做完整资产/动作前写守卫。实际931尾已移除的旧197不能重用；本任务没有读取/重放旧ID或证明未来197存在。当前native全stalled时仍停止，不宽免路径。

候选文件：

- candidate/tests/browser/test_fireball_live.py
- candidate/tests/unit/test_fireball_approach_resources.py
- candidate.patch（仅上述函数修改及新窄unit）

验证：`PYTHONDONTWRITEBYTECODE=1 python3 var/t1684/check.py`。
新7项+旧test_fireball_live_driver.py七项，共14首轮通过，check01.log原样保存。旧测试中的实际规划JS在隔离Node几何fixture执行；新增scope测试用纯Mock page/walker，明确不是Chrome或实服。覆盖默认输出、197筛选、非法类型/bool/空/重复/越界、无合格存活实体、native null零发送、默认walk与显式walker。

公共基线文件SHA256：d7f983af7d604524849ca17721ac02077675bcd741ed0017f6d4a340658afba8。
候选driver SHA256：99ba301c33bab1c955aa893b06864c79f91b61d681ea0790762fe838c8091056。
无失败日志遗漏：本批仅一次检查且通过。源码/测试/patch/log/README完整指纹见manifest.json。完成停止，待root顺序集成。
