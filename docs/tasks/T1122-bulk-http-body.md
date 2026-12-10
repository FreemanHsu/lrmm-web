# T1122 · 全体复活有限 HTTP 请求体

## 范围与原失败

基线 `fff00b28`，独占 `gateway/bridge.py`、`tests/unit/test_bulk_revive_http.py`、本task与 `var/t1122`。不改主库/T1114树、公共API字段验证、捕获、认证/恢复、业务预算或网关/游戏服务。测试仅内存 asyncio.StreamReader/Writer 调用真实 Bridge.http，无端口、HTTP网络或真实会话。

actual02 原 PAY 有20槽 expected_pockets，其中6个完整源，紧凑 UTF-8 body 为 **7468 bytes**。旧统一 `0<n<4096` 在 readexactly/api_post 之前抛错并被外层捕获而关闭连接；不是原C7拒绝或未见ACK。原报告failed/TimeoutError保留，root证明该次无C7/BE/A4且正常offline782；本补丁不将旧失败转成功。测试夹具只读抽取该次PAY body，没有登录体、token、凭据；测试独占假token。原报告及body SHA记录于 `var/t1122/proof.json`。

## 最小实现

只对解析后的精确 `/api/pets/revive/all` 路径允许 **1..65536 bytes（含边界）**。原 Host/token/Origin 校验仍在长度检查之前。该接口超过65536立即返回413 JSON错误并正常关闭，不读body、不进入api_post；不分配相应大body。零/负/非法长度沿原拒绝路径。其它endpoint，包括尾斜杠不同路径，仍为1..4095 bytes；4096仍原拒绝行为。

合法长度继续完整 readexactly/JSON解析和原 api_post；未删expected_pockets/quotes/service/UUID任何字段，也未缩减120B原文。原API ValueError/KeyError/TypeError仍409，业务是否合法完全由原完整API验证决定。65536是HTTP传输界限，不是额外游戏预算或大批操作授权。

## 有限验证与交付

`python3 -B -m unittest discover -s tests/unit -p test_bulk_revive_http.py -v`：修复后 **6项通过**，日志 `var/t1122/after-fix.log`。覆盖实际6源7468字节原样抵达API、20完整源和20报价的合成满槽体、137字节分段实际readexactly（包含UTF-8切分）、65536含边界、65537/极大声明值不读body并413、错误Host/token/Origin优先于过限检查、其它endpoint4095/4096原边界、API ValueError409、截短body/非正长度不派发。合成20槽只验证传输容量，不声称真实角色拥有这些宠物或通过业务API。

`var/t1122/before-fix.log`原样保留旧实现4项失败，明确旧7468请求返回空响应、未到API；另两项原鉴权/其它endpoint边界通过。全部实测使用真实Bridge.http解析代码，api_post仅离线记录完整输入或抛验证异常，不接真实服务。没有新增实服操作；root审后负责集成、加载与新的有限执行。指纹 `var/t1122/sha256.json` 包含全部交付源与独占证据，git diff --check通过。有限提交后停止。
