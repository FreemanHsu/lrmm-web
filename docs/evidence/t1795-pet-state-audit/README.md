# T1795 原包与投影离线复核

任务结论见 [T1795](../../tasks/T1795-pet-state-audit.md)。本目录仅有离线证据，无业务执行入口。

- `inputs.json`：29个固定输入的磁盘字节SHA；压缩归档按压缩字节固定，脚本另外核解压raw的历史report SHA。
- `replay.py`：只读8份原报告/原包及当前纯模型，逐包验证110个完整宠投影；重核固定原ELF九个窗口。仅stdout输出，不导入GameClient、standalone或任何网络/SQL工具。
- `result.json`：实际成功输出，保留原行号/正文/派生值、首66前BC、三个所选新67字段比较和静态窗口依据。原报告失败状态不变。
- `check_1003.py` / `1003-save-check.json`：主agent后来提供的新1003本地原包，独立核1001保存。仅复用禁用T1792候选的两个只读证明函数；不运行prepare/execute或180秒时间门，不改变原候选。152行快照前缀/153行capture，完整角色与六宠120B及68/技能/任务/44通过，两个新输入SHA与helper SHA在结果中固定。
- `check_1003_recall.py` / `1003-recall-inputs.json` / `1003-recall-check.json`：1003唯一8C计数、原BC/53/8E/67及生产收据重放、完整资产、1171原行与38远端尾包、1004本地正常close。未捕获原TX正文；不证明召回后保存。首版审计的46双捕获计数遗漏及原失败脚本单独保留，原输入不变。

运行：`python3 -B docs/evidence/t1795-pet-state-audit/replay.py`。仓库源码或输入变动时固定SHA会拒绝；不要改pins迎合新版本。原ELF依赖只读 `var/research-sources/ZoneServer`，SHA在inputs固定；缺失时需报告不可复验，不下载或执行二进制。

此结果不证明完整客户端会话调度、全部存档或当前运行服务器指令；不包含新登录、SQL、服务操作、缓存或故障注入。后续由主agent顺序审查。
