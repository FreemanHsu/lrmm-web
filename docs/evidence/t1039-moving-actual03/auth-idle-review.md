# T1039 首次空复活通知认证过滤复审

结论：最终函数有限范围内无剩余阻断发现。审查主库ignored `var/t1039_root_runner.py` 的 `root_auth_rows`，最终整文件SHA256为 `8b32b0472500e34656b634d3dac5ac9f238f5c25e5eab87f3dcef9ec29949f18`。本次只读主库/实际日志和已有报告，导入脚本仅调用纯函数；没有网络、服务、实服、角色操作，也没有修改主库或归档。

## 实际metadata重放

取 `var/t1039-moving-actual02/report.json` 的login_gateway epoch718、login_roster epoch719、唯一HTTP200 login及本次journal offset。仅在内存处理本次快照event id范围内30个实际事件，没有输出完整原日志、认证token或账号内容。

实际顺序前段为4条被原helper允许的被动服务状态、id5 phase/login、id6 hero_revival、id7首protocol。唯一hero通知是严格 `{eligible:false,death_revision:0,operation:null}`。新过滤只去掉这一条，其余29条交回原 `auth_journal_rows`，再运行原 `auth_boundary`；当前epoch719及selection_id全证明通过。没有伪造或绕过manager结果/原协议计数/phase链/连接关闭/唯一login检查。

归档auth辅助源码SHA仍精确为 `2308a6d4beb4e3229ab90b0686ebad72c27a1d74bef3939085997635c2b76cc1`，未修改。实际02原报告和root已完成的719→720 cancel记录未重写，本次未重新执行任何取消。

## 曾发现并已修正

初版用字典相等匹配空state，Python会允许eligible=0、death_revision=False或0.0混入。三个变体实际纯探针都能通过过滤及原auth证明，已立即反馈root。

root补 `eligible is False`、`type(death_revision) is int`、`operation is None`，保留原精确dict键值比较。因此额外state字段仍拒绝，death_revision必须真正整数0；没有扩大允许事件集合或后续认证链。

## 最终负例与边界

离线脚本 `/private/tmp/t1039-auth-idle-probe.py` 最终运行：实际metadata全证明通过，16个布尔断言均True。覆盖非空operation、eligible=True、death_revision=1、eligible整数0、revision bool/float、额外state字段、错误相邻id、重复通知、login之前、首protocol之后、后epoch、越过snapshot时间；这些全部拒绝。另核只删除唯一hero通知、秘密字段仍由旧helper过滤、归档hash不变。

外层仍限制本次journal offset至2MiB、完整换行、initial/current event范围和当前bridge_ms截止；只允许第一epoch紧邻login且首protocol前唯一空通知。其它hero状态不被忽略，原helper依然会拒绝未审事件。过滤发生在内存，不改变原日志；首次启动的空状态仅被当作无业务通知，不为复活、角色选择、未知世界或额外重试提供授权。

本次未复跑其它封装逻辑、实际选择或施放。下一次执行仍须root的新fresh runtime/lease/精确代码SHA，不继承已released的actual02操作权。
