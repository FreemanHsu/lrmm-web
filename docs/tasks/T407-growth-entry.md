# T407 正常角色入口与零点门禁

root独占实服，基于T403角色实现与T406恢复修复，工具tools/check_growth_entry.py。
仅一次正常login/select(slot0 arlen1707)/logout，正常角色按钮与Y、四属性真实stats[1..4]、free_points0与四按钮禁用；不发送BB、不模拟事件、不使用任何物品。
顺带读取T398已消费后的普通3704 slot18×985，完整记录必须与固定T398报告对应源相同；装备6/背包19空/GP亦核。完整entry/final资产保留，但其它字段/时效/宠物不声称本次全面保存验收，不复用旧严格全字段相等假设。

工具复用已验有界读/实际HTTP静态字节/正常选角/仅自有连接清理。源提交和loaded gateway逐字指纹冻结；PID/cwd由root独立核。route仅正常三POST，每条最多一次，意外请求停止；未知结果只清理自有连接，不再发游戏意图。失败原报告保留。

离线测试覆盖权限边界、单次预算、真实零点与985精确前件及所选装备/GP。真实执行结果待归档，不能据工具实现声称通过。

实服02通过，source/loaded04ecb1d，epoch57→offline58/close57；root核123源/63HTTP静态/2图，实际四属性1116/907/716/705，free_points0、HP39543/39543/MP915/915，零BB/零资产，985与装备6/GP所选保存相符。证据见../evidence/t407-growth-entry-02/README.md。01系统python缺Playwright登录前失败零POST保留。只读工具5tests初次异常类误写ValueError，改为既有HarnessFailure；业务断言保持，53定向及3300完整回归通过。
