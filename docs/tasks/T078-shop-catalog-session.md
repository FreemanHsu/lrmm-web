# T078 · 普通商店只读目录会话纯状态机
基线942566a，T066/071纯codec与T077当前配置已确认。只实现有限纯状态，无网络/API/购买。独占gateway/shop_catalog_session.py、tests/unit/test_shop_catalog_session.py及本任务单；其它文件禁止修改。必读CONTRACTS、research/basic-shop.md、gateway/dialogs.py及shop.py。
接口class ShopCatalogSession，pending/catalog/requests/revision/uncertain字段；request(request_id,npc,resource)->(deepcopy result,should_send)，固定mode0；256IDs严格ASCII1..80，同ID同身份缓存、不发；不同参数复用拒绝；pending/uncertain阻塞新ID。receive(parsed,current_resource)->result或None，parsed为shop_catalog验证返回；仅pending npc/mode0及当前resource匹配，替换完整catalog并revision++，result received（非经济confirmed）；无pending/错NPC/当前resource不匹配不能创建目录或释放锁。close()仅本地隐藏并revision++，pending标closed但保留锁，迟到匹配reply只返回closed不重开。expire(request_id)仅当前匹配pending→unconfirmed、清catalog、uncertain锁存。view()深拷贝{catalog,pending,uncertain}，不暴露历史。所有字段精确校验，调用者负责epoch/client/world/可见身份/范围/共有锁/transport，类不发送9B/9D也不更新背包金币。当前已接收目录可以关闭后显式新request再次读取，不自动重发。
测试独立字节9C→pure codec→flow，empty/100行/未知kind/高位u32保持、错身份/迟到/关闭pending/同ID/上限/终态/深拷贝/无隐式购买。禁止网络/SQL/游戏/缓存/旧项目写。交付待验，不提交。

## 交付 · 2026-12-07 · 待主审

仅新增 `gateway/shop_catalog_session.py`、`tests/unit/test_shop_catalog_session.py` 并更新本任务单；未提交。分派及初读基线为 `942566a108e6ea564ad3b87b4baf57b50488dcf7`，共享主流程可独立推进 HEAD。未调用网络、API、SQL、游戏、购买或修改缓存/旧项目。

`ShopCatalogSession` 已实现上述纯状态接口。请求结果为 `{request_id,npc,resource,mode:0,status}`；pending 另含 `closed`；接收目录保存 codec 全量数据，另含 NPC `resource`、`revision` 和 `request_id`。`view()` 只给 `catalog/pending/uncertain` 的深拷贝，不公开历史。状态仅有 pending/received/closed/unconfirmed，不产生经济 confirmed。

输入 ID 严格内建字符串 `[A-Za-z0-9_-]{1,80}`，NPC 严格内建整数 0..63，NPC resource 为 1..65535。receive 除调用者先运行纯 codec 外，还校验精确 dict/list 字段、mode0、tax 0..255、最多100行、slot 必须等于当前序号、kind 0..255、商品 resource/base_price 为完整无符号 u32；不拒绝未知 kind、重复商品或零价数据。非法 parsed 抛 ValueError，任何状态均不变；合法但错 NPC/当前资源身份的回复或无 pending 回复返回 None，不解锁。current_resource 非内建 int 视为身份不匹配。expire 对非法 ID 抛 ValueError，对合法非当前 ID 不做任何处理。

close 每次递增 revision、隐藏目录，pending 存在时只设置 closed 并保留锁；匹配迟到回复终结为 closed 且不重开。expire 清 pending/catalog 并锁存 uncertain，新 ID 禁止，旧 ID 仍可取原终态；close 和迟到回复均不能解除 uncertain。256 ID 不逐出历史，旧 ID 同身份取缓存永不要求发送，异身份复用拒绝。主动新请求使旧目录不可见，收到回复整体替换，不追加旧行。

## 离线验证

- `python3 -B -m unittest discover -s tests/unit -p test_shop_catalog_session.py`：21 tests PASS。
- `python3 -B -m unittest discover -s tests/unit -p 'test_shop*.py'`：38 tests PASS，含已有17项 shop codec 回归。
- `python3 -B -m unittest discover -s tests/unit -p test_dialogs.py`：17 tests PASS。
- `git diff --check`：PASS。新增文件尚未提交，不将共享其他修改归为本任务。

测试由独立合成9C字节进入真实纯 codec，再进入状态机；覆盖0/100行、256种kind、高位u32、身份匹配、严格字段/边界且失败原子性、关闭pending、超时锁存、旧计时器/无pending迟到回复、各终态同ID、防重与256上限、全量替换、输入/返回值/视图隔离，并确认状态机没有调用9B/9D编码器。

## 集成与证据边界

由主流程接入统一 request ID/资产互斥、epoch/client/world、NPC可见/资源、距离、服务失效、超时与 transport；本类没有这些外部事实，不自行发送、不推算营业或购买权限。9C无线上事务ID，本类按唯一pending及NPC/资源归属；不同连接/epoch旧包必须由调用者隔离，不能只靠此类区分同NPC的旧连接回复。超时后必须新会话，不能重放旧请求。

T077 当前配置已由主核验；当前真实9C目录、税率与营业仍未采集，本交付只证明离线状态行为，不是实服目录或成交验收。

主审：阅读纯状态机与21项测试，独立运行21PASS；pending/closed/uncertain/深拷贝边界核对。未接入transport，不是实服目录验收。
