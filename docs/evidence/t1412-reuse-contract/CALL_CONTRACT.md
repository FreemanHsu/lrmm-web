# T1412 最小组合片段（仅审阅，不是可执行驱动）

root 继续使用已有鉴权 OwnedSession 子类、租约、最终写前守卫与正常 close。下面是从现 positive_run 提取的单步片段，放进 root 已有流程；不调用 positive_run/main、positive_once、positive_resync 或旧 scope。`root_scope` / `root_assets` / `root_claim_once` 是 root 必须先闭合的回调契约名称，并非仓库已有函数，不得用空函数代替。

root_scope 要求 slot0/arlen1707/type0/Lv200/057、同一当前 epoch/entry_generation/ownerEntity、原地且全部最新成员运动静止、8宠精确当前资源/身份映射、完整可操作空锁、冻结来源实际 alive state0、无未知写入/效果/统计变更。root_claim_once 记录实际请求派发预算：每个已冻结 active0/1/2 恰最多一次 summon 或 recall；写前再次核完整 expected_source、空 active 或当前首空袋；未知不重复。不能把未派发 click 超时自动重试。

```python
# root 已核 fresh 并从原120B/完整字段冻结 pocket->active 绑定。
# 召唤依次 543(历史袋0，fresh核同后才用)->0，2035->1，2034->2。
# 召回 pocket 是每步当时首空，绝不是客户端指定的接收槽。
x.panel('pets')
if summon:
    x.page.locator('#pet-summon-source').select_option(str(pocket))
    x.page.locator('#pet-summon-target').select_option(str(active))
else:
    x.page.locator('#pet-recall-source').select_option(str(active))
# 正常选择后先保存只读 UI 诊断：gate/sending/flight/validSelection/
# button.disabled/selection.source；必要只读settle在arm之前，禁止force。
before = x.snapshot(label + '_before')
root_scope(before)  # root 的冻结scope与零移动/零其它业务门
rows = packet_rows(raw, entry_offset, raw.stat().st_size)
life = preparation_lifecycle(before, rows)
key = ('1:' + str(pocket)) if summon else ('0:' + str(active))
body = dict(epoch=before['epoch'], active_slot=active,
            expected_source=deepcopy(before['world']['pets'][key]))
if summon:
    body.update(pocket_slot=pocket, expected_target=None)
else:
    pocket = next(i for i in range(20) if '1:' + str(i) not in before['world']['pets'])
root_claim_once(before, body, summon=summon)  # 同时root实际guard仍需dispatch再次核
path = '/api/pets/summon' if summon else '/api/pets/recall'
selector = '#pet-summon-confirm' if summon else '#pet-recall-confirm'
x.write(path, body, lambda: x.page.locator(selector).click(timeout=1000), fresh=True)
rid = x.report['requests'][-1]['body']['request_id']
after = x.wait(lambda q: pet_terminal(q, rid), timeout=15)
x.snapshot(label + '_candidate_unvalidated', after)  # proof之前保留完整候选
rows = packet_rows(raw, entry_offset, raw.stat().st_size)  # 不丢snapshot→dispatch gap
proof = positive_lifecycle(before, after, body, rid, life, rows,
                           summon=summon, pocket_slot=pocket, active_slot=active)
x.report.setdefault('lifecycle_proofs', []).append(proof)
x.save()
require(proof['receipt']['status'] == 'confirmed', 'Stop after rejected/unknown; no next step')
root_assets(before, after, rows, proof)  # 完整资产/owner/45/非目标与时效，见REVIEW
```

函数契约：`packet_rows(raw,offset,end)` 是 quickbar_member_item_flow 的8MiB有界完整行读取；entry_offset必须早于本entry首66，保留首66前BC。`preparation_lifecycle(s,rows)`只核本epoch并截止bridge_ms；`positive_lifecycle(before,after,body,rid,life,rows,*,summon,pocket_slot=5,active_slot=0)`内取严格(before,after]，支持active0..2。其本地seq不是实际SSE skill_rx_seq，不冒称RX捕获outbound8D/8C。

三次全部完成后保存最终完整snapshot，再由root原正常close退出。到新native阶段不得继续web在线；native正常退出且独占权交回后才root fresh web观察，先核完整entry/非vital/全资产和已知债务的实际原包再决定召回。召回按active0、1、2可把历史袋0、6、7恢复（以fresh首空实际验证），不交换/移动袋子。每步结果未明或非预期变化只root cleanup，不能自动收完剩余或用恢复补ACK。
