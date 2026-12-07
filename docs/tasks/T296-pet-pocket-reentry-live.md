# T296 — T292 后有限被动重登工具（仅离线准备）

2026-12-07，root 分派主库基线 fe3df52。只新增 `tests/browser/test_pet_pocket_reentry_live.py`、`tests/unit/test_pet_pocket_reentry_live_harness.py`、本记录及 `var/t296/`。未执行 Git、实服、HTTP18800、Chrome、配置/凭据/运行时 journal 读取、SQL、console、进程或共享缓存操作。只有离线 import/help/digest、公开仓库历史证据读取和 synthetic mocks。交付停写，由 root 独立审核、冻结、重新 GET 当前状态并决定真实执行。

## 固定证据与比较

- 固定 T292-01 `docs/evidence/t292-pet-pocket-move-live-01/report.json`，SHA `bb4ca5094e6c14df0637dfda150de0b17ddbb60b59846000f1a5072410edbe96`；验证实际 observed、正常 close15、唯一四 POST、原资产比较和两端奖励 operation SHA `704a1dcb3dedcc3f9d47034fef8627876ead173c0ee0e9b37cf7bd27a0cfdb43`。不会再执行其移动入口。历史 epoch15 的 0→19 已完成，禁止重跑、恢复原槽或奖励。
- 当前普通 UI 登录/slot1 radio/进入游戏，固定 name1707120701/type0；uid1 仅 root 账号归属声明。旧 slot0 完整 lobby 行 SHA 同时与原创建证据及 T292 保护值一致，当前实际列表再核。历史 offline16 是证据，不视作当前状态。
- 跨重登只排除 `epoch`、`player.entity_id`、`pets.*.generation` 三类会话字段。`reward.public_snapshot` 原固定投影不含 world.clock。`stable_public` 明确要求原字段全集，不允许新字段默默漏比。位置 `[107,108]`、金币、HP/MP、称号、技能/技能点、任务、12物品完整字段/时效/数量全部保留。
- 六宠必须实际槽1/2/3/4/5/19，0空。每行从120B重解析，全部 projection、origin、raw hash、packet/revision0/stats_current 必须合法；每代严格正整数且互不重复。每只120B全部相同，故118非地址字节与地址都严格保留，不按资源或hash猜永久身份。重登入图后同一 session 的再次观察包括 generation/entity_id 也严格全文不变。
- 永久奖励 journal 只读，沿用原完整 validator/唯一 may_have_sent operation/tombstone/当前 watermark；操作本体 SHA 必须为原固定值。登录前及退出后再核；在线原 receipt 只排除 envelope journal_revision，并与T292完整原 receipt 比较。旧 destination/reentry 不改写、不换 epoch。

## 行为与清理

正常恰 login/select/logout 三 POST，只有普通 UI 控件点击；没有宠物选择/确认、move83、普通移动、召唤/收回、复活服务、消费、奖励、resync、SQL、console 或重启入口。被动包审计只准许必要 Zone64/69及心跳，83从未豁免。失败未知不重登、不重试或补偿。

沿用 T266 240秒/900非浏览器请求、1200浏览器请求、单等待≤40秒。失败清理另35秒/8请求，仅已发自有登录的同 epoch/retry0、固定角色/选角身份，Zone0→1不可倒退；logout/cancel共享一次预算，投递前消耗，未知关闭不能再发。清理helper读取config后再次检查严格角色type/name/epoch/retry/selection，不能趁读取间隙接管其他身份。已完整正常关闭零config/零POST；不匹配或无法确认则 root_action_required。

首次GET必须严格正常离线和对应有序完整close，未知既有会话在journal/浏览器之前阻断。不提供fresh-start，因为本任务没有重启授权。输出限全新 `var/t296/pet-pocket-reentry-*` 直接子目录，拒绝符号链接/穿越、重复参数与缩写，无自选URL/journal参数。

source digest包含实际helper链、gateway/web及资源、两新源码和固定T292证据；tool tracked-tree核所有实际跟踪冻结字节，新工具/测试/历史report必须已纳入提交。工具commit、source digest、root声明loaded gateway commit/文件SHA分别记录。HTTP200静态响应实际body单独SHA，要求根页面/pet-ui/live-connection/map-object-renderer，并在结束核磁盘及完整源码未变；不是用磁盘hash冒充已加载body。root仍须独立核真实进程来源。

## 为后续只读存档工具保留的公开证据

已读 `check_starter_reward_save.py:validate_recovery_evidence`：旧T250/T251返回永久journal中历史reentry的 `epoch/entry_generation/identity/world/barriers/owner`，当前仍为历史，不可拿来替换移动后的记录。`standalone.snapshot` 的starter_reward来自summary，无当次 `current_starter_snapshot()` 原始私有结构。因此本工具不制造snapshot或barriers/owner，也不改变journal。

真实报告将保留 `prior_after_public`、`reentry_public`、`last_public`，以及从当次state直接复制的 `reentry_context`：mode/phase/connected/ready/epoch/retry/transport/packet_counts/latest/pending；world存在clock时原样另存 `world_clock`。`current_starter_snapshot_available=false` 明示接口边界。steps沿原safe_state保存offline前、当前受保护lobby、正常关闭；closes另有完整有序关闭证明。后续SQL driver须独立比较这些实际公开字段，不伪造T233私有结构。

## 实际离线验证

```text
python3 -B -m unittest discover -s tests/unit -p test_pet_pocket_reentry_live_harness.py -v
Ran 20 tests in 0.750s — OK
python3 -B tests/browser/test_pet_pocket_reentry_live.py --help
python3 -B tests/browser/test_pet_pocket_reentry_live.py --print-source-digest
```

`var/t296/offline-unit-02.log`、`help-01.txt`、`source-digest-01.txt`、`pinned-source-check-01.json`。20项覆盖三POST完整mock UI→真实guard、原报告/来源指纹、归属前后竞态、三字段归一/同session禁止漂移、六宠各118B逐项变异（非法解析本身拒绝）、地址/数量/全部资产、永久operation及receipt、83和其他动作拒绝、失败留完整差异后仅一次自有关闭、未知投递不可重试、已关闭零请求、import/help/digest惰性、输出/参数范围、实际HTTP body不符及源码尾检失败。socket/urllib/process/runtime读取均有fence；没有真实Chrome。

实际仓库固定报告与production DOM离线门禁也通过。285源digest `a6aa11fc90f1dee2547283a8db1517e71a6977864734ff6c19c223b5b7a8d396`，T292 after_public 经上述会话归一 SHA `05ec58115781fd7233698a9f8a8a0e8c96ac31243cc0bbdd964476deff627b38`。并行来源变化后root必须重算。

## Root 后续入口（未执行）

```text
python3 -B tests/browser/test_pet_pocket_reentry_live.py
  --exclusive-root-lease --allow-passive-reentry
  --source-commit <冻结的新工具完整commit>
  --source-digest <当前审核完整digest>
  --loaded-gateway-commit <root独立证明的实际loaded完整commit>
  --expected-offline-epoch <重新GET实际offline>
  --expected-close-epoch <实际完整关闭attempt>
  --expected-zone-connections 1
  --output var/t296/pet-pocket-reentry-NEW
```

只能由root实际持有单一操作权执行。真正入图/保存、实服拒绝/断线/未知恢复、SQL、Windows视觉、原子性/崩溃恢复均未验。匹配只能说明本次正常重登可见后态保持，不能证明数据库字段或永久宠物身份；服务端合法时效变化也会保守失败，不降低字节比较。未执行live，未commit，到此停写。

Root已读完整工具及实际helper继承路径；复跑自身20与相邻T292/T294共52项离线mocks，0.887秒通过，var/t296-root-unit-01.log。没有生产源修改，上一2363默认和最终Chrome来源不变。本工具尚待一次实际被动执行，loaded仍f002a6a而工具将冻结到新提交，二者必须分开记录。

## Root真实被动运行01

2026-12-07T03:59:21.123668UTC结束；工具5cc6d9f19eb6b98d214b850eb608cb7f813b7878、loaded仍f002a6ab63fdd096348f9d1b01b50c610f0ff525/PID83716/session46143，没有重启或改生产。执行前重新GET证实offline16/close15，source digest a6aa11fc90f1dee2547283a8db1517e71a6977864734ff6c19c223b5b7a8d396。

实际只发login/select/logout三POST，专用角色epoch17被动完整入图，未发送83/移动/召唤/复活/消费。六宠槽1/2/3/4/5/19、槽0空，全部120B与T292 after逐字节一致；跨会话仅epoch/player.entity_id/pet generation归一，角色位置107,108、12物品、gold0及其余公开资产一致。原奖励operation SHA704a1dcb…db43保持；normal close17 login/manager/zone complete，offline18。root03:59:55.568575UTC独立GET再次证实offline18/worldnull/retry0，evidence/t296-after-live-state.json。

report SHA72566263efefbfec14510b15c83992c75f156fc3c82aebbdc2a93d0ba886bd5e归档evidence/t296-pet-pocket-reentry-live-01/report.json；root复算285源前后、116 frozen tracked内容SHA、64已声明gateway、54实际HTTP body SHA并再次严格比较public，通过。正常UI重登后petUI/world/全部pets一致性等待通过；本任务未截图、不声称原Windows视觉。当前数据是实服新观察，不是原journal私有snapshot；没有伪造owner/barrier。只接受可见重登保持，未查询SQL、未证明事务/崩溃持久性或永久线上身份。一次正常路径已完成，不重复登录凑样本。
