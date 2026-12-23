# 十一 D · S9-A 隔离增量

只在已关联的 client-11 树根执行。前三个命令仅做离线自测、构建与查看差异。主会话在 A–C 联合候选冻结后选用 lab.PINS 中实际签名。示例中 rcN 需替换为同时具有 X-LRMM-Content 响应头、自动重载和恢复探针的已核候选，编号 d10001 需从未用过。计划摘要从构建命令末行读取。用已审核的摘要替代最后一条命令中的占位字符串。

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.extension.test_extension
.venv/bin/python -B -m server.acceptance.client11.extension.build rcN d10001
LAB=$(.venv/bin/python -B -c 'from server.acceptance.client11.lab import LAB; print(LAB)')
cat "$LAB"/dd10001p/{diff,disabled,plan}.json
.venv/bin/python -B -m server.acceptance.client11.extension.lifecycle d10001 REVIEWED_SHA256
```

运行前由负责人确认其他服务已按自身规程停写，两个既有环回端口 18974 和 18975 空闲。不配网络文件，不注册后台启动，不连接其他服务。运行入口只接受本次全新安装，串行使用一个服务。脚本只在专用临时副本做故障注入，不读取其他安装的数据库和账号。构建只读候选 SHA256SUMS 列出的文件，按清单单独克隆程序配套的网页、地图和图集，不复制候选 var。Go overlay 只替换构建时的 extension.json。额外查看 old/new/read.catalog 以及对应 simulation，核对变化及不变部分。

|目录后缀|用途|内容 ID 前缀|
|---|---|---|
|p|证据、发布清单、三份目录、模拟与差异|独立计划摘要|
|a|A 版空库，移除 232 和对应刷点，保留 401 和物种 5|cf894aff88bd|
|b|B 版从 A 的停服备份恢复，恢复 232 与 001 刷点，增加 901 支线|14cd46abe5f2|
|r|A 版程序，采用 B 的停服恢复副本，仅开数据库，验证直接降级受阻|cf894aff88bd|
|c|C 版程序，采用同一 B 恢复点的独立副本，停用 232 掉核|a4981e314cbf|

A、B 对照排除同版 401 重跑。地图与图集内容本身相同，A 图集中已存在山参图片。A 发布图无该宠物和核心，B 发布图新增该宠物、怪物、刷点与任务各一。C 保留已有宠物定义与 901，掉核率和保底均为零。为满足所有物种都可获得的发布图检查，C 增设 5 与 113 的有向合成配方。该版本只停用野外掉核，不能据此声称彻底移除物种或停用任务。三版均不进入正式包。

## 运行保护与复核

构建计划的 SHA-256 覆盖 plan.json，内含源候选包摘要和各版包、二进制与内容标识。验收运行脚本不在包清单内。示例 d10001 已封存，复验须换新编号及对应计划摘要。已启动过的副本不复用。除上述五个目录外，预先确认 dd10001a-journey.json 与 dd10001a-journey.pending 未被占用。

- 商店按 30 秒时间段报价，期限为段首加 120 秒。若当前投影不足 110 秒，先在 057 通过寻路走到 (90,110) 再回 (91,110)，核对资产不变，随后填草稿。开草稿至少剩 105 秒。frozen.json 记录 expires_ms、frozen_at_ms 和相差的 remaining_ms。hot.json 的 quote_window 应沿用同一 expires_ms，且 freeze_ms 等于先前 remaining_ms，满足 freeze_ms ≥ before_reject_ms ≥ after_reject_ms > 0。拒绝后仍核原号期限，不保存报价令牌。超期或时钟倒退中止。expired.json 另测自然过期。
- 5 与 232 只允许在确认本次未掉核且保底计数吻合时继续狩猎。已掉核则停止追击，等待自动拾取，必要时按掉落格寻路。amber 或 mountain 的 events.jsonl 记录目标核心入袋实例和本人 tick 回执。第 25 杀同样先核入袋。
- B 双人独立重登后，再核两份资产和全库角色资产表的 232 保底计数。retirement.json 只保存总数。若任何人仍有该计数，C 的兼容校验将阻断，应保留原存档和计数。本演练不证明任意其他存档均可停用。

## 运行与证据

- 两个正常玩家通过管理页生成，私密凭据留在本机。真实 Chrome 控件完成 401、击杀、自动拾核、复活、部署、经验上涨和交付，独立重登。冻结保有购买草稿的旧标签页，同一会话的另一页退出。保持旧维护预览。脚本检查零活跃租约，停止服务，单开数据库备份，验证摘要并恢复到新集群。
- 在 B 安装的独立停服库，先 inspect，再按 store.TestInterruptedActivation 给 operator_requests 临时添加 c11_interrupt 约束，阻断离线发布的最后一笔回执。检查版本、审计、回执数量、资产摘要与原数值不变后移除该约束，再 activate。每个 DDL 事务复核本地集群身份、独占锁、指纹和零活跃租约。见 publication.json。
- 老管理会话须过期。兄弟页主动退出并收到撤销回执，旧标签页在 CDP 冻结期间须保留相同文档、角色和 20 GP 草稿。解冻后由网页自行探测变化并重载，脚本不导航该页。frozen.json 与 transition.json 记录退出、冻结、恢复、首次收到新版内容头、离页前锁定、主帧更换和新文档未登录状态。要求浏览器报告 reload，旧页没有写请求（social/view 为只读投影），重登前须看到新版本 config 200 与 state 401。实际登录计数与服务端 epoch 同时核验。玩家页使用候选同源 CSP、禁止服务工作线程和 Chrome 外部域名解析，监听实际请求，不装会禁用 HTTP 缓存的 Playwright 路由。hot.json 按自动重载后的文档和前后共有资源分别记录缓存命中及 304 重验证，旧报价用当前会话的请求字段做一次负向接口探测，在原过期时间前必须返回 STALE_QUOTE。该签名包含固定 economy-v5、NPC、角色、资产版本、有效期和市场参数，密钥随进程轮换。此项仅证明跨进程旧报价受到拒绝，不能据此证明内容 ID 单独造成失效。
- 新 Chrome 进程确认运营与只读均不能发布，维护员两窗并发预览，发布休闲、自定义价格 104%、标准，拒绝陈旧预览。无玩家在这些临时参数下刷进度。恢复标准后等待一个真实报价到期，核按钮状态、报价拒绝和维护预览超时。发布前后按 v0.10 的字节顺序独立重算每版规则摘要，逐项比对完整历史。见 rules.json 与 expired.json。
- 057→130 先取消不扣款，再确认 40 GP 车费，130→001→130→057 各段免费，逐段核按钮、请求、回执和余额。到达 001 后领取 901，实际击杀 232 至掉核，核对画布图集绘制，复活出战、打 001 (55,193) 的 245 培养该实例、交付，图鉴可见。113 仅用于人物到 5 级。人物 5 级时击杀 113 的 3 点经验不足以分给宠物，不再用它证明山参成长。检查原 401 和旧宠，再用两个玩家交易 1 GP，逐一核账和独立重登。见 amber、mountain、post-trade.json、published.json。
- B 停服备份恢复。旧程序 inspect 与 rollback 须同时拒绝 incompatible companion 232，随后 C 独立副本再次 inspect、activate。r 与 c 来自同一停机物理恢复点，系统号相同，数据和套接字目录不同，停止 r 后才启用 c。双账号在新 Chrome 进程复读，除掉核率和保底展示外，角色、物品、宠物、任务与余额必须相同。比较 deactivated.json、downgrade.json、recovered.json，最终所有服务停止才写 report.json。

失败不会自动删除文件或强制停止进程。负责人核对本次后缀目录的 cluster.id、server.pid、postmaster.pid 与进程命令后，仅对归属明确的本次安装运行其 ./control stop。若发布中断，按已落库版本与审计判断，保留原副本和备份。复跑换全新编号。局部结果缺 report.json 不得标作全程通过。不得提交含账号、完整存档或令牌的运行目录。离线测试覆盖三份发布图与 Go 可执行文件内嵌内容，不产生实际浏览器、数据库或服务端验收结论。

运行入口 lifecycle 仅在临时工具副本将 Playwright 默认强制焦点改为关闭。原包、已安装依赖和两端业务代码均不改。检查源文件摘要，退出清理副本。必须先看到真实 document.hidden 和可信 freeze 事件，再从同上下文另一页退出。没有这些观测即失败。d10001 旧演练已使用，不再启动，示例换全新编号。
