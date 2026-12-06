# T016 真实浏览器SSE断流与清理
主agent离线验收，测试服未连接。基线790c3f9 + 工作树（文件SHA见报告）。

`tests/browser/test_event_stream_browser.py`在独立127.0.0.1临时端口提供真实HTTP/SSE，用Chrome创建真实EventSource。单生产者回合同步发513事件溢出512队列；再注入一次/api/state网络失败。要求重新取快照watermark513、ready恢复、无游戏意图、无JS异常；退出页面仅保留当前订阅，最终全清。

首次直接断言监听者为1失败；等待15秒仍失败，确认不是断言太早，而是旧HTTP消费者依赖TCP心跳写入才能感知浏览器已关闭。增加GET读端EOF监视，立即移除listener并投递结束哨兵；finally取消监视任务。新增独立单元测试区分EOF与overflow，不让EOF掩盖溢出分支。

修复后真实Chrome通过：snapshots[0,513]、online→reconnecting→reconnecting→online、最后id513、仅1活动订阅、0游戏意图、0JS异常。证据`docs/evidence/t016-event-stream-browser.json`。这是浏览器传输验收，不是实服断线、长时、多浏览器或经济结果验收。
