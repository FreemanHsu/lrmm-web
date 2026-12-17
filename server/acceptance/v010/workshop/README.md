# 工坊、图鉴与转手

仅限本工作树和本轮私有回环候选。先按部署手册核对安装归属、健康、无 network.json、独立空库和 SHA256SUMS。使用 lrmm account candidate 新建合成账号，凭据只由私有运行器传入环境，禁用跟踪输出。以下在工作树根运行，install 为绝对安装路径，sha 为已核实的 SHA256SUMS 本身摘要。

```sh
umask 077
mkdir -p var/v010
.venv/bin/python -B server/acceptance/v010/workshop/main.py "$install" "$sha"
```

首次传入 S1_USER_A、S1_PASS_A。默认采集 5 份铁矿，做 230 到 +3。设置 S1_MAXIMUM=yes 则采集 84 份，强化到 +10。新号完成 401，查阅基础卷和任务卷，按 403 指引中转。检查取消无扣费、制作、每次预览和结算、强化失败保级及连败计数。制作、首次强化、+8 至 +10 每次强化和首次 2+85 合成均在提交后丢弃响应，通过查询回执恢复。穿戴后重登，比对实例、图鉴、技巧与资产。只计功能证据。

停写核账，确认零租约，重启并核对摘要后，保留 A、另传新号 S1_USER_B、S1_PASS_B，并把 S1_WORK_REPORT 指向首次输出目录的 report.json。再次执行同一命令。要求 A 持有可交易且未穿装备的野宠。检查绑定合成宠不可选、回售预览取消、双端报价、锁定确认、3 GP、头罩和野宠转移。核对接收方图鉴、双方回执和个体值。所有原始证据存 var/v010/workshop-*，不入库。恢复与重登另见 [核账](../audit/README.md) 和 [投影](../web_audit/README.md)。

独立三人样本在本树 e2e 执行。用 acceptance/s8b 在新的私有 var/s8 子目录生成 accounts.json 后，从工作树根执行以下命令。比对安装包内二进制、1911 和 2035 的四次击杀、队外资格、任务 306 和 307、数据库结算与三份页面投影。不将预置样本算入自然升级。

```sh
.venv/bin/python -B server/acceptance/v010/party.py "$accounts" "$install"
```
