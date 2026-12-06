# T062 自疗实际控件离线 Chrome 验证

2026-12-07；基线 `0f9a1c67190888d0db7cca85e5e14377f1a53574` 加主 agent 未提交的自疗 UI 集成。有限子任务已交付，待主审，未提交。仅新增 `tests/browser/test_selfheal_browser.py` 与本任务单；未修改产品。

## 环境与隔离

Chrome `159.0.8154.58`，Playwright，随机 loopback 静态端口（最终运行 `127.0.0.1:60762`），输出 `var/selfheal-browser/`。沙箱禁止 bind，按工具升级权限后运行。静态服务器仅提供 web 文件，拒绝所有 API；浏览器只允许同一静态 origin 的 GET，另外唯一允许的自疗 POST 由 Playwright 截获并合成回复，不转发。其它 API、非本地请求及其它方法全部阻断。服务工作线程随测试结束关闭。

历史非认证 66/68/4A/46 经现有解析器生成 synthetic ready snapshot，真实 `LiveConnection.sync → world-player → GameplayUI → SkillPanel` 投影。种子为 HP 39543/39543、MP 915、技能6/lv5、18项技能、90SP。战斗目标和地面药水是明确合成的 UI 门禁夹具。事件通过真实 `live.event` 进入页面，未替换产品 fetch/post/event/reducer；HTTP 使用浏览器真实 fetch 但仅在本地 route 合成 pending/confirmed。

未登录、未访问18800、未启用 EventSource、未连接游戏或 SQL、未重启网关、未变更角色或资源资产。845 MP 是注入值，不是已测实服消耗；confirmed 文案也是合成终态投影，不构成真实98施放或99结果证据。

## 已验证

1. 实际 I 键只切换技能面板；选择／取消按钮均不发请求。满 HP 选择明确显示仍消耗70 MP；取消后施放禁用。
2. 实际鼠标双击施放仅得到一个 POST；固定 body 只有 `epoch/request_id/expected`，expected 精确 `{skill:6,level:5}`；四次显式请求各有不同 UUID。
3. 施放前先实际选择历史背包3704与空槽、合成怪物和掉落，证明攻击／药水／移动／拾取按钮原本可用。pending 后它们、停止攻击、取消背包选择、技能选择／施放／取消及80个背包格均禁用；HTTP pending 返回、`busy=false` 后仍禁用。
4. HP-only、MP-only、HP+MP 合成 vitals 都不自行宣称施放成功。matching synthetic confirmed 才显示确认；随后迟到 HTTP pending 不覆盖终态。
5. synthetic rejected/raw_result4 明确显示“服务器拒绝施放”及“共享冷却未结束”。
6. pending 时 connection closed 清 world、选择和状态；迟到 HTTP confirmed 不恢复页面；新 epoch 恢复后旧事件被丢弃，不自动重发。
7. 旧请求尚未返回即用新 world/epoch live.sync；旧 HTTP confirmed 不写入新页面，MP保持915、operation为空、选择清空。
8. MP69 和 HP0 均禁止选择和施放，无额外请求。

静态审阅时发现背包格缺少 skill pending 门禁，已通知主 agent；主在其产品文件中修复，本测试以修复后的稳定 SHA 实测80格禁用。T060负责更深的状态排列；本任务主要验证实际 DOM 输入、fetch 与事件链。

## 结果与复现

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tests/browser/test_selfheal_browser.py
```

最终 `var/selfheal-browser/report.json`：`passed`；4个 intercepted self-heal 请求，0个 allowed network API，静态服务器收到 API 0，阻断请求尝试0，JavaScript 异常0，静态 GET 40。全部所列源码、种子和测试脚本运行前后 SHA256 一致（`source_stable=true`），完整 SHA 与请求体保存在报告。第一次仅沙箱 bind 失败，后续两次获准 Chrome 运行通过；最终运行包括背包格与此前可用拾取按钮的增强断言。

截图为 `01-full-hp-selected.png`、`02-pending-partial-hp.png`、`02-pending-full-page.png`、`03-confirmed-before-http-pending.png`、`04-rejected-result4.png`、`05-disconnected-cleared.png`、`06-insufficient-mp.png`、`07-zero-hp.png`；带 SYNTHETIC/OFFLINE 标记。已查看确认及拒绝截图，状态文案、915→合成845 MP和按钮可读，无产品 JS 异常。

边界：未验证真实 HTTP 网关处理、EventSource 传输、真实施放／扣MP／冷却／持久化，也没有据数值变化推断因果。未扩大到其它技能、学习升级、快捷栏、Windows对照或全部异步排列。

主验追加：主读审代码与截图后，修复施放后仍保留“已选择/点击施放”的过时提示，仅换成消费及不可撤销说明；44组Node与完整本离线Chrome由主再次跑过，最终证据以归档t062-selfheal-browser.json源SHA为准。
