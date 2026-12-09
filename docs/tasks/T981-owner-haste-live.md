# T981 · 29急行术 prepared 离线驱动

基线 `eb1ea6d1dde9971c11d3664bc6301d0d3892e0bf`。本任务只交付 driver、独立 unit test 和本文；未访问 live/network/SQL/配置/浏览器或网关进程。root 持有公共候选、配置核验、UI 和后续正常实服验收。此离线交付不是施放许可，也没有证明29已经实服成功。

## 显式有限入口

既有 `speed_scope/assets/receipt/run_speed` 增加默认 `haste=False`，旧调用仍是28lv3。`--prepared-haste` 与 `--owner-speed-prepared` 互斥。新分支唯一29lv2、allocated65、MP70、effect14、480000ms、CD25000；fresh map003、20项唯一已学、完整资产与效果结构、本人静止/和平状态和11/14空槽必须满足。其他效果槽不机械视为互斥；本次正常流程另外沿既有fresh66空效果前像检查。

正常流程复用 I 面板、F1预览取消零POST、第二次F1、唯一正常确认、原MP/99/45收据、硬刷新零重放、正常logout；HTTP顺序仍严格4项 login/select/self-effect/logout，业务发送只准一次98。没有学习、分SP、道具、移动、攻击、恢复或自动重试。输出只接受新建 `var/t981/actual*`，必须显式execute和正整数root已核gateway PID；self-check严格不带执行参数。

施放前校验原证据 SHA256 `15149bca7bedf749a1ee11ed6be20d6c543bc94fc6aac7d886d77913374ab4bc`，独立当前配置 `docs/evidence/t978-haste-configuration/profiles.json` SHA256 `293757b68377410597a20c1404a91efa74fec09942cf2e3ca30e9008256f27d1`。SPEED/HASTE额外源码、gateway/web以及新测试/本文纳入既有source guard。配置核验不能代替当前fresh本人状态。

## 原BC预算与保护

29专用证据识别真正33B `BC03 + stats[14]:u16 + free_points:u16 + budget:u8`，也接受原BD03 stat11的相邻70MP下降；恰好一笔下降、一个本entity/29/raw1的99、一个本人29/effect14开始45。仍校验当前epoch/request_id/期望MP和三项observed标志，保留全部原MP序列。旧 `existing_proofs` 与旧模式函数AST不变。

预算只采合法BC尾1..31，不预测25%/50%、不固定5→7。每个原BC的非vital属性/free_points必须仍等于fresh原前像；按BC和后续BD核对最新完整stats/free_points，再核world.player预算、latest slot0预算和浏览器可见simulation的budget/storedBudget一致。旧代包在读取时排除。没有对应当前原BC时预算必须不变；45开始/结束均无预算权限，结束后只有下一原BC能恢复成其实际值，也不强制回到初始值。

稳定资产投影原本不含budget，现显式补守卫：28本人预算必须不变；双方宠物及latest宠物预算保持原值。29可变预算仅存在上述证据分支，其他gold/SP/技能/库存/quest/44/合成/非vital属性/宠物原记录、位置、generation和同代vital下界继续沿完整guard，不放宽、不丢弃未知宠物字段，不跨代归一化。360秒有限观察、精确timer规则不变。

原收据和raw_proofs在任何post-ACK资产检查前保存；资产异常或三证缺失照原路径失败、正常结束拥有的会话，不重试、不改写失败结果。此流程不等待八分钟自然结束，不声称移动距离/速度收益、存档、原音画或Windows验收。

## 离线验证

新12项、旧speed11项、旧family17项通过（共40项）；旧family及更早driver函数AST回归通过。新测试覆盖1..31原预算、错误长度/非法budget、错误及随后被覆盖的stats/free_points、无BC、仅45、BC后BD自然MP回复、BC直接扣MP、重复扣费/99/45、11/14全256技能占用、12/13可用、epoch/身份/收据边界、完整资产/宠物预算/坐标/generation、宠物vital回退和显式入口/HTTP预算。

独立树尚无root公共 `gateway/owner_haste_profiles.py`，按分工从主库复制候选到独占未提交 `var/t981/owner_haste_profiles.py`；只在离线命令 `PYTHONPATH=var/t981` 加载。集成后正常使用root候选，不提交此副本或他人证据。

运行命令：

```sh
PYTHONPATH=var/t981 python3 -B tests/browser/test_self_effect_family_live.py --prepared-haste --self-check
python3 -B tests/browser/test_self_effect_family_live.py --owner-speed-prepared --self-check
python3 -B -m unittest discover -s tests/unit -p test_self_effect_family_live_driver.py
```

日志在独占 `var/t981/haste-tests-final.log`、`speed-tests.log`、`family-tests.log`。首次测试将重复同值MP包误当第二次扣费，修正为第二笔实际70MP下降后通过；首轮失败日志 `haste-tests.log` 原样保留。无实服日志或实服成功声明。
