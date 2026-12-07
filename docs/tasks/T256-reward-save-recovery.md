# T256 — 严格双报告只读存档恢复核对

离线实现；未访问实服、SQL、console、秘密或真实 journal，未执行领取/观察、修改网关或提交。root 独占所有实际操作。本任务只改 `tools/check_starter_reward_save.py`、其既有 unit tests 与本文。

## 接受的唯一恢复链

保留原 T248 失败报告及 SHA，不将其改为成功。只有原冻结 `3041bb8fa927e84d8a9a4b8fd8fdd681b5a4ab6a` 的跨服 logout 校验缺陷可以进入恢复分支：失败阶段必须 logout，原 error 必须 `Matching complete owned close required`，cleanup_error 必须 `Owned epoch/retry changed`；原 ended_offline=false/root_action_required=true/closes=[]，无 journal 提取、无原 reentry。其它失败不能作为只读对账前提。

原5个 POST 必须依次 login/select/open/starter-reward/logout，cycle=0、stage 精确对应且所有响应200；后续 T251 只能3个 POST login/select/logout，响应全部200。两报告都必须有实际 SSE GET/200、无 cleanup 请求、无其它 HTTP 方法/读取路径、errors=[]、真实环境、固定 slot1/name1707120701/type0/level1、root 独占与来源 attestation、源码/资源稳定。T251 必须 observed、observation_only、正常完整关闭、此前没有 reentry。

T251 的 prior_report_sha256、request_id、reward_intent、prior_receipts 必须精确对应原报告。两次 journal 字节 SHA、初始完整 operation、结束完整 operation、两份 metadata（schema/profile/revision/epoch_high_water/tombstone）均来自 T251 已读取的原始文件。driver 仅纯验证这些提取值，绝不读真实 journal，不把重组的校验 envelope 宣称为原文件字节。永久 tombstone、唯一 may_have_sent 操作、固定 intent/baseline/manifest、sealed source、不变 destination、完整新 reentry、精确 API receipts 和公开本人资产全部重放核对。初始与最终 journal 修订单调、high-water 必须对应两个 offline epoch；原 destination receipt 的修订也有界。

连接 epoch 为 C 时，原 destination=C+1、观察前 offline=C+2、当前 reentry=C+3、最终 offline=C+4。原 close 属于连接 C，角色有序为 login/manager/zone/zone；最终 close 属于 C+3，仅一个 zone。T251 初始 prior_close_attestation 与 offline_before、最终 normally_closed 必须一致且 retry=0、空 world。不会把旧 last_close 错认成目的地图 epoch。使用 T255 共享纯 close 校验器；旧正常 T248 八 POST 模式也按此连接模型修正。

只有上述完整链（或原正常八 POST 链）通过后才允许 driver 的 `untouched_starter_reward=True`。恢复链额外要求 destination/reentry 的完整 inventory 逐值相等，拒绝旧历史 reentry、公有字段等价推导的新屏障、任何中途物品动作或额外登录。8326/type1 的10800秒规则仍只是 T252 静态解释；其余时效、未映射宠物字段、保存队列与崩溃耐久性仍 unknown。

## 来源与新旧提交分离

`--source-commit` 是当前冻结工具提交，不能声称生产加载此提交。原 T248 来源按原提交逐 tracked 文件 `git show` 核验；原 hash inventory 必须精确等于当前 T248 inventory 减唯一新增的 T255 close regression test，不接受任意子集。未 tracked 项仅允许现有 web 生成缓存，须与当前指纹相等。

T251 当前源码、driver 相关源码和当前 commit 对照。`loaded_gateway_commit` 必须仍等于原3041提交；T251 `loaded_gateway_sha256` 对全部 tracked gateway 文件（含 cipher-table.json）核验 Git 与当前字节。driver 持续指纹也含 cipher-table.json。此证明是 root 的加载 attestation 加本地 Git 字节对照，**不是进程自证**。输出分别保留 original_reward_commit、source_commit_attested、loaded_gateway_commit 与 loaded_gateway_provenance。

旧失败报告时间只要求早于 T251；修复耗时不强迫重新领取。T251 结束必须早于当前且在30分钟内。每次 SQL 前后仍复核两个原始报告的固定字节 SHA、当前源码、最新观察 freshness、严格最终 offline 身份；证据变化立即停止，无重试。

## root 后续执行接口

原有显式 opt-ins 保持，恢复分支仅新增成对参数：

```text
--reward-report <未经改写的原T248失败report.json>
--reward-report-sha256 <原报告SHA256>
--observation-report <T251成功仅观察report.json>
--observation-report-sha256 <观察报告SHA256>
--source-commit <当前冻结工具完整提交>
--source-digest <当前driver摘要>
--expected-offline-epoch <最终offline>
--expected-close-epoch <当前重登连接epoch>
```

还须原有 `--exclusive-root-lease --loaded-source-attested --read-only --setup-doc --output`。缺失一半观察参数、混用 digest-only、报告 SHA/路径/大小/重复 JSON key/符号链接等问题均在凭据或网络前拒绝。输出必须新文件。无观察参数继续使用原正常 T248 八 POST 路径，不宽泛接受失败报告。

13个固定 SELECT、逐条 read-only/console logout确认、每条前后 offline/source/report复核、总时限、失败不重试与凭据清理均保持。结果只是 selected fields observation；匹配不等于完整 persistence verified、25调用奖励 ACK 或复活点验证。

## 离线验证

`python3 -B -m unittest discover -s tests/unit -p test_starter_reward_save_driver.py -q`：25项通过。包括双报告成功、历史旧报告/新工具与旧加载版本分离、精确两Zone close、50余个失败/时序/身份/source/journal/receipt/额外POST篡改子向量，以及 main 对两个固定SHA反复guard、local Git固定对象读取边界。原18项只读SQL/mock console测试保持通过。所有 journal fixture 仅独立临时目录，SQL/HTTP/console/进程为 mock；不构成真实保存结果。
