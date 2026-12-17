# 同种宠物、图鉴、背包与工坊

从隔离工作树根目录运行。仅限已由主会话核准、绑定清单且无在线租约的 rc6high，使用 fixture 原生 high8 组 B0。B0 须未动过，Lv70 模板 1 处于 087，资产版本 1，25000 绑定 GP，三只绑定宠物 2、85、2。已有同名组时不要重建。脚本不创建账号，不动其他槽。中断后保留现场，核对已提交动作，不在变动过的槽上重跑。

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.petchecks.test_petchecks
# 仅主会话在未预置时执行一次
.venv/bin/python -B -m server.acceptance.client11.fixture rc6high high8
.venv/bin/python -B -m server.acceptance.client11.petchecks.main rc6high high8
```

固定 IPv6 回环候选，Chrome 全部写操作来自普通网页。仅延迟一次原始 POST，兄弟标签沿用同一登录，先按另一只的实例 ID 写入，再原样放行旧请求。分别核本地单宠移动取消、STALE_ASSETS 拒绝及无重复写。状态 GET 与 PG 只读审计单列。真实掉落采材设每段最多 80 轮、合计 900 秒，采集时可在输出目录创建 STOP。输出在私有 var/client11/petchecks-*，run、work、network、stored、equipped 和截图须留存，只有末尾 result.json 代表完整通过。预置不计自然号、时长或首发普通号成长。

- B80–86、B90、B96–97、K28。逐实例核同种入袋、交换、指定出战、存取和重登，四值含实际与有效等级、经验、HP、MP 及上限。B83 的入口用指定槽按钮，未验证双击。图鉴查黑球球唯一条目、保底、空结果和 2+85 有向配方，核登记重登。B90 只核投影与持久性，升级、掉核和宠技等另取自然号、workshop、bands 证据。
- K01–06、K10–11、K16、K20、K22、K27。数量切换重置和非法值禁用、拆堆 7+3、异物换格、合堆和手动整理。用怪物 5、21/232/177 的掉落制作 201，穿脱、强化 +1、跨登录出入仓、再穿戴重登。+10、失败保底、回售、满包、满仓、腰带、套装、GP 和交易由 workshop、storage、party 分别举证。
- 不把本脚本当作 B77–79 所有来源、B87 自然恢复、B94 全体复活、B98–102、B105–107、B114–116、K07 自动整理、K12 成对饰品、K13–15、K17–19、K26 扩容等的证据。依 review.tsv 分开记录原版候选、延期与当前入口，未开放项不伪造按钮或成功结果。
