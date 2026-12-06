# T046 装备被动更新离线 Chrome 集成验证

2026-12-06；基线 `fe51664d122b35da3218701ea823dbc9c11d8f5f`，共享工作树包含未提交 T043/UI 等集成修改。本任务完成有限离线验证，待主 agent 验收，未提交。只新增 `tests/browser/test_equipment_browser.py`、本文与忽略目录 `var/equipment-browser/` 证据；没有修改公共源码。

## 验证方式与边界

阅读 T041、T043、world-player/live-connection/gameplay-ui/avatar/effects 源码，以及既有 avatar/core-icons 浏览器测试。初始角色由 `transition-entry-fixture.json` 的历史非认证66经 `map_entry` 解析，装备与背包由 `gameplay-fixture.json` 的历史非认证68经 `inventory_entry` 解析。补充 ready/epoch/clock/latest 等完整合成状态；名字替换为 `OFFLINE 合成回放`，state 标记 offline/synthetic。远端角色及所有 equipment_delta/player_stats 都是合成数据。

实际 Google Chrome headless，1440×1100 视口；测试自行启动静态 HTTP server，绑定 `127.0.0.1` 随机端口，最后关闭自有浏览器与服务。最终通过运行端口为56564。页面经 `worldPreview.live.sync(state, generation)` 建立状态，再逐条调用真实 `LiveConnection.event`；事件继续通过原有 `world-player.liveEvent → GameplayUI.event → avatar/effects`，没有直接调用 reducer 或 select 来替代事件链。

没有连接 EventSource `/api/events`，所以本任务验证的是合成 SSE 事件投影集成，不声称覆盖 EventSource 传输。本地请求路由拒绝所有 `/api/`、非本机 origin 及非GET；最终38个静态请求、API请求0、禁止请求0、JS errors `[]`。未登录、未调用 connect、未访问18800、真实服务器、SQL、SSH、网关或已有进程；未发88/89。运行本地监听与Chrome需要沙箱升级，首次默认沙箱拒绝 bind 后，按工具规则升级运行成功。

## 装备与外观检查

| 实际步骤 | 结果 |
| --- | --- |
| 历史66/68合成snapshot加载 | 15个只读装备div，装备区无button；原始11件显示。avatar key=`type0-hb018-hw024-a9001-w9315-c8569`，164×160，anchor=[82,120]；effect=`es017-rgb565-v1`。 |
| own slot2合成8B reason2，appearance17→0 | 装备槽立即清空，pocket逐字JSON不变，inventory_operation仍None，旧effect清空；武器/铠甲未变，avatar key保持。无85。 |
| own slot2恢复，appearance0→17 | 记录恢复，effect重新选中es017。 |
| own slot1 item9315→未知65534 | 装备格显示新item；current/image清空，状态明确“此角色装备与颜色组合尚未导出”；世界画布显示占位。 |
| own slot1恢复9315 | 原始缓存图像及组合恢复，最终pocket仍与初始一致。 |
| remote `scope=remote,key=3:7,actor=7` 更新/删除 | 只写对应entity的equipment_observed/appearance；own inventory及avatar image/current/effect/revision不变；remoteActors中的Simulation与route引用、player状态序列化均保持，未重建运动对象。 |

## 完整角色属性检查

通过同一 `LiveConnection.event` 发 `player_stats`，14项 `[101..114]` 完整写入，free_points=43981、budget=17、hp=111、max_hp=113。角色生命文字显示111/113。属性事件不推断装备成功，也不伪造背包变化。本任务未将这个事件当speed事件；既有独立speed路径由其它测试覆盖。

## 同epoch选择竞态检查

在真实资源 catalog 临时给已支持组合的atlas加本地查询参数，并删除对应selectionKey的静态缓存。通过own装备事件发起真实Image请求，在Playwright网络路由暂停该请求；随后同epoch46发未知组合且appearance0。等待fallback状态稳定后，对appearance-status安装MutationObserver，再释放旧请求的真实PNG响应。

验证旧图片实际加载完成并进入静态cache，但不能提交到当前选择：current=null、image=false、effect=false；fallback文字不变，迟到状态文字写入次数 **0**。随后恢复catalog并经own事件恢复9315成功。renderer和liveEvent函数均未替换。首次测试错误地使用pack.key清cache，未产生延迟请求；修正为真实selectionKey后通过，这不是产品缺陷。

本浏览器用例补充真实Image与DOM状态提交集成；已有14项avatar选择unit测试的其它排列不在此重复冒称执行。没有发现需要主agent修复的实现缺陷。

## 实际运行与证据

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tests/browser/test_equipment_browser.py
```

最终 exit0、report.status=passed；`git diff --check -- tests/browser/test_equipment_browser.py`通过。源码SHA在运行前后逐一比较一致。

- `var/equipment-browser/report.json`：完整步骤、断言结果、JS errors、请求计数和源SHA。
- `01-baseline.png`、`02-expired-no-return.png`、`03-unknown-fallback.png`、`04-restored.png`：完整页面截图，固定OFFLINE合成回放标记。
- `01-offline-world.png`、`03-offline-fallback-world.png`：世界画布细节；人工查看确认实际装备图/占位切换。
- `01-offline-equipment.png`、`02-offline-equipment.png`：装备区细节；人工查看确认原始物品格与空槽。

裁切细节图不包含页面顶部OFFLINE横幅；其文件名及本报告明确为离线证据。页面原有liveMode HUD中的“真实服务器”和同步文案来自真实UI代码，这些文字不表示实际联网。只能结合完整页面横幅与report解读，不能将裁切图作为实服证据。

## 最终运行指纹与未验范围

```text
web/world-player.js b0c194560a135216f98672e7959f7bf814373fd9c0341adcf71c2f75cb6e3997
web/live-connection.js 05839e9d1f0a608177057172fd333be2a3eccb1124e0ce5ceb8a053661d7f865
web/gameplay-ui.js f784c98c4a7d05b11fe210aeb82e57b99ecc8eb23d7698946cae1ab0d162fd80
web/avatar.js 3ba9f8757e74b383940e47f0c302fcaa80c20e83a079ce0cbcd0974d37140f49
web/effects.js 779d841095a502f4a56b5ebd38e5cfb3482c7eaec6abf02e9b9528da4b6c8771
tests/browser/test_equipment_browser.py f5b758c56f3cd9fc3d8970492d885306a4d9fb093907bc809687473a94bd1fff
tests/fixtures/transition-entry-fixture.json 9b192ebc74e1170fdf9e6636de2db47b38c0617c94200c9655f16c80904ac919
tests/fixtures/gameplay-fixture.json 94d789eb788b79cbea5ba6de00cd8f3bc27fb8b8255f5babdd0403bb85c2217f
```

真实正常穿脱、真实时效删除、经济88/89操作、持久化、业务拒绝、完整远端人物绘制、Windows原客户端对照与同epoch SSE传输重连均不属于本次浏览器证据。该结果只覆盖以上源码指纹；公共源码继续改变需重跑。
