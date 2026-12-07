# T450 正常 I 回避术离线浏览器接线验收

任务树 `codex/t450-evasion-browser`，初始基线 `0a9d267`。仅新增本记录和 `tests/browser/test_self_evasion_offline.py`。复用 T435 正常 index、真实 LiveConnection/dispatcher/UI、独立静态服务及浏览器传输保护模式，没有重新研究协议或重跑22组独立UI边界。没有游戏连接、账号、SQL、18800服务、共享缓存写入或实服进程操作。

## 发现与修复边界

首轮 `var/t450-offline-01` 实际 Chrome 发现：正常治愈术选择只刷新 SkillPanel，回避术按钮未及时变灰。报告保留当时失败位置、截图与完整driver源码。底层共享门禁仍阻止选择；不能以此代替可见门禁验收。

root 修复 `0f53d71d76872ea78cda0d025dfed80b26cd6399` 增加单向选择通知，选择/取消/关闭 I 更新全组门禁，关闭 I 清除未发heal选择；本树经授权 cherry-pick 为 `fc21f77`。这两份提交补丁相同，root主树已包含原提交，后续只需集成本任务新增文件，不重复集成修复。中间 `02` 在已记录问题下暂时只检查底层拒绝，用于继续其余独立验证，不作为完整通过证据。最终 `03` 恢复严格按钮断言并增加关闭 I 释放heal选择检查。

## 最终验证

运行：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tests/browser/test_self_evasion_offline.py --output var/t450-offline-03
```

Chrome `159.0.8154.58`，7.486秒，6组通过。正常页面与33个tracked web源文件逐一匹配上述root修复提交；73个实际静态响应逐个核SHA256，共74项已消费源文件hash（含driver）。全部源hash在结束时不变。浏览器与自有随机端口静态服务均关闭。零page/console错误、零越界网络请求、零guard触发。

- 正常键盘 I / 技能按钮打开，15→8的7MP预览，取消与关闭零POST。
- 回避术预览禁用属性/SP/heal并阻止真实canvas点击移动；属性/SP/heal选择和合成pending移动反向禁用回避术。取消与关闭 I 释放门禁，按钮实际恢复。
- 双击确认只有1个严格body内存POST。MP仅随权威player_stats从80变73；HP未变。MP、99成功、45开始三个观察位逐步投影，缺三证时保持pending；效果开始本身不确认施放。匹配三证收据确认后迟到HTTP错误不能回退，旧治愈成功区始终为空。
- 等待3.2秒仍保持效果生效；只有独立权威skill_effects结束投影改变当前效果文案。收据确认与当前效果独立。
- 新epoch拒绝旧HTTP、旧epoch与旧stream的收据/MP/效果，不回退当前状态。
- 未知结果调用真实LiveConnection只读refresh流程一次，仅1个内存GET，锁住同组操作；新entry仅展示prior_session历史并释放锁，不补确认、不重发。全程共3个合成施放POST，全部HTTP promise已结算。
- 390px窄屏scrollWidth=390，正常确认/取消可见可用。最终6张截图有明确红色 OFFLINE / SYNTHETIC 横幅；已人工检查生效、未知与窄屏截图。

静态服务优先本树，缺失生成资源只读回退 `/Users/jun/Repos/lrmm-web/web`，tracked源缺失不允许回退。不复制配置或凭据，拒绝API、非GET、非本机地址、query、隐藏路径、越界路径与配置类文件名。页面fetch/XHR/WebSocket/sendBeacon/未配置EventSource禁用；只替换LiveConnection传输为内存合成数据，生产状态归约/门禁/绘制仍执行。此保护是本driver浏览器路由与静态服务范围，不宣称OS全局网络审计。

尚未验证真实98写入、真实MP/99/45顺序、实际服务器5秒冷却、自然效果持续时间、断线重登保存及原Windows视觉对比；这些仍属root实服闭环/T449。MP/99/45在本任务指合成公开投影和三观察位，不是解析真实包。没有游戏移动成功或资产保存成功声明。

## 里程碑清理前归档

本树 `var/t450-offline-01/`（原失败证据）、`var/t450-offline-03/`（严格通过证据）必须归档；保留每个目录的report.json、test-source.py和PNG。`02` 是独立诊断，通过状态不代表可见heal按钮验收。为避免遗漏，`var/t450-offline-evidence.tar.gz` 收齐01/02/03及其完整原始文件；根agent应复制归档并核摘要后才能删除此任务worktree。所有必要素材的原始来源与hash在report中，未复制共享大cache。提交后停止写入；确认本提交实际集成及root修复补丁等价、无活跃使用和独有成果后，方可清理任务树/临时分支，不改变main或推送。
