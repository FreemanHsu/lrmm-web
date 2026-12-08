# T867 · 原范围驱动显式群体治疗12模式

基线25b3c239，工作树`codex/t867-area-heal-live`。只扩展既有`tests/browser/test_area_stun_live.py`，新增本任务和`tests/unit/test_area_heal_live_driver.py`；无生产改动。未联网、Chrome、SQL、凭据读取、原目录、公共缓存、网关或实服操作。指定`test_self_effect_live.py`不存在，已读取实际`test_self_effect_family_live.py`，复用其已证计时物品集合；未复制登录、快照、原包归档或恢复传输。

## 可审查执行范围

旧无参数11/lv1流程保持原默认。新模式只供root显式执行：

```sh
.venv/bin/python -B tests/browser/test_area_stun_live.py --heal12 --execute --gateway-pid <root核定PID> --output var/t867-area-heal-actual-01
```

输出目录必须新建、位于本库var且使用`t867-area-heal-actual`前缀。沿OwnedSession正常slot0/arlen1707登录，fresh完整12lv2/100MP/静止本人中心及全部自有宠完整统计；可见其它玩家或其宠即停。不移动、不召唤、不造伤害、不追多目标。正常UI选择/取消零POST与零原写，再一次确认。前置不符、脚本异常、结果不明均不重发。每个正常/失败路径最终沿现x.close退出；已送退出而未核实不会再次退出写入。

发送前冻结本owner的本人及当时自有宠代际、资源；实际95决定HP义务，不从范围推目标。保留有序结果原值（名义治疗量），独立记录主人与各自有宠BD/BC HP序列，允许HP早于95或相反。主人BC03严格33B（14统计＋free_points u16＋budget u8），宠BC严格31B（synergy u8）；不把旧11的31B主人分支用于新12。MP逐包维护相邻值，恰一次扣100且无额外下降；允许扣前/扣后自然回复，不要求结果MP固定等于初始减100。空名单无HP义务；foreign owner同slot必须target/hp_observed为空，不绑定本宠；任一生命周期原包或结果代际变化保守失败。无需45或99成功。

旧entry原写只能比before多一个98。正常resync新entry只100/105、零98，历史收据不能成为新确认；完整assets(before/after)、44/合成技术、计时物品、主人及活动宠各源HP/MP差异均记录。跨entry HP/MP只核合法范围并显式留下差异供root审查，**没有断言自然增长已保存、没有把T747/T751回退称修复**。非目标资产仍精确核对，已证计时物品仅允许有限自然倒计时。最终`observed_confirmed_requires_asset_review`要求匹配95＋相邻MP＋全部自有成功HP；不是完整功能验收。失败report/原包/SHA/快照/正常退出证据均保留。

## 离线验证

统一使用主库`.venv/bin/python -B -m unittest discover -s tests/unit -p <pattern>`，cwd为此隔离树：

- `test_area_heal_live_driver.py`：10项通过，含24种HP/MP/95顺序、同值满HP、正确BC布局/错误长度、自然MP交错、缺三证/拒绝、代际替换/生命周期、不同owner同slot、0列表、无预测名单、完整资产差异和跨entry HP回退记录、复用单98计数门禁。
- 相关驱动回归：旧area_stun4项、pet_heal3项、self_effect_family17项通过。
- `git diff --check`通过。

未执行实服或新Chrome；正常页面合成验收复用root T865/T866，不重新制作。lv1实际、远端/PK、拒绝/未决/随机结果、原220/221表现仍待对应验收；本补丁没有消除任何这些欠项。无独有var产物，必要可复现材料全部入git。提交后停止，root验收集成后可按里程碑清理此树。
