# T363 — 共享清理helper的大配置响应上限

2026-12-07，主库HEAD观察值`a7c26223988a0f956d74dc1bd95661d7f429cbc9`。仅修改`tests/browser/test_starter_reward_live.py`的`cleanup_owned`配置响应读取上限，新增`tests/unit/test_cleanup_large_config.py`与本文；未提交、未访问网络/18800/凭据/SQL/console/进程/共享缓存。root提供的实际失败与后续独占关闭为任务背景，本任务没有进行真实关闭或再消费。

## 问题与修复

`gateway/bridge.py:111`的GET `/api/config`返回`{'token':self.token, **self.state()}`，不是只有token的小对象。地图碰撞公共投影进入state后，合法config可超过旧65536字节限制。只读历史脱敏`docs/evidence/t354-scroll-live-and-recovery/close.json`的before_state，其含world.map_collision；按`json.dumps(...,ensure_ascii=False).encode()`重新序列化为290669字节。此数字只是已保存公共状态的序列化长度，不声称是实际HTTP Content-Length或完整原始config长度，也没有读取/输出真实token。

本次把`cleanup_owned`改为读取`4*1024*1024+1`字节、拒绝长度大于`4*1024*1024`，与既有state读取上限一致。保留多读一个字节的超限探测；超限仍在JSON解析/预算消费/POST之前失败。token只在函数内用于认证头，不增加日志、报告、原config落盘或stdout输出。

其余行为未改：第一次读取的当前owner/epoch/Zone身份、config响应地址/status、token类型、config后再次读取状态并重验归属、waiting selection身份、共享一次close预算、转发前扣预算、未知投递不重发、最终完整close证明。无需复制helper；已通知T359继续复用，T359自身的固定角色type/map包装由其作者维护。

## 针对离线验证

新增测试复用`test_starter_reward_cross_zone_close`的online/closed、Opener认证及未知投递语义，只替换config响应字节和记录有界read长度；禁止真实socket、urlopen/build_opener、subprocess和runtime读取。没有把helper返回值mock成成功。

- 合法公共state含256×256碰撞flags的base64、总响应超过64KiB，正确认证且只logout一次，最终完整close通过；再次清理已关闭状态零额外GET/POST，报告字段不含合成token。
- 4MiB−1、4MiB合法JSON成功；4MiB+1及更大响应拒绝，只有一次`read(4MiB+1)`，零POST、零close预算消费、零请求记录。
- 被截断JSON拒绝且不消费预算；config读取后的epoch/retry/Zone/角色替换均零POST；期间已正常关闭只验证，不再POST。
- 大config后关闭投递不明仍只尝试一次；再次调用也不能发第二POST。

实际运行：新增5项/0.043秒通过；既有`test_starter_reward_cross_zone_close.CloseTests`13项/0.002秒通过。未运行该文件的RuntimeCloseTests或全套，也未做实服关闭验收。命令均设置`PYTHONDONTWRITEBYTECODE=1`：

```sh
python3 -m unittest discover -s tests/unit -p test_cleanup_large_config.py -v
PYTHONPATH=tests/unit python3 -m unittest test_starter_reward_cross_zone_close.CloseTests -v
```

## 其它同类上限调查

只搜索/阅读tests/browser及现有close工具。仍发现`tests/browser/test_pet_pocket_swap_reentry_live.py:386–387`的retry-lobby专用清理保留`read(65537)`/`<=65536`。该分支不是本次共享`reward.cleanup_owned`，本任务未修改，后续若复用它处理大公共配置需单独修正并保留其retry链归属语义；不应为验证而重跑已完成交换/取消。其余出现的65536包括地图flags尺寸，`test_pet_pocket_swap_live.py`的64KiB限制为move响应，不能误作config限制一并放宽。此调查不声称对所有历史工具作通用HTTP或安全审计。

## 交付字节

| 文件 | SHA256 |
|---|---|
| tests/browser/test_starter_reward_live.py | 697e72aa0f9bae7b5e8c582d713f0e3bfd1d15d4cb09db324349bd067ff59710 |
| tests/unit/test_cleanup_large_config.py | 095381e74c55b876c9502adfce9529111614e070afed51b305a27b48fb3be378 |

工具修复已就绪，交root审查集成。真实T354消费、refresh异常、root恢复关闭以及后续T359结果须各按其真实报告记录；本文不改写历史failed结果，也不据此重试任何卷轴操作。
