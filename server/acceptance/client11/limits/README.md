# 成长、加工和购销边界

在独立 client-11 工作树根目录执行。对照 [复核清单](../../../../docs/evidence/client-phase-11/review/economy-audit.md)。以下是检查方法，跑完前不签验收。

## 离线及隔离测试

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.limits.test_limits
.venv/bin/python -B -m server.acceptance.client11.limits.domain
```

第一条只用合成报价、时间、货架和品质样本。第二条由主会话用已有 Go 缓存运行源码级合成测试，不读取服务或 PG。只通过 overlay 增加一个不存在的测试文件，逐职业检查 199 个**人物**阈值前一经验与升级时刻、597 点预算、200 后不再升级。使用实际 NextXP 阈值，不是独立还原曲线或实玩。另查 310 配方、全档装备、绑定与不可出售的 376、缺费、余额不足和上溢、强化物回收、报价期限与 8 个异地商人。要求两组日志逐名 PASS，无跳过。结果保存在首行私有路径。

零点原页不会发出 stat。服务的 NO_POINTS 拒绝与资产一致性引用同源码的 `server/s1 test` 中 `internal/session.TestGameOwnershipAndLostReply`，必须确认是 PG 实跑 PASS。该全量命令仅主会话按独立测试配置执行，未设 DSN 的会话测试会跳过。不可将网页禁用或 Python 单测写成这个 409。另核 `TestWorkshopReceipt`。

## 两次独立网页运行

仅主会话在 rc6high 标准规则、空闲实例上依次运行。两条建组命令仅在对应组不存在时各执行一次。无需 high14。若中断，留存现场，核对已发请求、租约和账本，不能在动过的样本上重跑。普通号可换 limits2 等，高号只接受普通高组 high18 或 high19 中未动过的 B0。

```sh
.venv/bin/python -B -m server.acceptance.client11.lab rc6high limits 1
.venv/bin/python -B -m server.acceptance.client11.limits.main rc6high limits

.venv/bin/python -B -m server.acceptance.client11.fixture rc6high high18
.venv/bin/python -B -m server.acceptance.client11.limits.main rc6high high18
```

- limits 只用未登录的 A。零点核四键禁用、实点无提交。057 零 GP 买 1 瓶拒绝，领 1000 绑定 GP 买 1 瓶后乘车 40 GP。111 对齐 62 个货位与 NPC 8111，940 GP 买 48 瓶拒绝，47 瓶报价到期拒绝，再查看新报价买 47 瓶恰好归零。再买被拒，免费返程后重登仍有绑定红药 48 瓶。约需一次 90–120 秒真实等待。异图原页结论限 057 与 111。
- high18 的 B0 预置 Lv70，在 087 领取补给回城，沿 petchecks 实采 376 和 5407。057 核工坊 310 条选项的五品质显示，先停在 201 审阅等确认自然失效，检查零提交，再取一次有效报价提交并延迟到期，拒绝后以新报价实制一件，实扣 102 GP 和材料。两个到期窗口各约 90–120 秒。到 023 实猎 197，取得 5917 后返程试取消再售 55 GP。随机掉落不保证，最多 80 轮。未获得时保留 partial，程序非零退出，不得由升级物回售替代 5917。
- 延迟只拦截本页即将发出的原始 POST，正常时钟，约提前 4.5 秒截获，过期约 0.8 秒后原样放行一次。核报价、HTTP 409 STALE_QUOTE、页面提示、资产不变和拒绝号无成功回执。成功单按回执及 GP 流水逐一核对。人工延迟是故障注入，另列自然过期的按钮行为。只读 GET 状态和只读 SQL 单列。
- 本机无头 Chrome，私有目录见首行，run.json 记录候选和环境，work.jsonl、network.jsonl、receipts.json、截图与 result.json 留在私有目录。实际验收需要两次独立登录退出、31 字段核账及末次成功状态。高号途中可在输出目录创建 STOP，在下一轮狩猎检查。不得上传账号、操作号或原始材料。
