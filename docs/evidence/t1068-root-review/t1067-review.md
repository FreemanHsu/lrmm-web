# T1067 与 T1068 root 接口有限独审

结论：当前范围未发现阻断。T1067 提交 4851eb8c2063a577a118bf1c9cac7f4be1f92738 的组件与当前 root 草稿参数、逐笔确认和失败收尾兼容；主库已集成组件与交付文件 SHA256 相同。该结论是有限离线接口审查，不代表实际召回成功或保存成功。

## 核验对象

- root：`var/t1060_root_runner.py`，SHA256 `6a0979c55673e6341f36d0f0eff6e83f4af0b06fe6324144d7171c105ee70af9`。
- 组件：`tests/browser/npc300_recall_preparation.py`，SHA256 `b7c92997df3df34fb25230dafa616db33c257a7fc76acc869edf179d990b8da0`；主库与 T1067 树逐字 hash 相同。
- 参照 T1067-slot0-recall-preparation-contract、T1068-npc300-strong-root，实际 PetRecall/PetLifecycle、OwnedSession、raw helpers。

## boundary、逐笔发送与关闭

实际组件调用顺序为 fresh(None,initial)，每笔 confirm_before(before,before)，原收据及原包证明完成后 confirmed(before,after)。root 接收同一三参数形式，fresh 建立认证归属，confirm_before 核 exact/lease/errors，confirmed 核最后派发 ID、active_slot、source_generation、epoch、kind、status 和 prior_session，并顺序锁存 confirmed_recalls。下笔 prewrite 和最终 guard 都要求以前所有 recall ID 等于 confirmed_recalls，并重新核上一当前 receipt；未确认不能继续。

独立探针将组件真实完整循环接入当前 RootOwned 的 prewrite、guard、callback 和 close，底层仅以本地 adapter 替代浏览器/网络。历史 entry 作为合成初态，实际 PetRecall/PetLifecycle 重放合成回复。0、1、3 只 active 正向全部通过；三只顺序真实收据确认后才发下一笔；每笔取消零 POST；最终八口袋后恰好一个 logout，通过 root public/attempt 完整 close 检查。

首笔 unconfirmed、错 request_id、缺少原 8E、confirmed 回调旧 epoch 四种情形均停于第一笔，不锁存确认、不发第二笔；root 仍能精确 logout。相同 report 再运行组件拒绝，不重发。探针不替换或简化 root prewrite/guard/callback/close，也不替换组件 interval/entry/lifecycle。

## 原包区间与资产边界

读取 entry_offset 至当下文件尾的只读原 capture，限制非符号链接、完整行、有界 8 MiB；再按当前 epoch 和 snapshot bridge_ms 截取。每次观察要求完整前缀不变，增量先写 observations 再分类。初次原66/八67/68/43/4A/46及生命修正与快照对应，后续原53→8E→67精确顺序与当前完整 receipt、八宠全字段、revision一致；同一观测窗口只允许一次8C计数增量，其它发送拒绝。首空目标由 PetRecall 模型/实际收据决定，未向 API 伪造目的槽。

8C为正常UI请求及实际发送计数证据，报告明确未捕获TX；本地重放 sequence 不冒充 gateway 原序号。允许的窄 timer/实际 BC/BD 证据与完整资产比较保留，最后 pocket roster 只来自实际回复投影。组件不登录、不退出、不移动、不恢复；异常抛给 root main finally，仍保留 persistence_verified=false 与活跃宠物生命保存历史债务。

## terminal 修正复验

新的 preparation_baseline 已明确要求 ended_offline=true、mode standalone、phase offline、world/pending=None、connected/ready=false、latest=[]，再与下一路线 offline 的上述字段及 epoch/retry/transport 一致。完整正例接纳；connected、ready、latest、phase、world、pending、ended_offline 七种反例均拒绝。上一轮 terminal flags 缺口已关闭。

## 产物、失败记录与边界

- `t1067-integration-probe.py`；`t1067-integration-03.log`：3 组测试通过，含 7 个主要流程场景。
- `t1067-terminal-probe.py`；`t1067-terminal-01.json`：完整终态正例及七反例。
- `t1067-integration-01.log` 原样保留：环境没有 `python` 命令，后改用 python3。
- `t1067-integration-02.log` 原样保留：合成 Session.wait 替身漏默认 timeout，仅在 root close 被调用时报错；补替身参数后 03 全通过。两项均非产品回归。

HTTP/DOM实际调度、当前实服身份、fresh lease/运行源/服务 PID 和原始实服回包未在本审查执行。探针仅把 sha/source_hashes 钉为本地常量来隔离外部环境；实际源 hash 已单独记录，未以 mock 结果宣称实服源验证通过。正常 logout 的 transport 结果为合成输入，故不声明真实关闭。未运行 live main，无 HTTP/SSH/实服/凭据/进程操作，无主库或任务树修改；仅在本 tmp 目录写探针与报告。
