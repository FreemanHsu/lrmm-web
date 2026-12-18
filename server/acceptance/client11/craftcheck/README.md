# K16、K20 和 B108–113 补验

只在 client-11 工作树运行。现有 workshop 负责普通新号制作、+10 转手和 2+85；storage.mix 负责高仓库自然抽取连败；petchecks 负责 201 穿卸及出入仓。以下分别针对确定性失败档和网页旧预览、丢失回包，不能相互代签。

## 当前程序的确定性合成

```sh
.venv/bin/python -B -m server.acceptance.client11.craftcheck.run
.venv/bin/python -B -m server.acceptance.client11.craftcheck.run --postgres
```

默认离线编译 Go overlay 并运行 TestC11Memory。只新增 internal/session 的测试，调用现有 economy、pets 方法。--postgres 另建独立 PG17 簇，复用 abnormal.run.isolated 的私有目录、仅 Unix socket、系统号、空库与停库检查，输出目录前缀仍是 abnormal-。不接受外部 DSN。每个子测独立合成角色，走 session.Action 和真实持久化；测试内使用现有的 roll 回调选择分支，不改变 v0.10 概率、发布程序或候选存档。expected_catalog 是预期值，运行源码以结果里的 head 和 overlay 摘要为准。

* K20 以 80 格背包测 201，绑定矿不能抵扣自由材料，材料都有余量时满包拒绝。消耗最后一份 376 后释放原格，另耗 5407 两份和 102 绑定 GP，产物绑定。未确认、改价、过期报价均零扣。
* K16 制作 230 后逐档上 +10。+1 至 +3 无随机调用，+4 至 +7 各失败一次再成功，+8 至 +10 各连续失败四次，第五次 100% 且无随机调用。逐笔核同实例、等级、材料、费用、失败计数和封顶拒绝。
* B108–113 逆向、未确认、价格和概率失效，技巧从预置 9 升 10 后再成功仍为 10。第一次绑定亲本导致失败保护绑定，另两只未绑定亲本接续第二败和第三次必成，核保底与继承标志清零、技巧、血蓝、等级、额外力量封顶、成长区间和图鉴。另一组两亲本不绑定，使用绑定 GP，一败后换双亲成功。
* PG 模式每次受理均双发同号，核一次首答、一次重放、原回执查找、串行再放、异载荷冲突及新号携旧资产版拒绝。每次比对数据库持久化角色与资产、GP 账、物品或宠物变更。拒绝不留成功回执。内存模式不证明并发、账本、断线或网页。

## 网页专用高号

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.craftcheck.test_checks
.venv/bin/python -B -m server.acceptance.client11.fixture rc6high high10
.venv/bin/python -B -m server.acceptance.client11.craftcheck.main rc6high high10 --all
```

第二行只用于尚未生成的专用新组。确认 rc6high 无并发玩家。限 high10 及之后的普通高号组，禁止复用其他路线的组。默认只跑 A0；--all 依次使用 A0、B0、C0、A1、B1、C1，遇到第一组自然失败就追到该对成功后停。--seat B0 等允许主会话从未使用槽开始。中断时保留旧证据并单独核账，禁止在已写入的槽位重新发起此路线。

预置仅提供原版高号起点、装备、宠物与余额。网页领取药品、用 431 回城并将出战位 0 和 1 的亲本收入空口袋。两次用同会话另一普通页切换自动拾取，核未发送审阅自行关闭、在途旧确认 STALE_ASSETS 且无回执，设置恢复原值。此分支不等同于篡改报价的 STALE_QUOTE。随后每次正常确认仅放行一次原始 POST，截断已成功回包，由网页查回执。每次尝试后以新上下文重登并通过只读 web_audit，失败时核新报价、原双亲与技巧，再发新尝试。

私有目录保存 run、network、work、逐次报价与回执、截图及结果。高号属于预置后普通网页，不能计入自然练级或计时。observed_failure 和 observed_guarantee 必须按实际结果分别记录。全胜时不签失败，只有一败时不签两败保底。技巧封顶由独立 PG 合成验证，网页本路线不承诺触发。
