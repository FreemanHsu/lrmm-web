# T1320 · T1318 普通880外壳有限只读独审

结论：在所审冻结版本中未发现阻断。此结论仅支持 root 继续其独占现场前检；不代表880已取得、施用、恢复或保存，也不授予审查者任何实服权限。审查起点主库 `65a33f085cab112638357d24b007486e9c2a1e8c`。仅写 `var/t1320/`，未导入任何 wrapper 或运行 attest/main/prepare/execute/deploy；无网络、SQL、凭据、浏览器、进程或服务操作。

## 833 前像、原68和十二固定证据

`var/t1318_root_runner.py:62–82` 的12项固定 SHA 全部与磁盘原件相符；T1302 prepared、T1306保存、T1313配置三个旧租约均已 released。原执行源码 tar 内 T1302 wrapper 与当前保留旧原稿逐字相同，SHA `4c157edf41b9e1c0d9dfe101f3efa6a0b6525c6f116df3a5877dbc7b2bc4135e`。T1305独审的 prepared source/archive、原57包及状态对应这批879实际；不是借用878旧异常前像。

`predecessor_fresh` 使用真实833 `refined_before_close` 与同entry `refined_recovered`。纯原包证明重建等于原报告 `refined_recovery_raw`；唯一68实际 `received_ms=2314836142.508041`。`tail_floor`（84–95）核原 raw SHA、有序实际尾及根审 derived 角色；本批尾空、HP/MP为39543/915。不存在把晚到尾当完整后像或忽略尾部effects/未知opcode的新增豁免。

CROSS只用已审在线区间与本次wall/monotonic窗口建立九timer上界，离线间隔不扩大许可；归一只发生在比较副本。八宠完整原120B/hash及decoded保留，跨entry仅既有96..99规则。原四张201槽19/20/21/22、option2/4/8/16、level1及GP4154074835均从真实833取得。T1306所选保存结论独立于wire串号；外壳明确 `wire_serial_verified=False`，不能据此主张全库或长期保存。

## 两阶段限额、全资产和写前门

`config`（37–44）、prepare/execute（297–344）固定 acquire/prepared 与独占路径、root/slot0/arlen1707、真int预算、UTC恰600秒、准备时间<120秒及完整源码/部署/租约SHA。acquire为24主人移动、每商人12、201后880各1、4open/4close、GP最多5002500、零回城/强化/恢复；prepared为零移动/购买、唯一C3和至多一次完成态恢复。

prepared准备必须先有 acquire完整根审、实际raw/report SHA、正常退出与 durable released；offline终态逐字段相同（313–321）。fresh还重新证明完整入图及前笔真实普通物品全记录（108–135、172–190），不固定未来槽号。四旧附加201不会作为普通目标；取得前写门使用真实普通target规则而非“任意已有201”。

`prewrite`（239–294）同时用于arm和dispatch，先核freeze，任何close尝试后拒第二close/业务；每笔有限计数、无未决购买移动、当前实体/两目录/完整quote/UUID、选中全body和原三证才允许后续。完成原收据先与同请求/当前状态/原包核同，再交资产helper归一；不能用后笔归一洗掉早期差异。未知/partial不进入完成态resync。`refined_current/_refined_capability` 对880只接受完整精确八项能力，旧单项能力也必须相等。

自动恢复（145–163）触发cleanup_only并记录错误；复用原auth_progress和精确origin_close、map/role证明，仅认领清理上下文，不继续交易。close（230–238）有限只读等40秒后沿原精确正常退出；业务过期/错误不阻止正常cleanup委托。此审查未对未知故障承诺一定能清理，失败仍应保留并交root。

## 部署与自有服务边界

preflight核旧T1302 deployment/startup、旧加载git blob与当前gateway仅两个已审profile变更、缓存不变、实际PID/lstart/cwd/已知argv；SSH恰四个固定127.0.0.1监听及gateway单一18800，共五端口，且18800无ESTABLISHED使用者。offline全核心字段须与已released T1313后像相同；HTTP按当前磁盘逐SHA核验，未拿旧UI SHA冒充新版本。

deploy本身不启动/停止进程。freeze要求前检<120秒、两个已证旧PID均已退出及五端口空，再独占冻结来源。attest核同源/cache/已知进程/同一SSH四端口/无额外监听/无HTTP使用者、完整新offline与空last_close、精确八能力及HTTP来源。正常关闭旧服务仍由root在前检证明后执行；审查未读取现场进程或监听，也未验证现场是否仍符合这些条件。

## 有限离线验证与范围

- `probe.py`：29项。仅AST提取纯只读函数、实际prewrite与显式假collaborators、租约断言；包括12pins、实际833完整原包证明、tail、两phase/未决/清理/一次resync/真int与UTC反例。假prewrite选择仅测试外壳委托边界，不冒称真实资产或模型集成。
- `final_probe.py`：12项。两个文件实际SSH断言的完整/wildcard/额外/缺口反例，以及已集成真实pure purchase_quote的201/880与价格上限。
- `fresh_probe.py`：17项。真实833原68与四目标前像；明确synthetic fresh比较；四旧201逐一改值、GP、budget、timer越界、HP下降、宠raw92变化拒绝；完整8能力通过，缺项/重复/bool字段拒绝。合成fresh没有伪造入图认证或操作权，实际root仍必须原包核新entry。

三组首轮断言全部通过，无产品失败。第一probe展示标签误将“历史879”替换为“880”；仅更正标签，原源/JSON保存在 `*.label-first`，详见 `corrections.json`，原断言与数据从未改变。未扩大默认回归，未执行旧业务或当前wrapper。

现场未知仍包括：fresh状态/自然timer、真实普通目录与价格、正常UI/延迟及新流程结果、进程使用者与实际释放。任何未知应按现守卫停止；未解决活动宠HP/MP回退、未证明收益/5910/Windows/长期保存。

## 冻结源码

- runner：`3bb87c64aeca490a35d479716587432db14612c4d15e69d950c70f1c66414ab4`
- preflight：`dba81c552f9ae21ca9aafbe8241ee6f9f5caf15d4353f23bb2893fea83ec9df2`
- deploy：`4b5a823903acbd36aec34e79be877519a99410964fa2a43033694e177dd8579b`

原审稿副本、相对冻结T1302差异、完整pins/审查事实/检查明细均在本目录；最终文件与阅读开始的审稿副本核同。源和产物完整指纹见 `sha256.json`。完成停止，不改任何公共代码/文档/分支。
