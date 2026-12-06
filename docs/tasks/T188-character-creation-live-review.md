# T188 · 首次真实创建工具独立有限审查

2026-12-07。结论：在本次静态阅读和离线对抗 mock 范围内，**未发现需阻断 root 首次运行的缺陷**。这不是实际创建验收，也不代替 root 当次独占操作、实际加载源码和新鲜 T167 证据核对。

审查基线由 root 指定为 HEAD `9fcd79a` 加已停写的 T186 文件；本任务未调用 Git 核实 HEAD。独立读取确认 `tests/browser/test_character_creation_live.py` SHA-256 为 `dba2b745e665533d7bfbe4eae39e284fc13f0a50f4e9f4d60cf58e1aaa10180c`，含 root 已补的正常取消最终文案等待。只新增本任务单和 `tests/unit/test_creation_live_review.py`；未修改工具、生产源码、其他测试或 Git。

## 阅读范围

已读 CURRENT、CONTRACTS 的创建约束、T186 任务单、T186 主工具和原 23 项 unit；实际导入链 T175→T158→T142 的模板、请求身份、计数、脱敏、输出路径和关闭 helper；T167 完整工具及其实际 SQL API helper `tools/check_inventory_save.py`；后端创建 request/draft/intent、Manager command、session、journal、唯一 reader 与选择换代；standalone HTTP 接口和 bridge SSE 输出；正常 world-player、LiveConnection 和创建 UI 的提交/断开路径。

只读取仓库源码与归档脱敏 T167 schema 夹具。没有访问 HTTP、18800、Chrome、SQL、SSH、配置、真实 journal、原游戏资源或服务进程。测试中的 socket 和 subprocess 启动被禁止；main 的全部外部边界替换为同步 fake，输出仅写系统临时目录并随测试删除。

## 审查结果

| 项目 | 证据与结论 |
| --- | --- |
| 首次发送前置 | T167 首次读取和临 create 再核时间、same source、同 offline epoch、六表精确 0；T167 无 retry 字段的限制明确，T186 自己首 GET/等待/POST 要求 retry0。临 create 再核 journal 不存在。 |
| 固定目标 | 严格 slot1/name1707120701/type0/head8569/6,5,5,5、当前 epoch/selection_id、UUIDv4 和完整字段集合；slot0 等错误 body 在 route 层拒绝。 |
| 旧角色保护 | 首轮只接受固定 slot0 摘要，保存完整公开02行并逐次比较 canonical JSON hash；覆盖 stats/status/status_time/pets，未只比较名称。新角色出现后仍保留旧行比较。 |
| 单次05与禁区 | POST 预算发送前消费；第二轮 templates/create 禁止，cancel/logout 共享 close 预算；无 select API。发送前/等待中/终态计数拒绝04/06/Zone；唯一 reader 的实际写前 guard 和 journal pending 同步落盘后才写05。 |
| 创建旁证 | 不能只凭 HTTP200/409、state 或 journal 通过；需要实际 EventSource CDP listed、新 selection_id、当前 UI 换代、单次 receive05/新02、匹配 journal。旧 HTTP409 仅在上述旁证成立后接受。 |
| 时序 | 后端05成功→02匹配→旧 selector 清理→新 selection；UI 同身份切换清除旧 operation/createFlight。每次正常 cancel 后等待完整关闭、隐藏面板以及 `disconnectOnline` 最终网络文案，才允许后续登录。 |
| 失败与清理 | 结果未知、拒绝、工具错误、旁证缺失均不再登录。cleanup 在 token GET 前后复核自身 epoch/retry 和当前 selection，变化则不 POST；close 预算已用不重发。offline 仍要求匹配 complete 和 login+manager roles。 |
| journal | 固定只读路径、4096B、逐级 O_NOFOLLOW、普通独立文件、重复 JSON 键拒绝、十二字段和请求身份绑定；第二轮比较 record 与字节 hash，工具无删除/修复路径。 |
| 记录 | 请求只保留固定已验证 body，旧02只保留摘要和 hash；SSE不存原 data，任意异常消息不存；局部截图前检查固定名称，未保存 config/token/原02/03/05/09。 |

没有产出缺陷项，因此没有未修复的缺陷复现。下表是用来尝试推翻门禁的具体负向复现，并非真实服务发现：

| mock 复现 | 结果 |
| --- | --- |
| 草稿已准备完后、create 路由前改变 epoch/retry/旧宠物 resource/占用槽/模板/05计数 | create 发出数0；失败，不开始第二轮；epoch/retry变化时也不取消未知上下文。 |
| 第二次 T167 校验拒绝，或第二次 journal_absent 拒绝 | create 发出数0；失败，不开始第二轮。 |
| UI 实际 body 改 slot0、旧epoch、其他name/head/type | route拒绝；create发出数0，报告不泄露异常名称。 |
| state/HTTP正常，删除 SSE；或 SSE 改旧epoch/旧selection_id/错误request_id/listed=false | create仅1次；失败，不开始第二轮。 |
| 首次 create 已递送后再次请求 | 第二次请求被拒绝；create仅1次，不开始第二轮。 |
| 新SSE/新列表先到，旧HTTP409延迟到UI换代等待期间 | 两轮通过，第一轮 disconnect 最终文案等待发生后才登录第二轮。 |
| 第二轮只读列表正确但 journal hash 改变 | 失败，仍只有1次create，正常关闭自有第二轮。 |
| cleanup token GET期间selection_id变化 | 只GET，不向替代选角POST。 |

## 离线验证

```sh
python3 -B -m unittest discover -s tests/unit -p test_creation_live_review.py -v
python3 -B -m unittest discover -s tests/unit -p test_creation_live_harness.py -v
```

新增12项通过；原T186的23项通过，共35项。新增测试复用T186的基础同步 transport fake，但独立提供攻击状态/时序及失败断言；不把 fake screenshot 字节、fake CDP 消息或 fake HTTP 当真实证据。测试固定工具字节 hash，工具修改后必须重新审查并明确更新基线。

## 有限边界与交付

静态和 mock 不能证明 Chrome 实际事件派发、网络延迟、Manager05兼容性、运行网关已加载对应源码、账户与uid1的运行绑定、真实六表空槽或真实 journal 完成。T167观察不是原子数据库锁，临发送窗口仍依赖 root 单一操作权。旧公开02行保护不覆盖未出现在02中的全部数据库资产；两次 listed 均不证明SQL保存、首入图或初始资产正确。

本次没有需要请求额外权限的操作，也没有运行真实创建。交付完成后停止写入，等待 root 明确后续任务。
