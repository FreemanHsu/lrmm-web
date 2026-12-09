# T1021 · 既有驱动 positive18 正常本人观察模式

基线 `67b58db3`，独占 `codex/t1021-pet18-live-mode`。仅编辑既有 `tests/browser/test_pet_target_live.py`，新增对应unit、本任务及 `var/t1021/`。没有适用 AGENTS.md；已读 T1015/16/17/18/20、T923与原驱动/OwnedSession/revival/资产/lifecycle合同。此轮纯离线，不登录、不执行HTTP/SQL/网络/Chrome，不操作账号/配置/服务/主树。

新增 `--positive18` 独立入口，既有全部函数和类AST逐一保留；默认 CLI/原 `main()` 不变。并非另建登录/driver框架，继续用 `OwnedSession` 的正常UI、唯一armed intent、源文件hash、RX脱敏、正常close。新子类只收紧480秒业务窗口/9个非logout POST上限，保留120秒正常退出余量，报告总上限600秒。动作预算：8115最多1、8D最多1、18最多1、8C最多1、resync最多2；移动/导航/普通攻击/回城/学习/加点均0。不得将离线测试当作18实服或成长成功。

## 根审基线与命令

root完成真实成长并正常退出后，制作以下proof，命令分别固定report与proof文件SHA256。两文件必须在当前checkout内，可为JSON或 `.json.gz`，source pin会覆盖它们。

```json
{
  "status": "verified_slot2_pet18_baseline",
  "report_sha256": "<report文件64位SHA256>",
  "source_commit": "<与report.source_commit一致的完整40位SHA>",
  "baseline_step": "<report.steps中唯一且明确的step>",
  "baseline_state_sha256": "<该state的canonical JSON SHA256>",
  "full_other_assets_verified": true
}
```

canonical编码使用Python `json.dumps(state, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()`；可加schema/reviewer。report须 `ended_offline=true` 且 `normal_close_verified=true`；仅下面明确T1019 schema可用独立root proof补足未置true的关闭标记。不要求step名为final_assets，不信任旧历史等级、旧208或字段存在本身。

```sh
python3 -B tests/browser/test_pet_target_live.py --positive18 --execute \
  --gateway-pid <root-current-pid> --revive-first \
  --baseline-report <reviewed-report.json.gz> --baseline-sha256 <SHA256> \
  --baseline-proof <root-proof.json> --baseline-proof-sha256 <SHA256> \
  --output var/t1021-pet18-actual01
```

仅root可实际执行，输出目录须不存在。`--revive-first`是允许一次普通复活，不要求已alive再消费。任一基线/fresh资格不符，零游戏业务写入结束；login/select/logout属于正常会话管理。

## 正常有限流程与保护

fresh主人明确slot2/1707120702、Lv≥20、地图023、静止存活/无装备/空业务，六宠完整口袋0..5，唯一278/Lv35在5。使用root新基线冻结主人等级/经验/自由点/完整stats、当前208所有字段、所有其它资产/原67；选中278首次使用前原67及HP/MP严格一致。主人自然HP/MP仅允许非下降且不超旧max，差异逐项保留。其它时段复用既有assets的选宠不可变raw spans/decoded字段及完整资产diff，HP/MP差异仅记录、不修复。inventory仅原EXISTING_TIMERS且实际elapsed+5界限允许；root基线最多一小时，执行本身仍≤600秒。

若278state1且显式允许，正常UI一次8115（必须fresh slot2、准确count和普通字段），独立核同epoch C3计数、精确receipt、唯一有序A4/85恰减1、A4原PetView投影、全部其它资产及raw67。一次resync必须只64/69，新entry实际RX中唯一新67/state0与当前origin一致，旧A4 raw30=1不能冒充新包。已alive直接跳过复活，不发送8115。

一次正常口袋5→active0的8D；原PetLifecycle/PetSummon重放实际当前66之后六宠和生命周期，完整rows/revision对齐，8F→BC与计数独立核。匹配90只记录等级拒绝，资产核完正常退出，零cast/零重复复活/召唤；磁盘korea不当loaded global承诺。

18只允许278/35/variant0活动槽0、HP>0/MP≥16、owner完整空effect5、双方静止8格内、精确顶层entry_generation与唯一固定capability。正常预览取消核0POST，之后单确认UI/API。RX仅safe_rows白名单，不记录TX98/身份尾。原PetPositiveCast独立重放宠BC/BD相邻16、matching99、本人45 start18:5，与完整真实receipt逐字段核；ownerMP/66历史/9A不补证，六排列和结束先于MP均保留原语义，0/14/拒绝/未知按真实终态。98计数在同entry准确+1。未知/矛盾/超时无重试。

有已观察cast receipt后，正常hard refresh核0POST、同epoch/原write计数及原receipt完全恢复；已解决结果再正常一次召回（首空必须5），原PetRecall核53/8E/新67，再一次resync和完整资产核，正常退出。unconfirmed仅一次正常resync和资产观察、退出，不用恢复补齐旧ACK或重新施放/召回。异常最末正常close，若logout已发但未核完不重发。报告始终 `save_claim=false`，HP/MP回退或差异交root审，不声称修复/全保存。

## 离线检查与边界

`var/t1021/unit-initial.log`保留首轮两项夹具/适配失败：owner BD3应由主人通道忽略，不能交pet_control解析；macOS临时目录规范路径需resolve。修正后11项通过，新增复活新67和完整模拟后13项通过。最终13项通过（0.241秒）；相关 `test_pet*live_driver.py` 集合211项通过（13.528秒，包含这13项，不作224项唯一合计）。CLI help及最终diff检查通过。首个diff检查只发现文件末尾多一空行，修正后通过。最终日志和源hash/AST检查见 `var/t1021/checks.json`。

测试从已归档664公开状态构造明确synthetic主人20/208成长/278活宠，不代表今天成长已达成。覆盖新基线字段冻结、未用278原67/MP不能回退、alive不复活、未授权dead零业务、前件/本人目标、三证六排列与先结束后MP、失败/抵抗/拒绝/unknown、重复/缺失生命周期、90零cast、一次复活消费/新67、单次传输错误不重发，以及完整正常施放→hard refresh→召回→重入。原所有函数/类AST与基线67b58db3一致。

尚无T1021真实召唤/复活/18/保存观察，未承诺角色已升级、原18收益/持续长度/覆盖、自宠目标、原视听或Windows。有限提交后停止，由root在现有实际批次释放后顺序审查/集成。


## 有限兼容修订：T1019 close与实际write基线

root请求修正两处兼容后停止。只读核 `var/t1019-actual01/report.json` 与root-review：实际 `tool=T1019`、`mode=slot2-growth-only`、`normal_close_verified=false`（初始化标记未更新，不是字段缺失）、`status=failed`，但真实667会话已正常关闭至668。只归档必要关闭字段投影与原report/review SHA至 `var/t1021/t1019-close-schema.json`；它不是成长成功或符合18等级的基线。

仅上述tool/mode、actual_game_server=true、synthetic_events=false、ended_offline=true允许根审proof另附 `normal_close_verified:true`。函数仍逐项核：精确close_identity四整数/attempt=public/zones1；terminal offline/notready/disconnected/worldnull/pendingnull/zone0、epoch+1和retry；last_close同attempt且login/manager/zone全部complete；唯一末尾logout/body{}、同attempt、已派发和最后HTTP200；最后accepted authentication boundary/最后auth snapshot的epoch/retry/goal一致且本attempt未早关；末次owner在线快照与关闭身份一致。其它legacy schema不获得该例外，原failed状态保留，root仍须独立签完整资产和关闭proof，baseline唯一step/SHA与fresh等级≥20不变。

实际召回 BC→53→8E→新67 已由原PetRecall支持；positive_lifecycle原本只在检查控制序列时排除BC/BD，同时完整重放其stats/revision，因此未改该函数。新增同shape正例，以及篡改BC、缺包/乱序负例，确认不会把合法BC当额外召回，也不会漏掉其实际资产变化。

positive_proof现由实际调用传入receipt。source核 `gateway.standalone` 的snapshot bridge_ms、RX received_ms与 `pet_positive_session` callback write_started_ms 均来自 `bridge.now()`。采集offset前移到before_cast快照之前，按 `before.bridge_ms < received_ms <= write_started_ms` 仅折叠同epoch当前caster实际BC/BD，再要求重建MP精确等于receipt.expected.mp；快照已覆盖旧包不重复折叠，仅实写后RX进入三证。自然MP例50→52在写前，真实扣费52→36在写后，可正常confirmed。clock缺失/逆序、漏包或MP基线不一致保留实际receipt及review_reason，观察结论unconfirmed/根审，不把它报为产品错误，不重发。原raw/HPMP不改。

新增close schema矩阵、BC夹带、一个写前自然回MP场景后共16项定向离线通过（0.241秒），其中含原全部函数/类AST保护和完整正常流程；未重复已过211项集合。日志 `compat-initial.log`（15项）、`compat-final.log`（16项）。没有实际登录/HTTP/SQL/网络/Chrome/服务操作，没有改原T1019报告或主树。本次提交后再次停止。

## 首次actual01后的有限刷新观察修正

698普通8115真实8→7/A4，699新67/state0及正常8F/BC召唤；首次18原99结果0/MP65不变/无45已根审，实际失败样本保留。其后reload观察Error，正常offline700；原异常message为空，不能证明具体JS异常。旧代码在DOMContentLoaded后立即经worldPreview.live.get轮询，存在模块尚未初始化的读取间隙。仅positive_run加显式最长15秒客户端模块就绪屏障，再走原authoritative ready轮询；记录navigation/client-ready/state/verified阶段，缺证仍退出，零重发。16项既有专项通过，不代表原失败已变通过。原active278需要正常只召回收束，不重新复活或自动补发。
