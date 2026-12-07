# T384 出售后正常重登验收工具

状态：离线准备，尚无本任务真实执行。只新增本任务工具、unit 和本文；不修改共享生产文件、不提交。真实操作仅由 root 执行。

固定前序是 root 已主验 T379 `docs/evidence/t379-shop-sale-live-01/report.json`，SHA `c5c24499ffd9c9d744815b473dfc8b6f2a2aad1c03f60b04ce3a22a7d7f9d8b9`。其唯一出售已完成，不再发送 9E。

正常入口：登录 → 选 slot1/type0/1707120701 → 完整真实入图 → 普通商店面板显示历史只读出售收据 → 普通背包面板显示 GP275、槽3为空和其余11件 → 正常退出。只允许 login/select/logout 三个 POST；不打开购买/出售服务，不移动、不操作宠物、奖励、重同步、故障或重试。普通面板截图不含登录或其他玩家信息。六宠完整原包、hash、跨entry逐字节差异保留；同entry全部字段及原包严格相同。

跨entry复用 T379 `parsed_assets`。该旧 helper 的 ordinary_public 只接受售前 GP0，T384 严格确认真实 GP275 和固定11槽后，对副本校验输入暂置 GP0，调用原 helper 后恢复 GP275；真实报告不变，金币仍参与比较。T373 仅说明 wire96 非功能资产，不忽略其他解析字段，不宣称720字节全同，不代替 T383 独立 SQL 保存核对。

关闭检查：`--expected-zone-connections 1` 描述上次 close 的 roles 中一条 Zone；同时要求当前 offline transport.zone_connections=0。不使用 fresh-start，也不把历史 zone1 当成当前仍连接。失败保存实际观察和原报告；复用同owner的有界关闭守卫，关闭统一使用正常 logout（即使停在选角），token 只在内存中；已尝试的 close 不重试。旧报告不覆盖，输出目录必须新建。

Root 完成源冻结并主验当前 PID/cwd/loaded 后，当前边界预期参数如下（HEAD、digest 最终由 root 冻结）：

```sh
.venv/bin/python tools/check_shop_sale_reentry.py --print-source-digest
.venv/bin/python tools/check_shop_sale_reentry.py \
  --exclusive-root-lease --allow-passive-reentry \
  --source-commit <ROOT_FROZEN_HEAD> --source-digest <ROOT_FROZEN_DIGEST> \
  --loaded-gateway-commit c5500996fa3e8d2dbda6eb8b9df4f61cd5fe55ad \
  --gateway-owner-pid 72437 --gateway-owner-cwd /Users/jun/Repos/lrmm-web \
  --expected-offline-epoch 46 --expected-close-epoch 45 --expected-zone-connections 1 \
  --output var/t384-shop-sale-reentry-live-01
```

冻结检查要求本工具、unit、本文及前序报告都在同一 HEAD 且字节匹配；loaded runtime 与工具 HEAD 分别记录。执行前仍须 fresh GET，不能仅凭本文使用旧状态。工具不发现/修改进程、不执行 SQL。

离线测试命令：`.venv/bin/python -m unittest discover -s tests/unit -p 'test_shop_sale_reentry_driver.py'`。测试封锁真实 socket、subprocess、urlopen 与运行时文件读取，使用合成传输，不制造实服报告。

离线结果：14 tests 通过（真实网络、进程及运行时文件 IO 均被测试封锁）；实际 T379 after_public 仅改合法 epoch/entity/generation 的正例通过。覆盖同entry原包漂移、跨entry功能差异、历史收据隔离、零服务/资产请求、已尝试退出不重发、异owner拒绝退出、lobby仅正常logout、普通面板入口以及最终报告语义。工具 `--print-source-digest` 已可离线运行；最终摘要须在 root 集成全部三文件后重新冻结。无实服或SQL操作。
