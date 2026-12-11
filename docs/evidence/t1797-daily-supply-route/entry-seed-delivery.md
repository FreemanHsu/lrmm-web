# T1797 主人入图 seed 有限修复

主代理提供冻结 `var/daily-loop/entry03/state.json`，本 agent 只读离线文件；没有连接在线1009、HTTP、浏览器、进程或数据库操作。本轮仅修改已授权 `web/daily-route.js`、`tests/js/test_daily_route.js`，追加本目录记录，无提交。

冻结源 SHA256：`808907cf584db7112b51b861bdde3d7cdac0da5c32ece973707e53794422a984`。该记录为023、epoch1009、entry_generation4，主人 slot0/generation0、C=T=(214,120)、position_valid=true，**没有 motion_revision 键**。当前 owner eligibility 为 kind=entry、generation1、confirmed=false、target=null、motion_revision=null。原产品 hydrate/track 使用 `??0` 作为比较起点；daily-route 原 `integer(m.motion_revision)` 将真实入图 seed 拒绝为 unavailable。

修复只允许上述有证类别：主人 slot0/generation0、hydrate actor.motionRevision=0、当前本地格等于报告C、position_valid=true且无需resync、C=T、当前 owner entry proof 的 epoch/entry 与碰撞上下文一致，proof未confirmed且target/revision为null。**只有原 motion_revision 为 undefined 才取得内部比较基线0**。不写原 motion 或 raw packet，不把 null、负数、非整数、一般移动缺revision、宠物缺revision等纳入例外。

现有 context 仍绑定原始 motion JSON及对象；入图后即使将缺失值变为显式0（比较基线相同），旧 checked 也会失效。后续真实运动需重新读新上下文并沿既有严格revision检查。门、native路径、严格下降、已知003→006 no-route行为没有改动。

测试先复现原 seed 用例 unavailable（`entry-seed-before-test.log`），再使用显式离线参数：

```
DAILY_ROUTE_ENTRY_FIXTURE=var/daily-loop/entry03/state.json node tests/js/test_daily_route.js
```

测试按真实 hydrate 规则构造 Simulation/actor，并用冻结实际 collision经 MapCollision.decode 校验、冻结latest/world/pet roster构造frame；没有伪造revision或修改冻结源。新计划及发前valid均通过，下一段为206,124，用时约88ms，原motion仍无revision键。测试中的计划只是离线候选，不是向1009发送或已运动的证明。

15个入图反例、缺失→显式0原记录漂移，以及原六边首段、20类漂移、错误门/native失败、严格下降和003→006停止点回归全部通过，见 `entry-seed-after-test.log`。默认测试无需冻结var文件；可选参数只接受本地文件路径，不作网络读取。

最终产品/测试与本次报告SHA见 `entry-seed-delivery-pins.json`。保留之前交付与完整模拟报告，不把原失败覆盖为已通过；等待主代理正常页面实际验收。
