# T1697 actual935 有限独立审查

结论：`independent_actual935_three_moves_assets_verified`。独立原包/资产重放通过；原报告仍为 failed，第四段 PLAN 报“Interior move would cross an exit or lose actor context”，没有第四次移动请求。未召唤、攻击或完成成长。

- 原六次 HTTP 均 200：login、slot2 选角、三次 owner-only move、logout。三 body 当前 epoch935/owner slot0 generation0，目标依次 (166,143)、(170,139)、(177,140)。六次 arm/dispatch 的完整前像、body、geometry 用原 intent 核同；三次 dispatch 预算依次1/2/3。
- 用执行时相同字节的公开 Route023Assets，顺序重放全部14条完整资产 proof，三条 accept_move 与报告逐字段一致。fixed T1693 的 actual933→935 fresh 完整桥重新计算相同。全部六宠原120B、18库存及计时、主人完整stats/HPMP/GP/XP、技能/44/任务等由原完整entry及保护门核验；fresh与末态player/pets/inventory原对象也严格相等。主人Lv20/SP3、GP8004624、XP65939、HP73/MP15保持。
- 55原捕获行；仅合法46重复捕获归并后54逻辑行。三条唯一原75与三次请求目标精确对应；zone send72计数3，除此仅64/69认证。无76/召唤/召回/攻击/奖励经济原包。RX原计数仍有65、CE各1未捕获payload，明确保留边界，不称全部载荷闭包。末完整快照后原raw为空尾。
- 末 reported C=(170,139)、T=(177,140)，motion_revision3；cached主人cell仍(164,151)。没有修改旧快照或把本地完成称服务器到达、SQL保存。下一fresh须独立核新66实际位置；本审不作未来位置承诺。
- 615个执行tar成员逐SHA核同；487个当前纯重放相关文件与执行来源核同。旧 T1683 tar只在 `opaque_evidence_sha256` 外部绑定，不是此次执行代码、不在615成员中。其var原件与 `docs/evidence/t1683-map023-fresh-approach/execution-sources.tar.gz` 均为 `dc397d11ae6b045477e20e0cfbfc53cb749e62f38a8e8d67f4c04bbd52cdaf39`，未嵌套打包或遗漏。
- 原认证唯一935、零manager拒绝/认证超时；16.223秒内正常offline936/close935，login/manager/zone完整关闭。active lease、runtime、wrapper与报告来源绑定。root随后fresh只读释放记录及released lease另行核SHA/终态身份绑定；现场由root亲验，本审没有网络/现场调用。

复现：`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1697/audit.py`，再运行同目录`release_check.py`。两项首轮通过，原日志保留；无本轮失败日志被覆盖。`replayed.json`保存完整重算结果；`audit.json`保存机器结论/来源SHA，`manifest.json`列交付SHA。未导入root外壳入口、未改原件/公共源码/Git，未运行浏览器、SQL或游戏。本审不证明生命回退债修复、完整保存或新战斗结果。
