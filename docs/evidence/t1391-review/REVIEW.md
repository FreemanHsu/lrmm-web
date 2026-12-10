# T1391：807 所选保存外壳有限复审

结论：修正导入顺序后，本次有限静态与纯函数检查未发现剩余阻断。此结论不是 SQL 执行、现场通过或保存已核；最终 pins 尚未生成，本审查未核其最终内容。

## 原发现与最小修正

初稿在核 actual 报告完整 source_sha256 前动态加载 T1387 外壳，且 required pins 未显式要求该外壳。现 `var/t1390_selected_save.py:17–21` 显式加入该源，并先读取已 pin 的实际报告、核全部源 SHA，再动态加载；后面的全源复核保留。差分仅这两处。原稿保留为 `wrapper-before-import-order.py`，现稿只读快照为 `wrapper-reviewed.py`，具体差分在 `import-order.diff`。

## 已核范围

- 固定查询为 T1382 模板仅将真实 source slot 填成字面量 13；精确自有 id 1 / hero_order 2 / type 0 / BINARY name 1707120702，1×22 列、LIMIT 2 拒多行。完整 8326 八字段、其地址/全角色数量、807 全角色数量为零及袋 13 无任何残留均受保护，不读取账户表或 serial。
- 期望从真实 fresh 855 与 root_final807 856 核出：GP 7982724 不变、颜色 8569→23017、807 袋 13 清空、8326 袋 0 完整八字段不变。固定 expected/expected-rows 与纯 matcher 一致；缺行、多行、截断、bool 和关键字段变异均拒绝。
- 实际报告 passed、无 errors/failure、正常关闭；root audit、独审 audit、lease released 与 report/raw/archive SHA 绑定一致。独立核了当前全部 585 个执行源 SHA；未重复逐原包和 tar member 的完整实际独审，该部分仍以 T1389 已绑定证据为前件。
- `main:50–53` 的前后来源集合包含 pins 文件本身；--check 在凭据及查询前返回。仅一个 run_fixed_query 调用，allowed_queries 为单元素当前固定 query，无重试，租约 max console 1 / retries 0。凭据只在实际唯一查询前加载；本审查没有读取凭据。
- `main:45–49,68–74` 核 offline 857、完整 close 856 与真实末态；完整结果须匹配、console 正常退出、来源/证据稳定且现场前后核同。匹配失败但清理与全部稳定门成立时可释放操作权，不能标 complete；任一清理或稳定门失败则不释放。
- 原 transport 的正常查询路径先退出 console 再解析；异常情况下复用原 socket cleanup。未知超时不保证正常 console 退出，外壳不因仅 socket 关闭而声称 complete/released。

## 有限验证与界限

`check.py` 只做 AST/源码文本及纯 matcher 检查；`check-01.log` 六组全部通过。原修正前缺口及源码快照保留。没有 import 外壳、运行 main/--check/attest、SQL、网络、浏览器、游戏、服务或凭据读取。最终 pins 内容及 root 之后的现场 --check/唯一 SELECT 不在亲验范围。

冻结外壳 SHA256：`5378d35a6f37b09a805164cee39ede3871f5a27edfead67ae76d16e8871ba328`。
固定 query 正文 SHA256：`8d5c349b128363fe318839737e76c77ea42f5b48eb7f28d8bd658af8cbfe9c34`。
