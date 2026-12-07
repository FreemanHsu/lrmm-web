# T304 — 有限正常 UI 宠物交换 driver（仅离线准备）

2026-12-07，root 分派主库共同基线 7743a40。仅新增本记录、`tests/browser/test_pet_pocket_swap_live.py`、`tests/unit/test_pet_pocket_swap_live_driver.py` 及 `var/t304/`。没有修改旧 driver/生产/公共文档，没有执行 Git、真实浏览器、HTTP/API、游戏服务、SQL、console、进程管理、凭据/config/运行 journal 读取或共享 cache 操作。已读 CURRENT、CONTRACTS 宠物末段、T287/T289/T290/T292/T294/T296、实际移动/重登 driver、纯确认器和保存比较模型；复用方案已先报 root 并获同意，root 指定仅 normal closed 模式，不重启网关。

## 固定范围和历史来源

只允许 uid1（root 账号归属声明）、slot1/type0/name1707120701，在正常新会话内交换口袋源19/resource208 与占用目标3/resource341。当前角色、实际选角列表及旧 slot0 全行 hash 仍由既有保护链核验。没有输入源/目标参数，也没有旧0→19、反向恢复、再试、购买806、领取383、召唤、复活、消费、SQL 或重新登录补证入口。

固定真实归档：

- T292-01 原唯一移动：SHA `bb4ca5094e6c14df0637dfda150de0b17ddbb60b59846000f1a5072410edbe96`。
- T296-01 被动重登：SHA `72566263efefbfec14510b15c83992c75f156fc3c82aebbdc2a93d0ba886bd5e`。
- T300-01 实际 selected SQL：`docs/evidence/t300-pet-pocket-save-01.json`，SHA `8bbbd6f625520222f0fabacf47f3e5b631d5015fdb53de569ce02a6ae7562302`。
- 旧 T250-04 仅作 T299 模型既有历史输入，SHA `5b2ab1911e4619aec3187aaee767fb0ce79f5b10fbe0178c2e1d3135bd25745e`。

`pinned_history` 验证真实 observed/正常关闭/原奖励 operation、T296 三 POST 与 T292 after 的完整稳定比较，并由纯 `pet_pocket_save_model.compare_pocket_save` 重算 T300 全部原 selected 字段，要求结果与归档 comparison 全等。没有导入 SQL executor，没有构造新 SQL 或私有 owner/barrier snapshot。T300 的 `partial_field_observation` 和永久身份/未知时效边界保留，旧 SQL 不冒充本次交换后的观察。

T300 历史 `source_sha256_start/end` 和 digest 必须一致，再对当时 `7743a40c2dd12e36939b4623da84264b72162491` 的 tracked Git blobs 核验；不会要求 root 后来追加的 T300 task 内容等于旧 report。当前 helper 链、生产、资源、新 driver/unit、纯模型及固定证据另行 hash/frozen tree 核验。root 声明 loaded gateway commit/逐文件 SHA 与当前工具 commit 分开记录；工具不能独立证明进程已加载来源。根页面、pet-ui.js、live-connection.js、map-object-renderer.js 必须实际收到 HTTP200 body，实际 body hash 单独记录与核对。

## 单次正常 UI 与确认边界

初始 state 必须符合 root 当次新读的正常 offline/有序完整 close，只有一个旧 Zone；未知既有会话在 journal 或 Chrome 前拒绝。CLI 没有 fresh-start，直接 Run 构造也拒绝它。root 当时观察 offline18/close17 只是上下文，真实运行仍必须重新 GET；没有自动重启/接管路径。

普通 UI 登录、固定 radio 选择及进入游戏。当前新入图所有资产先与 T296 reentry_public 比较：只在跨会话排除 epoch、player.entity_id、pets.*.generation；六宠地址1/2/3/4/5/19、完整120B、位置107/108、金币0、12物品、技能/点、任务及全部完成标志均保留。同会话则不归一上述字段。

正常交换预览→取消只操作生产控件；取消必须明确反映 UI 禁用和文字、零新增 POST 且零83，全部资产不变。再次预览后只点击一次确认，HTTP guard 写前重新核完整当前双方、原 baseline、空闲状态、取消证明、同角色 epoch 与精确六字段。当前/原奖励/旧 T292 请求 ID 不得重用；请求预算在转发前消耗，转发未知失败也不能重试。

可接受的待确认快照只有原态、源19收到原目标3完整记录、完整双方交换。不能接受先变目标、消失任意槽、单证成功、旧代替换、其他宠变化或部分 byte 相似。完成必须同时满足：

1. 源19为原槽3全部118个非地址字节；目标3为原槽19全部118个非地址字节。包括名字原字节、未知域、自身时效和全部装备时效，没有归一或容差。两次新 generation 严格高于原集合且源新代先于目标新代。
2. 当前 `pet_operation` 精确 confirmed，kind/request_id/epoch/双方槽和原 generation 全部一致。
3. 唯一83发送，实际公开计数相对写前恰增加两份67、零91；其它 Zone TX 仅原被动入图必要64/69和心跳。登出后再核增量，没有第二次交换。
4. 其余四宠与所有非宠资产完全不变；确认后再次观察不允许回退或刷新代际。

计数本身不证明 wire 顺序。报告明确 `raw_wire_capture=false`，顺序来源为已核生产 T287/T289 权威确认器；不伪造 raw packet、私有 owner/barrier 或永久宠物身份。只接受严格未变化118B，因此服务器合法时效变化也可能保守失败。

报告保留实际请求、实际 move HTTP receipt/body SHA（严格绑定本意图，错误文本不抄入）、响应状态、完整前/后/末 public、当前公开 swap_context、三张仅自己宠物操作面板截图、实际静态 body/source 前后 SHA、关闭及 cleanup 记录。正常 POST 必须恰 login/select/move/logout。UI 显示确认和双方当前 pets 必须匹配实际 world；它不是 SQL 保存验收。

## 失败与清理

复用既有 240秒/900 非浏览器请求、1200 浏览器请求、单等待≤40秒边界。失败记录 changed last_public、stage 和脱敏错误；无第二个83、反向恢复或重登补造确认。

cleanup 复用 T296 加固入口，每次 state 读取（包括 config 读取之后）都重新核本次 epoch/retry/角色/selection。仅关闭已由本 driver 尝试登录的当前自有连接，Zone0→1不可倒退；logout/cancel共享一次预算并在投递前消耗。已完整关闭零config/零POST；未知关闭不再次发出，无法确认时报告 root_action_required。永久奖励 operation 必须一直保持 `704a1dcb3dedcc3f9d47034fef8627876ead173c0ee0e9b37cf7bd27a0cfdb43`，历史墓碑/watermark validator 不变。

新输出只准 `var/t304/pet-pocket-swap-<新名称>` 直接子目录，不接受符号链接/已有路径/穿越；来源变化或静态响应不同会把整次结果保留为 failed。

## 实际离线验证

```text
python3 -B -m unittest discover -s tests/unit -p test_pet_pocket_swap_live_driver.py -v
Ran 22 tests in 0.370s — OK
```

日志 `var/t304/offline-unit-01.log`。初版21项先通过；加上旧请求ID/HTTP回执身份/构造fresh-start拒绝和来源闭包验证后22项通过。所有网络、subprocess、runtime-read 都有 fence；只有一个明确公开仓库证据白名单读取测试，用来纯重算既有 T300 report，不是新 SQL 观察。没有启动真实 Chrome，没有实际 help/digest/source-tree 命令，没有读取共享缓存；help/digest/import 通过 mocks 验证惰性。

覆盖双方各118B逐字节变化、全部其它资产、pending首67/乱序/缺包/多包、精确六字段及双方实时竞态、取消零POST、实际完整 UI mock→guard→四POST→关闭、未知投递后不可重试、cleanup config后身份漂移、已关闭零请求、失败差异保留/不交换回去、确认后回退、永久奖励/来源尾检、HTTP receipt及实际body指纹、固定历史SHA/模型重算、历史Git与当前文档分离、输出边界和禁止选项。未跑全套回归，未执行 Git 写入。

## Root 审查后入口（未执行）

```text
python3 -B tests/browser/test_pet_pocket_swap_live.py
  --exclusive-root-lease --allow-pocket-swap
  --source-commit <已冻结当前工具40位commit>
  --source-digest <已审当前完整64位digest>
  --loaded-gateway-commit <root独立核实的loaded40位commit>
  --expected-offline-epoch <当次新GET的offline>
  --expected-close-epoch <当次完整close attempt>
  --expected-zone-connections 1
  --output var/t304/pet-pocket-swap-NEW
```

真实测试单一权仍仅 root。root 最后必须核当前 resource/完整record、条件、会话、源码/已加载来源和新输出。此工具仅离线准备，不构成真实交换、拒绝/断线/恢复、保存/重登/SQL、原子性或 Windows 视觉验收。交付后停止写入，等待主验收。

Root初审：已读全部driver、复用T296/T292 cleanup、原生产交换确认及T287机器码依据；自身22离线测试0.378秒通过，var/t304/root-unit-01.log。T305独立审查进行中，真实交换尚未执行；freeze提交与新的状态核对在root执行前完成。

## Root实际执行与验收


T304-01实际一次19↔3交换通过：工具367c3fd61a8b66cd96c7a884d841bc122fb644dd/loaded f002a6a，2026-12-07T04:32:48.465383–04:32:51.952594UTC；offline18→online19→offline20/close19。正常UI取消零POST后唯一83、两67/零91，双方118非地址字节全等，其余四宠/12物品/金币/玩家/技能/任务不变；四POST恰login/select/move/logout。槽3现resource208、槽19现resource341；原奖励operation SHA704a1dcb…db43未变。root292源/123 Git blobs/64gateway/54实际静态响应SHA/三图复验，三图目视，report SHA6fdb8336bbe6da8dd87629c325b28dfc5412800f03f6eb80a645517f45fa2cf1。归档evidence/t304-pet-pocket-swap-live-01；04:33:30.703268UTC只读GET确认offline20/retry0/close19完整。请求09ff65c3-9230-44b9-a0b1-16614195ffdf，仅本次代源6/目标3→新7/8；不是永久身份。无raw wire捕获，顺序依据原生产确认器，不单据计数推断。交换后重登/SQL/拒绝/中断仍待，不重复T304、不交换回来凑样本。

实际source digest 1f2742194b68e7ecf9d68aa18269a44723e10161da20dd41c3e1dcc58f941a57；报告及原图保持原字节。
