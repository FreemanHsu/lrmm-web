# I60 · 双人真实组队邀请过期

002 的 60 秒是 [交易邀请](../party/main.py#L546)。018 核组队拒绝、名册过期与撤权。旧 S7-B 的 [重复接受](../../s7b/browser.py#L168) 换号重放已消费的邀请。这里单独验 /api/party 的 60 秒邀请期限，不替代独立的 120 秒离线席位。

主会话仅在 Windows 入口关闭、winpc2 恢复本机回环、无 network.json、无其他活跃租约时执行。沿用 lab.Installation 校验包、程序、集群和内容。首次用专属空号组，失败另用下一编号，不能复用已登录角色。

```sh
python3 -B -m unittest server.acceptance.client11.partyexpiry.test_partyexpiry
.venv/bin/python -B -m server.acceptance.client11.lab winpc2 partyexpiry1 2
.venv/bin/python -B -m server.acceptance.client11.partyexpiry.main winpc2 partyexpiry1
```

1. A、B 两个普通 Chrome 上下文在 057 各自建角。A 建队，邀请 B 后撤回，再发一份由 B 拒绝。每轮对照普通名册轮询、按钮、邀请号及双方截止时间，B 无成员及队频权限。
2. 第三份邀请按服务给出的到期时间自然等待。约提前 4.7 秒点击接受，只暂存本次浏览器真实请求，约晚 850 毫秒原样放行。核接收前后正文、请求号、409 PARTY_INVITE、committed=false、页面邀请失效提示。墙钟和单调时钟都要跨过真实 60 秒。请求持有时间须小于 12 秒。没有伪造时间、直接请求或失败后重发。
3. A 名册仍仅本人、版本不变，B 无席位、队伍历史、队频权限及残留邀请。两端刷新、下线后在 120 秒保位内分别换新上下文重登。A 仍保留原队，B 继续无权。第四份全新邀请正常接受，两端名册、队频一致，再依次退队下线。比对角色资产、GP、银行、租约、11 次唯一队伍命令与四次登录退出。
4. 只验客户端实际开放的邀请方向。主动申请延期另列，不含断线保位自然超时、交易邀请、队频消息送达和组队收益。私有目录中 run.json、events.jsonl、截图、expired.json 为分步证据。必须正常退出且 result.json 完整才签全过程。失败保留原现场，核原号及名册，禁止重复接受来猜测结果。
