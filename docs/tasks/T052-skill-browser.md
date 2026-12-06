# T052 技能只读列表离线 Chrome 验证

2026-12-06；基线 `a40d11ce87f59a89d240f4c61137f8fb931a123e` 加共享工作树未提交技能实现。状态：有限离线验证通过，待主 agent 验收，未提交。只新增 `tests/browser/test_skills_browser.py`、本文和独占 `var/skills-browser/` 证据，没有修改产品源码、资产或其它任务文件。

## 范围与实际执行

已读 CURRENT、CONTRACTS、T045 研究、技能目录和面板、gameplay-ui、live-connection、world-player，以及既有装备浏览器测试和所用 fixture。种子来自审核过的非认证历史数据：transition-entry-fixture 的66由 `map_entry` 解析，gameplay-fixture 的68由 `inventory_entry` 解析，entry-packets 的4A/46由本批 `skill_list` / `skill_points` 解析。得到18项角色技能、可用点90、角色MP915。ready、epoch52、latest等运行包装是合成状态，角色名改为“OFFLINE 技能回放”。

实际 Google Chrome **159.0.8154.58** headless，1440×1100视口；自有静态 HTTP server 绑定 `127.0.0.1` 随机端口，最终成功运行端口58657。`worldPreview.live.sync(state, generation)` 建立状态，所有变更经真实 `LiveConnection.event → world-player.liveEvent → GameplayUI.event → SkillPanel.paint`。未替换 reducer、paint 或状态回调。快照和事件直接注入适配层，因此不是 EventSource 传输验证。

Playwright路由拒绝所有API、非GET及非当前loopback origin，禁用service worker；静态服务器也拒绝API与POST。最终 **静态请求40、API请求0、禁止请求0、页面JS异常0**。没有connect、login、18800访问、SQL、SSH、游戏连接、施放、学习、资产操作、网关重启或停止未知服务。自有Chrome和静态server均在finally关闭。

首次默认沙箱拒绝loopback bind，经工具权限升级后可运行。首个Chrome尝试因测试wait表达式返回class而被Playwright当函数调用失败；改为布尔表达式后全套通过。这是测试脚本问题，未发现产品缺陷。

## 检查结果

| 检查 | 已观察结果 |
| --- | --- |
| 历史状态与只读内容 | 18条summary逐一核对原名、等级、已投入SP；18条说明与独立写入测试的原文字串一致；90点和MP915显示正确；面板内没有button/input操作控件。 |
| I与按钮 | 真实Chrome键盘I与技能按钮均可打开、关闭，aria-expanded随打开同步。 |
| 焦点与按键保护 | input、textarea、select、contenteditable上实际键盘I不切换；Ctrl/Meta/Alt+i和无关x不切换；合成repeat/isComposing键盘事件不切换。未宣称Shift+i被禁用，大小写I仍可作为入口。 |
| 权威MP与点数 | vitals actor_kind3/index11/value432经真实事件链同步到world.stats及可见MP；skills_state把可用点独立更新到17。 |
| epoch/stream隔离 | epoch51和53技能事件、旧generation事件、旧generation sync、valid=false（过期stream revision守卫）均不改变整个world或技能区文字；当前epoch仍52。 |
| 0级与目录缺失 | 合成6/level0/投入70及31/level0/投入65535保留，目录故意缺31时显示“技能31”与明确说明回退；不是施放可用性判断。 |
| 原文字面安全 | 仅测试中替换全局目录副本，6号名字含img/onerror，说明含script、@、@@、&；DOM文字逐字一致，实际img/script节点0，脚本标记未出现。生产目录与UI源码未变。 |
| 不完整状态 | skills_state complete=false即使仍带历史18行也清空列表/可用点；sync中skills_snapshot_complete=false也不残留。 |
| 完整零技能 | complete=true、skills=[]、点0明确显示“服务器已确认当前没有角色技能”和可用点0，与等待同步区分。随后正常完整事件恢复18行。 |
| 断线清空 | connection closed经真实链清空gameplay.world、列表、点数、MP，ready=false；后续同epoch技能事件无法重填。 |

目录缺失用例删去副本中的合法ID31，故不需要构造生产codec拒绝的越界ID。文本与缺失目录用例是明确的合成鲁棒性输入，绝非服务器实际技能原文。

## 复跑与证据

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tests/browser/test_skills_browser.py
```

最终exit0，report.status=passed；运行前后所有源SHA相同。`git diff --check -- tests/browser/test_skills_browser.py`无错误。

- `var/skills-browser/report.json`：提交、完整源SHA、Chrome版本、事件步骤、18项基线、隔离断言、请求及错误计数。
- `01-offline-baseline.png`、`01-offline-skills.png`：完整页面和展开18条说明的技能区。
- `02-offline-literal-fallback.png`、`02-offline-literal-panel.png`：字面markup、0级及缺目录说明回退。
- `03-offline-incomplete.png`：原有18条失效后清空。
- `04-offline-disconnected.png`：断线后的列表/点数/MP清空。

已人工查看两个技能区截图，18条原名/说明与字面markup/回退可见。完整页面固定橙色OFFLINE横幅；裁切区可能不带横幅，文件名及本报告明确其离线性质。产品原有HUD的“服务器”等文字不意味着实际联网，不能拿截图宣称实服验收。

关键源SHA256：

```text
web/index.html 72f48caa33991e829c6347c69a4f56a1ad7f0607718d4245354f2ce405fe972f
web/world-player.js b0c194560a135216f98672e7959f7bf814373fd9c0341adcf71c2f75cb6e3997
web/live-connection.js d264c571792abfd3a11d5866763289c1b2c1100bfca7f91699a60eac85f48396
web/gameplay-ui.js 5129ba3fbd5ea975f838190ead29d79986a80402adb93415698b9a07d5e927e8
web/skill-ui.js 2da08315f413a1019dab70e2da54bd3100b689bcc52c9cb4afbae6d0dded5396
web/skill-catalog.js 3c2e7299ea3e16733b3b944544c0e9f700f269595b7205b507edc1b4e593d99d
gateway/skills.py c5f01b4480c3c4b9a7cad0ae8605f318c5ea268ac06a6bc7712bb34ef5ca7955
tests/browser/test_skills_browser.py c8d39ccae2c1d060daf1ecf13818f4d080d8794189ed60201b844187a7edc4d6
```

未验证真实被动入图4A/46、EventSource网络传输和重连时序、施放/学习/升级、宠物技能、快捷栏、持久化或Windows原客户端视觉对照。技能范围只读；不能将本任务结论推广为完整技能或完整客户端完成。公共源文件改变后需重跑。
