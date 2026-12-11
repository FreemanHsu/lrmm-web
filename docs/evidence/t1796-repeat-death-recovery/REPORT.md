# T1796 重复死亡资格与历史复活回执

基线 `63952acbe474511ce24762a0f6834e6ba45981be`（产品来源419512ce）。2026-12-11，仅离线读取冻结状态与代码、运行合成JS测试。未访问HTTP、浏览器、SQL或实服，未控制服务进程、改缓存或提交。原归档保持不变。

## 原失败和原因

`var/daily-loop/owner-death05/state.json` 是 epoch1025、last_event_id5176、角色status1/HP0，`hero_revival.eligible=true`、`death_revision=2`。同时携带 epoch1019 的 confirmed 复活回执，其目标epoch1020，标记 `prior_session:true`。

`gateway/hero_revival_session.py:hero_revival_snapshot` 独立计算当前死亡资格与历史operation；合法旧收据可以与新死亡资格共存。原 `HeroRevivalUI.sync` 接受当前资格、把该收据放入 previousOperation，但 `event(hero_revival)` 遇到任意 prior_session 就整包丢弃。浏览器先前仍为存活/eligible=false时，新死亡事件无法更新资格，按钮继续禁用。

`probe.js` 直接读取原样冻结 snapshot。完整sync测试不修改该snapshot；事件测试构造明确标记为**合成**的此前存活状态（revision1），随后使用原样冻结player和hero_revival内容、合成事件封套复现。它不是现场keydown或SSE投递时序的录制，不对本次F1/药品因果作新判断。

原基线结果：snapshotEnabled=true、eventEnabled=false、revision1、eligible=false、POST0。预期断言失败，exit1；原始输出保留于 `baseline-failure.log`，未覆盖。修复后相同探针：snapshotEnabled=true、eventEnabled=true、revision2、eligible=true；activeOperation=null、flight=null、POST0。该变化只允许用户重新预览，并不表示已复活。

## 最小修复

仅 `web/hero-revival-ui.js` 的 hero_revival事件增加历史分支：

- 仍须通过当前epoch、stream、事件ID、绑定world及不倒退death_revision的既有外层检查。
- 历史收据必须结构合法、terminal、同角色且收据epoch早于当前epoch。
- 有当前flight或operation时拒绝该历史事件，绝不以旧收据确认、释放或覆盖当前请求。
- 无当前请求时更新当前death state和previousOperation；不调用applyOperation，不修改生命/位置、不发请求。
- 新的用户确认继续使用当前epoch与death_revision；preview/current身份门、共享业务门与unknown锁保持原样。

没有修改gateway、LiveConnection、world-player或任何共享文档。没有定时重试、自动发送、假复活或重造死亡。

## 回归与交还

`tests/js/hero-revival-ui.test.js` 保留原21组，新增4组：历史confirmed/unconfirmed随新死亡事件与sync一致；epoch/stream/id/角色/revision/收据形状/世界变化仍拒；历史事件及same-epoch sync不能释放当前unknown flight；历史事件不能覆盖当前confirmed operation。原跨epoch B0交接、重登历史、迟到HTTP、明确拒绝、unknown防重发等检查全部通过。

| 命令 | 退出码 | 输出 |
| --- | ---: | --- |
| `node docs/evidence/t1796-repeat-death-recovery/probe.js --baseline` | 1（预期原缺陷） | baseline-failure.log |
| `node docs/evidence/t1796-repeat-death-recovery/probe.js` | 0 | frozen-probe.log |
| `node tests/js/hero-revival-ui.test.js` | 0，25组 | regressions.log |
| `node --check web/hero-revival-ui.js` | 0 | 无输出 |
| `git diff --check -- web/hero-revival-ui.js tests/js/hero-revival-ui.test.js` | 0 | 无输出 |

默认脚本已有该测试入口，无需改script。所有运行均为离线合成状态/传输；原样冻结探针仅判断按钮状态，零POST。产品和测试文件交还主代理顺序集成，未提交。

源码SHA256：`9390164ce1b85a41f8810d51f8eb4497e63bbd4b06a5b6f146e62cec233aa944`。
测试SHA256：`b8864ee37408db70c6cdbd01d346456ff6cbfa0ecc960ea9f289eafa53a8984b`。
完整证据与输入SHA256见 `manifest.json`。
