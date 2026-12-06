# T005 协议模块交付

状态：待验收。2026-12-06；基线 `b7480d04103461ed7b73508bd98a40ea9f8d67c4`；分支 `codex/t005-inventory`；独立工作树 `/Users/jun/.codex/worktrees/t005-inventory/lrmm-web`。

仅修改归属的三个文件：`gateway/inventory_ops.py`、`tests/unit/test_inventory_ops.py`、本记录。依据主仓库 T003 研究与 T005 公共接口完成，未改网关集成、网页、原项目、配置或缓存。

`move_request(source, target, count)` 严格验证整数、范围和不同槽位，构造 `83 00 source target countLE16` 正文。`InventoryMove` 深拷贝源物品；`observe` 使用现有解析器的字符串槽位键，在源和目标都收到更新或收到全量时，按六个稳定字段判断 confirmed/rejected/conflict；duration与slot不作物品身份比较。未收齐相关槽返回None。`public()` 深拷贝公开数据，无内部引用泄露。

调用方必须先应用权威更新再调用observe；只有完整堆移往预先确认空槽属于本契约。请求流水号是本地编号，服务器未回传事务ID，结果是所观察状态。模块不会发送、重试、改变pocket或判断会话；epoch、revision、源目标前置检查、单请求锁、超时与恢复仍由主agent集成层负责。

已执行：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_inventory_ops.py -v
git diff --check
```

结果：10项测试全部通过，diff检查无错误。测试覆盖1/256/65535数量的精确字节、槽/数量全部边界与拒绝隐式转换、两个真实格式0x85的正反顺序、重复源/其他槽更新不确认、0x68全量成功与未改变、六个稳定字段各自不符、双槽未改变、双槽重复资产/缺失/错物品冲突、时效减少、深拷贝与不改世界。

全部为合成数据及现有纯解析器的离线测试。未登录、未调用本地或远端游戏服务、未移动或消耗资产；未声称现服、持久化或故障恢复通过。主agent独立审查后顺序cherry-pick，再完成集成及实服验收。
