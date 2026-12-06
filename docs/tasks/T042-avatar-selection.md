# T042 头像选择异步竞态修复

2026-12-06；基于 HEAD `76104b7` 的共享未提交工作树，仅待主 agent 验收。本任务只修改 `web/avatar.js`、`tests/js/test_avatar.js` 和本文；未提交，未修改 world-player、共享 UI 或 gateway，未联网、访问账号或使用浏览器。

## 修复行为

保持 `select(world, valid)` 接口与精确资源 key `type:equipment[1].item:equipment[3].item:color`。renderer 新增独立 `selectionRevision` 与 `selectionKey`：每次 `clear()` 递增 revision 并清空选择；每次 `select()` 首先调用 clear，因而也递增一次，包含未知组合和 null world。异步选择捕获 revision/key，提交图片或失败 reason 时必须同时符合最新 revision、当前 key 和调用方 `valid()`。未知组合 reason 也受该验证保护。

这使同 epoch、两个 `valid()` 都返回 true 的 A/B 选择，以及同 key 的连续选择，始终以最新选择为准。clear 后旧成功或旧失败均不能写回 current/image/reason；缓存命中也不能跳过调用方有效性检查。

已完成的图片仍作为静态资源缓存，可供后续有效选择复用，包括已经失效的请求完成的图片。缓存维持既有最多四项的插入顺序淘汰策略；仅新 key 在满缓存时淘汰最早项，晚到的同 key 结果替换缓存条目不会误删其他条目。每次 clear 不清空静态缓存。同 key 尚未完成的加载不合并，但各选择独立受 revision/valid 保护；没有新增待完成请求池。

## 离线验证

实际执行 `node tests/js/test_avatar.js`：14 个用例通过。Image stub 由测试显式触发 onload/onerror，不使用网络或真实图片解码，直接断言 current、image、reason 和缓存边界。

- 精确武器/铠甲/color/type 匹配与未知组合占位；保留 164×160 tile、atlas columns、anchor 绘制断言。
- 同 epoch A 慢/B 快，两者 valid 恒 true，旧成功不能覆盖新成功。
- clear 后迟到成功和迟到失败均不复活；未知组合/null world 取消旧加载。
- 旧失败晚于新成功、旧成功晚于新失败时，新选择的 reason 与图像状态保持不变。
- 同 key 连续选择仍有独立 revision；调用方 generation 变化使旧加载失效，完成的静态图片可供新有效代复用。
- 缓存命中仍检查 valid；无效未知组合不写“尚未导出”；缓存命中的新选择能取消旧未完成选择。
- 同 key 跨调用方 generation 不复活旧选择；满缓存中的晚到同 key 不额外淘汰。
- 六张图片乱序完成时缓存始终不超过四项，命中不重载，已淘汰 key 能重新加载。

`node --check web/avatar.js`、`node --check tests/js/test_avatar.js`、指定文件的 `git diff --check` 均通过。本任务未运行整个项目测试套件。

## 交付边界

阅读了 T041 审查及 world-player 的 hydrateLive、liveEvent inventory、phase clear 调用处。renderer 不知道 SSE stream revision 或 LiveConnection generation；调用方必须通过 valid 闭包传入完整生命周期有效性。当前 world-player inventory 闭包只检查 ready/epoch/world，其外部状态文字 then 回调也不由本补丁保护。故本次只证明 renderer 层竞态和调用方提供的 generation 隔离，不宣称同 epoch SSE 重连的端到端接入完成。

未改装备事件、effects、远端玩家、穿脱操作或 appearance 映射；未新增 atlas，不推导资源 key，不声称实服外观/装备集成已验。缓存仍假定 catalog 中同一 key 的 atlas 是静态资源；没有处理运行时更换 catalog 同 key 内容。

## SHA-256

```text
web/avatar.js 3ba9f8757e74b383940e47f0c302fcaa80c20e83a079ce0cbcd0974d37140f49
tests/js/test_avatar.js 0276a94fddc24cf4968374e8d1cbe136f3fc630fcbdbd2b4b851e788d2381393
```

本文自身指纹在交付消息中提供，避免自引用。
