# T789 染色正常页面有限离线验收

状态：测试已编写，待 root 独占运行 Chrome。此任务未运行 Chrome、游戏网关或实服，未提交。

输入为主库 1352c5e 与 root 当前公共接线；只拥有 `tests/browser/test_dye_item_offline.py` 和本文。遵循 CONTRACTS 顶部 T784–T787 契约。复用 `offline_page.run_page` 的正常 index、静态白名单、网络禁用和源码哈希边界，历史输入是 `docs/evidence/t774-area-stun-actual01/report.json` 的 `pre_logout`。当前 epoch、806/807 源、FC、85、回执均显式 synthetic，不能当作实服消耗或保存证据。

覆盖：正常背包选择806同色消费提示、取消零POST；807确认的精确body、提交前不乐观改资产；预览阻塞共享经济操作而允许自身确认；收起未发送预览取消、已提交保持；FC即时权威颜色投影及真实 LRMM_AVATARS 精确键和实际图片加载；FC单证、85清槽但缺回执均不自动成功，完整双证回执确认；迟到HTTP不回退/重发；源变化和发色变化使预览失效；旧epoch/stream/回调及非法channel/颜色不改色；pagehide清理。

头像验证沿 `test_hair_avatar_offline.py` 的 `current === LRMM_AVATARS[key]`、supported/profile、Image.complete/naturalWidth 实际接口，使用 0:9315:9001:8569 与 0:9315:9001:23017 两个已知装备组合键。没有替换 Image、AvatarRenderer 或资源渲染为成功，不以源材料生成证明消费/存档。

root 在缓存及公共文件稳定后执行：

```sh
python3 tests/browser/test_dye_item_offline.py --output var/t789-dye-browser-01
```

需要适用的含 Playwright Python 环境。输出 fresh 目录；报告记录实际源码哈希、每项检查、合成请求、实际头像缓存与截图及清理状态。若运行失败保留原报告，先区分脚本假设和产品问题，不能放宽产品断言。

本任务本地仅做 Python AST 与内嵌 JS 语法检查，不启动 Chrome。未验：真实FC原包解析（由网关任务另验）、实服染色/拒绝/恢复/保存、Windows像素及听测；没有新增完整验收声明。
