# T357 — 单张8115正常UI工具只读审查

2026-12-07。基线 `60693f5b7ae298b5ba7170d01f8ecdd17bde1dce`；仅新增本文，不修改生产或测试、不提交。已读CURRENT、CONTRACTS末尾T348–351、T348、T354、T355，并沿T354复用的T266及既有请求/关闭helpers核对。没有访问实服、18800、网络、SQL、console、凭据、进程或共享缓存；没有消费8115或执行召唤。**最终结论：唯一P2已修复并独立复核，所列最终SHA未见剩余阻断；仅工具离线审查通过。**

## 初审发现：P2 关闭前丢失异常投递的最终公开观测

初审工具SHA256 `fb96f9fdd6f0556d57c758091f04d1a815020114198c03d4ed49655bcb5736d6`，harness SHA256 `bf3091a724a4a3d6919279c5c9aeb09ce4bd60455d2ae860d2b52e766c46f4fa`。

`test_pet_revive_scroll_live.py` 初审行494–505在normal抛异常后直接cleanup；行363–387的cleanup读取当前状态但没有保存公开资产及operation。若唯一C3已被服务器处理，而`click/expect_response`超时或HTTP失败，执行尚未进入后续`wait/inspect`，报告会只保留guard发送前的count10/operation=None。随后正常logout清除当前world，丢失已经可以读取到的count9/confirmed、A4单半或冲突结果。报告虽正确failed且没有重发，仍不满足重要资产异常闭环所需的最后观测。

最小离线复现只复用现有harness的FakeOpener及禁止真实IO补丁：`run.normal`先让`case.route(run)`通过真实guard，再把FakeOpener.state改为`revived()`，随即抛`OSError`模拟响应丢失。`execute()`得到exit1/ended_offlineTrue；唯一清理POST为logout；报告stored_count10、stored_operationNone、没有after_public。没有运行真实browser/网络，也没有增加测试文件或重跑全套。

建议：将限定同epoch/retry/固定角色的公开观测保存提取为独立方法，在cleanup关闭前保存它读取到的状态，不能依赖ready或成功审计；保留失败状态，不能因此重发或接管替代连接。已有未知恢复测试在模拟normal内主动调用inspect，未覆盖响应失败直接进入cleanup的分支。初审P2已通知root，修复复核见下方后续记录。

## P2修复独立复核

T354作者提取`capture_owned_observation`，由inspect及cleanup首次GET后调用。保存前要求self.owned、同epoch/retry0、map057和固定name/type；不要求ready，不把记录动作当成成功验收。cleanup随后仍沿原归属验证及一次close预算。

本审查独立运行两个新增针对测试：`test_ui_failure_after_c3_preserves_cleanup_first_get_confirmed_or_partial`和`test_cleanup_first_get_does_not_record_or_close_replacement_owner`，2项/0.032秒通过。覆盖confirmed/count9及readyfalse/A4-only/count10，另覆盖epoch/retry/name/type/map替换均不记录、不关闭；测试屏蔽真实IO。另重新执行上面的原始最小复现：现在保留count9/confirmed，execute仍exit1/failed，ended_offlineTrue，只有一次logout，无第二C3。没有重复全套测试；T354作者报告17项通过不冒充本审查运行。

停写后读取的最终SHA256：

| 文件 | SHA256 |
|---|---|
| tests/browser/test_pet_revive_scroll_live.py | c50a7139a6de982488b41a9a6fa6b24702188ceea291f4e67ac813a1144c2a32 |
| tests/unit/test_pet_revive_scroll_live_harness.py | ef645e90beea7d25cea9ddfd237302f445deb37671224e916e61a891f42bebf0 |
| docs/tasks/T354-revive-scroll-live.md | dc2ba83af91c2df978d8b9fec1e0d701d18bf7e184da2a4868683526f15b9f5c |

上述P2关闭。无法读到最终GET、归属已变或world已清空时仍不能补造资产证据；工具保持failed/root后续判断，不重试消费。

## 其余审查结果与边界

- HTTP精确回环地址/路径、阶段和body白名单；scroll仅七字段、item槽2普通8115×10、目标口袋槽1当前完整208/lv16/variant1、gold0。完整前像以实际120B origin重新投影；真实T345固定报告SHA `85abec118c7f112f9f26ec895486d8d9456ecfbdf4ca3a7477d47f245a5a1062`的槽3=208/lv16、槽19=341/lv38已有回归。
- `Budget.claim`在转发前扣一次预算，logout/cancel共享close；重复或未知投递不重发。正常UI预览/取消先证零POST；一C3后仅允许一次reload和正常退出，不含9F、召唤、移动、SQL或重登。
- 全公开资产精确比较，只接受目标真实origin派生A4结果和源count10→9；partial仅原像、A4单半或完整预期，不接受先85减量。confirmed要求唯一完整receipt及C3/A4/85各一，刷新再次核资产、receipt和三计数不增加。
- 源树/当前HEAD/工具提交blobs和实际静态响应bytes均有冻结校验；loaded gateway证明明确为root独立进程来源背书。工具内Git核对不被冒充进程加载证明。
- 清理不登录或重连；限定当前epoch/retry、角色和zone连接数，归属变化拒绝接管；不明close预算已耗后不再次POST，报告root_action_required。凭据只经既有helper内存获取，错误报告保留类型/代码/源码行，不写原异常文本、HTTP头、token或任意URL。截图只含自有卷轴面板。

本审查不是实服验收、消费授权、原始网络顺序抓包、持久化/重登或Windows对照。计数不独立证明顺序，A4→85顺序依赖冻结T349/T351观察器。T355所述召唤等级差仍是后续独立条件；本工具成功复活也不能承诺可召唤。保留用户资产保护与真实操作仅root边界，不重启已完成区域/奖励/交换/报价验证。
