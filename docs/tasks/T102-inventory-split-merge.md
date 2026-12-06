# T102 · 背包拆分与合并静态研究

状态：静态研究已交付，待root审查；没有实现或实服验收。2026-12-07，分派基线c8c645f，研究期间共享HEAD推进到5d49f6197e27df3b9a6d8b9444953b657e0f5860。

独占文件：`docs/research/inventory-split-merge.md`、本任务单、`tools/research_inventory_split_merge.py`。不改公共网关/UI/契约/功能表、缓存或旧项目；不提交git、不访问网关/网络/SQL/console、不操作角色。任务期间主线程仍在等待一次普通购买的用户授权，本任务不触发或绕过该动作。

交付见[研究契约](../research/inventory-split-merge.md)。新增证据包括数量窗口模式0x1a/确认最大取消事件分发、键索引0x2a入口、空初值/源数最大值、客户端自动min(source,capacity)与服务器不截断的区别、满目标正count交换、选项不比较、完整40B拆分复制、stack serial0及保存字段。原UI键名/视觉、时效、当前部署表与真实结果仍保留未知。

建议下一步是固定普通3704拆至空槽并合回兼容堆，单独实现双槽数量确认及既有不重发恢复。不同物品/属性、时效、满堆交换不能顺带开启。serial验证必须按槽位和完整字段，不能要求拆分生成新serial。

离线核验：

```sh
python3 -B tools/research_inventory_split_merge.py
python3 -B tools/research_inventory_split_merge.py --excerpts
python3 -B -c "from pathlib import Path; p=Path('tools/research_inventory_split_merge.py'); compile(p.read_text(),str(p),'exec')"
git diff --check -- docs/research/inventory-split-merge.md docs/tasks/T102-inventory-split-merge.md tools/research_inventory_split_merge.py
```

结果：四源SHA、十机器码锚、3份SCT、数量窗/83分发表、两条未发送合成正文通过；excerpts输出限定函数，内存compile通过。未运行默认测试（无运行时代码修改）；未运行真实浏览器、游戏或数据库测试。原始临时服务端文件需要同SHA副本存在，工具不会下载或恢复它。

研究过程一度将旧客户端 `data/interface/system.dat` 误判为UI布局资源；读取头部后识别为本地登录配置，立即停止，不使用、复制或写入交付文件。最终复验工具只读取明确列举的EXE/ASM/SCT与本仓库cipher table，不读取该文件或任何账户数据表。

## root披露补充
子agent后续明确确认：误读system.dat时，账号标识和密码值进入该子任务工具输出，不仅是格式头。未写入本任务成果文件或报告；root未重读该配置、未复述敏感值，并已向用户披露。后续任务使用明确EXE/ASM/SCT输入白名单、排除interface/system.dat。该事故不构成当前配置、账号权限或任何经济操作的依据。
