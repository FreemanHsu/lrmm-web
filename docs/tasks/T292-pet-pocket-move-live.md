# T292 — 有限真实 UI 口袋移动验收工具（仅离线准备）

2026-12-07，主库分派基线 eeb6eaf/T287/T289；实施期间 root 集成 T286/T290，最后只读源码检查已经看到 T290 正式控件及 map-object-renderer.js。仅写本记录、tests/browser/test_pet_pocket_move_live.py、tests/unit/test_pet_pocket_move_live_harness.py 及 var/t292-*。没有执行 Git、HTTP18800、实服、SQL、console、凭据读取、Chrome、进程操作或共享缓存修改。**没有 live lease；本轮没有实际移动。交付后停写，root 独立审查/冻结/部署/调度。**

## 固定行为与身份

只供 root 在新一次独占授权下验证 uid1（root 账号归属声明）、slot1/type0/name1707120701 于 057 的口袋源0→空19。普通网页登录、实际 slot1 radio 和“进入游戏”按钮；保护旧 slot0 的完整角色列表行 hash。当前快照必须完整 pets/skills/quests，gold0，12 件固定槽/种类/数量物品和6只口袋 variant1/equipment_slots0 宠物；资源/等级为208×3/Lv16、341/Lv38、327/Lv38、278/Lv35，源0必须208。逐只从实际120B重新解析当前行并核全部字段、origin、hash、generation、packet/revision0/stats_current；历史 T266 的记录不替代本次快照。

实际流程：

1. 首次 GET 必须明确当前离线，核当前 epoch/retry0、完整 ordered close，或显式 T279 fresh-start 的完整空启动投影。未知现有会话零登录、零 Chrome、零 journal 读取。
2. 永久 reward journal 仅读固定文件，原 request_id `b3162d4e-a9ee-4fa7-85f2-18b4a65e124f`、唯一 may_have_sent operation、永久 tombstone 和历史 destination/reentry 完整证据不得改变；登录转发前再核完整 operation。正常 watermark 可推进。只在当前 online+ready 读取原角色公开 receipt，忽略 envelope journal_revision 后全文不变；offline/selecting 必须公开 operations=[]。
3. 登录/选择后保存当次完整自身 public。普通 select_option 实际选源0/目标19，核预览文本和当前 pets，再点 `pet-move-cancel`，确认禁用/取消文字、零额外 POST、零83及完整资产不变；只截 `pet-move-panel`。
4. 再次实际选同一对，核预览；明确点击一次 `pet-move-confirm`。guard 只允许 `/api/pets/move` 精确六字段 epoch/request_id/source_slot/target_slot/expected_source/expected_target；源为当次完整行、目标null。写前重新取 state 核全部资产和共享操作空闲。预算在转发前消费，未知结果不重发。ID由正式UI产生，不复用原奖励/本次旧ID。
5. 等待同当前 epoch 的权威 `pet_operation` confirmed：完整请求身份、source_generation、target_generation=null 必须一致；源0缺席，目标19必须为实际完整新67行、新 generation 大于初始全体 generation、118个非地址字节全部等于旧源。其它五宠全行、12物品及 player/skills/quests/所有 public 字段严格不变，连位置也不排除。接收计数必须增加恰一个91和一个67，发送恰一个83。来源顺序由 T287/T289 confirmed 观察器负责；计数本身不证明顺序，报告明确 `raw_wire_capture=false`，不伪造91原包或新线包日志。保留源前像、完整目标后像、公开receipt和计数前后。
6. 正式 UI 的当前 pet_operation/pets 必须与权威后态相同、busyfalse、显示服务器确认，再截图。确认后完整后态锁定到退出前，不能回旧源或同字节换代而仍称成功。正常 logout 后严格 T255 自有连接attempt/public epoch/有序login+manager+zone完整关闭；再核 journal 原 operation。

只有正常 login/select/move/logout 四个 POST；取消为本地动作。游戏 TX 只允许 heartbeat、必要64/69和一次83，无普通移动72、召唤/收回、复活、交换、奖励、消费、所有权转移、重同步POST或第二次move。失败/未知不补偿、不恢复旧槽、不保存/重登；后两者属于另任务。

## 来源与失败边界

- `hashes()` 冻结整个既有 helper 链、gateway、web、既有公开资源/历史证据及本工具/测试（当前282个源）。提交 SHA、完整 digest、tracked tree 的实际 Git blob SHA 和 root 独立声明的 loaded-gateway-commit/逐文件SHA分开记录。main 要求指定工具提交包含本工具/测试/T290/T287/T289，且全部已跟踪冻结文件与该提交字节相同；生成静态缓存仍单独逐文件hash。实际进程是否加载只能由 root 证明，工具不探查进程。
- `ui_sources()` 离线核正式 HTML 七个 pet-move 控件及 pet-ui.js 真实 `/api/pets/move`。成功还要求实际 HTTP 响应字节 SHA 覆盖根页面、pet-ui.js、live-connection.js、map-object-renderer.js；每个取得的200静态响应均与冻结磁盘 SHA 对比，并在结束再核源和已加载资源，记录为 `actual_loaded_static_sha256`，不能用磁盘hash代替响应body。
- T266/T279/T255 的有限时间/HTTP预算继承：主流程240秒、非浏览器900请求、浏览器1200请求、单次等待≤40秒；失败清理独立35秒/8请求。只能扩展已发自有login的同epoch/retry0、同专用角色/selection上下文和0→1 Zone；不接管新epoch/新retry/旧角色、不接受Zone计数倒退。共享 logout/cancel 一次预算，已证明关闭零config/零POST，未知关闭不重发。无法证明自有完整关闭则 `root_action_required`。
- 异常只存固定安全类型/代码及仓库工具调用位置；不保存任意异常消息、headers、token、config正文。截图仅宠物移动panel。报告完整自身public允许发现差异，未知结果不会被改写成成功。
- 输出必须全新直接子目录 `var/t292-pet-pocket-move-*`，拒符号链接、穿越、重复CLI和缩写；无URL、journal、SQL、进程或自动restore参数。import/help/digest没有网络、配置或浏览器动作。

## 实际离线验证

```text
python3 -B -m unittest discover -s tests/unit -p test_pet_pocket_move_live_harness.py -v
Ran 25 tests — OK (0.179 秒首个最终日志；后续脚本名修复后再次全通过)
python3 -B tests/browser/test_pet_pocket_move_live.py --help
python3 -B tests/browser/test_pet_pocket_move_live.py --print-source-digest
```

日志 `var/t292-offline-unit-01.log`，help `var/t292-help-01.txt`，当时 digest `var/t292-source-digest-01.txt`。最后源码/DOM纯只读核验通过，282源digest为 `d8060b520775c0d0e27a205b46d000eba8532e034f10d61b83d1a3db72d85e29`。并行主库后续改动必须重算，不当永久当前身份。

25项含完整mock正常UI→真实guard、真实main closed/fresh分支、导入/help/digest惰性、缺授权/缺T290/未冻结字节拒绝、未知已有会话、一次发送预算、完整六字段/嵌套bool/前态换代/空target变化、全部118字节逐一变异、其他资产/位置变化、源消失单证不足、权威收据及91/67差额、确认后回退/换代、永久tombstone/当前watermark、失败清理/已关闭零重发/旧epoch或角色拒绝、脱敏和实际响应body不同拒绝。socket/urllib/process/runtime读取均被测试拦截；生命周期字节明确合成，不读取实际journal/config。未运行真实浏览器。

首次实际离线源码门禁发现工具将transport脚本误写为不存在的live.js，门禁按设计阻断。根据正式index修正为live-connection.js，再跑25项及实际离线源码门禁通过；没有放宽门禁或执行live。

最终两源SHA：

- browser：`cd7fc9a61ee809883b27813151d897d76b2d9cf6e3e1777c26986d6e83f12eda`
- unit：`3b35260338ebb68a073d07d85e25c8e3f62916c7febbb68ab304bc02c9646035`

## Root 后续入口（仅说明，未执行）

root 必须先重新核独占权、当前来源/进程/连接和操作边界；历史 offline13/close12 仅 CURRENT 当时观察，不写死执行身份。工具提交必须已经冻结在 Git 中。示意：

```text
python3 -B tests/browser/test_pet_pocket_move_live.py
  --exclusive-root-lease --allow-pocket-move
  --source-commit <当次工具完整40位commit>
  --source-digest <当次审核64位digest>
  --loaded-gateway-commit <root独立核实已加载完整commit>
  --expected-offline-epoch <当次offline>
  --expected-close-epoch <当次last_close连接attempt>
  --expected-zone-connections <当次前一连接实际1或2>
  --output var/t292-pet-pocket-move-NEW
```

明确重启后的 T279 模式改用 `--fresh-start --expected-zone-connections 0`，不传 expected-close-epoch；仍必须明确当次正offline epoch，严格空transport及当前journal watermark，不制造prior close。CLI声明不能自行取得操作权。

未验证真实83/91/67、UI时序与实服拒绝/中断/自动恢复、服务端时效字段实际保持、Windows视觉、保存/重登或SQL、跨服/所有权/交换/召唤/复活。合法服务端时效变化也会保守失败，不降低118B完整比较。T266-03只读历史和本次synthetic mocks不当新实测。本任务到此停写待root审查。

## Root唯一真实运行01（禁止重跑）

2026-12-07T03:49:07.927129UTC结束。root先重新核原PID75043/offline13/close12，正常终止自有session83547 exit130；五端口释放后start.sh启动session46143/PID83716父83710/cwd主库/回环18800，工具与loaded同f002a6ab63fdd096348f9d1b01b50c610f0ff525，64gateway字节匹配。fresh epoch14/transport全空、永久operation SHA704a1dcb3dedcc3f9d47034fef8627876ead173c0ee0e9b37cf7bd27a0cfdb43未变。source digest951809d8685516945bd5f63eb9e18a04d1984b440cf0f762ee183351df0c0a2a。

实际专用角色epoch15、057/(107,108)；正常UI槽0→空19预览后取消，零POST；再次预览后只点一次确认。四POST恰login/select/move/logout，83 TX/91 RX/67 RX各增量1，当前fd827a87-0881-4699-bb95-1b636f030f3b confirmed；源消失，目标resource208/level16/variant1/count0、generation7，完整118非地址字节未变，其余五宠/12物品/金币0/角色/技能/任务与入图基线一致。原奖励operation不变。没有角色移动、交换/复活/召唤/消费或所有权转移，没有第二次移动或补偿。

正常close15 roles login/manager/zone complete，offline16。root03:50:08.427848UTC独立原始GET再次验证offline16/worldnull/retry0，evidence/t292-after-live-state.json。report SHAbb4ca5094e6c14df0637dfda150de0b17ddbb60b59846000f1a5072410edbe96归档evidence/t292-pet-pocket-move-live-01；root复算282源码前后、113 tracked blob、64gateway、54静态HTTP body及三截图SHA，并再次调用完整前后比较器通过。已目视03-confirmed。无raw wire捕获，包顺序依据生产确认器，不从计数虚构顺序。

当前槽0已空、19已占用，永久禁止重跑此一次工具或恢复原槽来重做。只验收正常空槽移动通信及未发取消；真实失败/交换/中断/重登/持久化仍未验，交后续被动工具。原T266-03与新T292是独立事实，不替代旧证据。
