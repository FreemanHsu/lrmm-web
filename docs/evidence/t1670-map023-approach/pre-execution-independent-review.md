# T1671 disabled 根路线有限独审

结论：在本次读取的源码范围内，未发现确定阻塞。不是执行许可，也不是实际003→006→023验收。root wrapper 保持 `ROOT_REVIEWED=False`；未调用/import wrapper、prepare、execute、attest、认证、HTTP、浏览器或SQL。

冻结根文件 `var/t1670/route_root.py` SHA256：`93baf212b6c8985718d5ba9228a7876a27316fad83a4f0a5182f00e6d4a65648`。完整来源在 `checks.json`。审查中 root 已把三个T1666文件集成公共树，最终反馈HEAD为f8573b6b；本审没有Git改动。

## 接线与范围

- `asset_gate` 132–148：只允许初始 `map_flow` 建立资产对象，与 `Flow.run` 先 `check` 后 `snapshot('fresh_assets')` 相符。先记录候选、验证认证并anchor，再验证925→fresh桥和真实Route023Assets。后续snapshot只observe，不重建。
- `state` 122–131 / `ownership_gate` 78–95：普通B0与自动恢复分开；003→006要求B1/64/65及20167→20168，006→023保持transport，原登录attempt沿用。完整新entry先采用所有权，再走资产验证；资产拒绝保留当前owned context以供既有normal close，不能因此宣称资产通过。逐门original B0、累计计数、完整raw与资产门仍存在。
- `asset_gate` pending仅在 `accept_move` 成功后清除；随后的Flow.check/snapshot不会再接收。`guard` 101–119 在未continue时回滚本次pending/dispatch长度并保留诊断；continue已开始后即使异常也保留may-send，不可重发。
- `prewrite` 158–180：arm与dispatch均重核当前资产、两条native几何及map intent；dispatch追加原context对象身份门。全局仅140 move/1800秒，业务在1770秒停留关闭余量；023 search额外24 move/300秒仍计入原总量，无召唤/攻击/经济/resync。
- `search197` 186–215：`growth_search_goals` 的真实返回值是 `(goals, evidence)`；layer4返回cell列表，历史fallback只供导航，不携历史怪物身份。stop重新用当前快照 `current_target(...,map_id='023')` 和网页几何中的完整实体核同。仅精确的正常导航预算耗尽消息转为有界结束；其它异常仍停止。没有调用旧GrowthRun或旧q认证。
- 正常close沿T1422/T1060：保存原attempt，按当前累计zone_connections要求login/manager及全部zone关闭；外层finally不追加新业务。源归档在浏览器前，前写来源/租约复核，执行后原raw/源稳定/总时间另留证。

## 有限纯检查

`PYTHONDONTWRITEBYTECODE=1 python3 var/t1671/check.py`：8项通过，原输出 `check04.log` / `checks.json`。

提取根函数AST，不执行根顶层。使用T1666真实完整资产reducers，以及基于实际925完整schema的明确synthetic75/B0/entry夹具；认证base、reference.compare_fresh和时钟为替身。检查初始check-before-snapshot、单75只接收一次、两个独立近门样本的所有权/完整ledger组合、资产失败不丢新所有权、未发送回滚、may-send保留、有限scope/API静态约束。

两个门没有被伪装成连续瞬移：第二门使用独立近门006合成前像，继承累计多zone transport。门后entry-local `moves` 重置是原ledger设计，累计动作核 `records`。这不是新真实route或认证回放。

## 原失败及未覆盖

`check01.log`：探针把第一门到达位置直接当第二门近门起点，合法native长度门拒绝；保留 `check-before-fixture-fix.py`。`check02/03.log`：探针误用entry-local moves作为跨门累计记录断言；02另含无依据固定zone数，03已移除该假设但仍被同一moves误用拒绝。修后核records/实际继承transport；相关原稿全部保留。均为本独审夹具问题，没有改产品/root/原证。

未执行真实925→fresh bridge、当前碰撞路线、真实新门/多zone认证/最终close；pins与部署由root最终冻结。旧T944缺entry_generation，不能补造字段后称完整现代ownership回放；仅复用其已核原计数/transport事实。没有把缺实际023样本当产品缺陷，也不声明保存、生命债修复或完整真实路线通过。
