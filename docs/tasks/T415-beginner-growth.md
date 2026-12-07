# T415 正常新手移动、战斗与单点成长驱动

基线 d17cacf；只新增本任务工具、定向 unit 和本文。离线实现，子 agent 未连接实服、浏览器、SQL、凭据、进程或缓存；root 独占实际执行。**1707120702 已由 T410 唯一创建 slot2，不再创建。** T410 原报告 SHA256 `8a887f5a5f379011f03e4902a84d8534c914ef9cb933bb8c30e400c8d5263c15`。

正常流程：新的真实02完整三角色逐字段核 T410（包括两旧角色保护行），正常单选 slot2 进入130。首入字段及全部资产与T410选定字段核对，动态 entity_id 从本次实际66获得，不固定历史22。正常画布鼠标点击；当前碰撞 active、nav.find 路线与 findNative <=6格段，屏幕变换含实际canvas矩形比例。每段保存真实75/当前latest，模拟到达仅供下一次正常点击导航，不宣称模拟坐标是服务器最终到达证据。目标区域约(70,129)，沿途已见合法目标可直接转战斗，不重复区域研究。

只选当前可见 kind4/resource1或2/level1..3、存活且明确HP目标。宠物参战复选框保持未选；每个目标只一次正常下拉选择及普通攻击按钮，等待实际持续战斗，不循环补点攻击；最多5不同目标、80段移动、6次停止、120秒战斗、240秒总业务预算。每目标30秒未获死亡观察则正常停止、保留partial。HP<=一半/死亡、目标未知或换代、地图/epoch/actor改变、恢复或超时均停止后续操作；正常同属退出，异常清理沿T410双读归属检查，绝不采用替代连接。清理另给35秒/8次，未知退出不重试。

首次自己B8与正自由点后停止战斗，正常角色面板选择力量并确认一次。POST严格冻结当前expected；唯一BB计数增量1、实际BC计数推进、权威P→P−1、当前同请求唯一confirmed历史和正常UI收据同时成立才observed。B6/BC/B8真实公开事件留档；区分无kill、kill无XP、XP未升级与升级加点。仅HTTP成功或点数变化不算通过；保留失败/partial，退出码0=observed、2=partial、1=failed。缺失完整4A/46/资产/任务屏障禁止操作。没有拾取、奖励、宠物、装备、技能SP、teleport、fault或resync API权限，不直接发包。

真实记录包含首入/最新/最终完整公共资产、过滤他人名称的可见实体、当前motion、每次短段计划与75、目标前后及自己伤害、成长事件、公开请求、包计数、HTTP静态body SHA和源码/loaded源证明。死亡可能先于stats投影，未能满足严格public检查的最新原公共投影亦保留。死亡与自己攻击同时出现只称有界观察，不假设排他击杀、XP公式或SQL保存；未来必要重登再核成长耐久。

离线验证：

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest discover -s tests/unit -p test_beginner_growth_driver.py -v
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python tools/check_beginner_growth.py --help
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python tools/check_beginner_growth.py --print-source-digest
```

root集成后重新算digest，先fresh核独占租约、offline/close、PID/cwd/loaded证据。CURRENT历史PID93082/父93052、loaded db96cf5、offline60/close59不可直接充当当次证明。执行参数同T410，但输出须新建 `var/t415-*`：

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/check_beginner_growth.py \
  --exclusive-root-lease --source-commit <FULL_CURRENT_COMMIT> --source-digest <CURRENT_DIGEST> \
  --loaded-gateway-commit <FULL_LOADED_COMMIT> --gateway-owner-pid <FRESH_PID> \
  --gateway-owner-cwd /Users/jun/Repos/lrmm-web \
  --expected-offline-epoch <FRESH_OFFLINE> --expected-close-epoch <FRESH_CLOSE> \
  --expected-zone-connections <CLOSED_ZONE_COUNT> --output var/t415-beginner-growth-01
```

任何partial后先保留原报告，由root据实际结果决定后续；工具不自动重登、重发加点或创建。交付后停写；里程碑root核成果集成/无独有内容，归档必要var证据再清任务树/分支。子任务不执行删除或推送。

离线结果：8项定向unit通过（含完整02/缺4A、错误hero/map/actor/epoch、死亡/半血、危险/失效目标、加点重复及缺BC、正常画布意图、换代清理零POST）；help、digest及diff检查通过。未运行全量回归，未执行实服或声称自然升级完成。

root审查补正：LiveConnection.move在HTTP发出前先登记本地slot0 pending，guard重核导航原本会误判为上一动作未结束；仅guard允许恰好自身slot0 pending（服务端pending仍须空、实际origin/target/generation/native短路不变），规划下一段仍须全idle。新增执行原PLAN JavaScript的离线回归覆盖自身/其它/多个pending和route，避免首次移动被工具误挡。
