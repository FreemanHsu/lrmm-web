# T1339 · T1337 普通 881 外壳只读独审

结论：所审冻结版本未发现确定阻断。仅支持 root 继续独占现场前检，不代表 881 已取得、施用、恢复或保存。主库审查 HEAD `745586ae`；所有产物只写 `var/t1339`，未导入 wrapper，未运行 attest/main/prepare/execute/deploy，未访问网络、SQL、凭据、浏览器、进程现场或服务。

## 前像与原证

`var/t1337_root_runner.py:63–79` 的十二固定 SHA 全核同，游戏、保存、配置三份旧租约均 released。原执行源码 tar 内 T1318 runner 与上次冻结审稿逐字相等（SHA `3bb87c64aeca490a35d479716587432db14612c4d15e69d950c70f1c66414ab4`）。T1326 独审引用的是本次实际原 report SHA；T1325 所选保存与 T1331 配置状态、退出、证据稳定成立，二者 offline 核心同为 840/last_close839。

`predecessor_fresh`（94–104）确用 actual839 的 `refined_before_close` 和同 entry `refined_recovered`，不是旧 833。57 原包完整入图证明与报告 `refined_recovery_raw` 相等，唯一原68 `received_ms=2317166940.460625`。实际收尾原包为空，独立核 HP39543/MP915 floor。原五张 201 槽19–23 的完整前像 option2/4/8/16/32、level1 与 GP4149072335 均由该原报告读取。

新 fresh 由原 CROSS 全资产比较，保留八宠原120B/decoded和九timer原时界；离线时长不扩大许可，正常化仅比较副本。五旧201分别改值、GP、budget、过量timer减少、HP回退、宠raw92变化均拒绝。原 helper 未增加生命容差；`wire_serial_verified=False` 和既有活动宠债务保持。SQL 串号不借 wire 证明。

## 两 phase 与清理

`config`（38–45）与 prepare/execute（297–344）维持显式 acquire/prepared、真整数预算、UTC恰600秒、准备时效120秒、源码/部署/租约冻结。取得仅 NPC33普通201 后 NPC57普通881各一，动态目录和槽位、2500/500万单价上限、总5002500，24移动/每商人12、4开4关2买，无回城/施用/恢复。prepared 零移动购买回城，仅一次 C3、三证64/1后至多一次完成态恢复。

prepared 的 prepare 仍要求取得完整根审、raw/report SHA、正常关闭、同 terminal offline 和 durable released（313–321）；fresh 再核整笔取得资产与所选完整记录（106–132），不能把五张附加201当普通目标，也不预设未来槽位。

`prewrite`（239–294）在 arm/dispatch 双检查，未知 path、未决购买移动、第二 close、第二施用/恢复、超时或错误业务均不放行。新 body/目录/quote 委托当前真实 WISDOM profile，取消及刷新沿既有零写门；资产归一前核本次唯一请求、公有收据、真实原包。完成凭证不足不能以恢复补 ACK。

自动恢复只 cleanup，复用原 auth_progress/精确 origin_close/map/role，不能继续业务；close 可在业务过期/错误后委托原精确退出。`anchor/state/close/npc300_boundary` 与 T1318 AST 完全相同，`json_equal/tail_floor` 亦未改。底层 T1060 仍在 dispatch 前重新核 prewrite，可能发送后不回滚计数，取消/退出互斥；审查不承诺任意外部故障都能自动完成清理。

## 部署边界

preflight 读取 T1318 自有部署/启动记录，已加载源 `615cd550`、214后端与274缓存来源；当前相对旧加载源的 gateway 差异恰为两个已审 provider。实际 PID/lstart/cwd/argv、gateway 单一127.0.0.1:18800、SSH四固定127.0.0.1端口、无18800使用者仍由 root fresh 执行核查。当前 HTTP 根据磁盘及 web 差异计算，未把旧37 HTTP指纹直接当新静态页面。

deploy 自身不启停服务：freeze 要求前检120秒内、已证旧两PID退出与五端口空；attest 验新源/cache/精确监听/无使用者、完整offline空last_close、完整九能力及当前HTTP。旧服务正常关闭动作仍由 root 按已证所有权执行。本审查没有查询现场 PID、监听、HTTP 或当前角色。

## 有限检查及原失败

- `probe.py` 29项首轮通过：十二pins、原完整entry/tail、实际外层prewrite的明确假collaborator反例、清理/一次恢复及真整数/UTC租约。假对象仅测试外壳委托，不冒称实际业务资产集成。
- `fresh_probe.py` 18项：真实839原68、五旧201与全资产拒错、完整九能力/缺项/重复/布尔option_level拒绝。fresh为明确合成比较，不是认证或实际入图。初版布尔反例误用额外level键，后改真实option_level重跑通过，原日志保留。
- `final_probe.py` 12项首轮通过：两个实际SSH断言的精确/通配/额外/缺口反例，真实纯purchase_quote的201/881值与上限。
- `evidence_check.py` 最终通过：原tar wrapper、T1326引用、配置3×54/完整末五、三released、offline关联、六函数AST不变、仅两provider差异与审稿冻结。首两轮为本探针预期错误：误写T1326状态为passed（实际专用 `independent880_acquire_prepared_verified`），及误要求SQL返回行排序。保留两原脚本和两失败日志；修正后仍要求唯一三item/每行54/末五1,1,3,1,6，未改变任何原证或执行源。

初次读取猜测的T1335文件名不存在，已通过rg定位并完整读实际 `T1335-refined-wisdom-live-contract.md`，记录在read-notes。未运行默认回归；root报告的187/126/74JS/正常Chrome139不计为本次亲验。

## 冻结与未知

runner SHA `b249315bd634a40dc54cfa091aa006aeea1c1fa1dd4d2bb6f07197ae60f8a6b1`；preflight SHA `4cab5fe7992326d4e702bf1752eb318564e8a753bc706485d33e6525978f206b`；deploy SHA `215fdd9f7d921c019690e8475449a04b48b340bf2d068b28e0cf35e750a70d3a`。均与阅读开始保存副本核同，相对旧冻结稿diff和全来源SHA保留。

尚未亲验且必须 fresh 核：当前自有服务/使用者/HTTP、真实角色与timer、目录/价格/可达性、正常UI时序、新881实际结果及最终关闭释放。任何未决沿原门停止，不重发；活动宠跨entry回退、实际收益、5910、原Windows/长期及全量保存仍欠。完成停止，不扩展下一机制。
