# T1406 · 固定808保存根外壳有限独审

结论：当前候选未发现本范围确定阻断，六组静态/纯函数检查通过。T1404 audit 与最终 pins 在检查时尚未生成，外壳将其列为必须前件；本报告不代替独立实际验收或 root 后续现场 --check/唯一 SELECT。

## 差分与实际绑定

相对T1390，T1405只切换本次808实际/审计/外壳路径、结果颜色、24列模板、请求序列及新增购买证明绑定，完整差分保留wrapper.diff。源码快照wrapper-reviewed.py不作为执行授权。

`var/t1405_selected_save.py:26–46`核本次report passed、errors空、真实非合成、正常关闭/来源稳定；root audit的一次购买/一次染色/零移动、原report/raw SHA、released lease相互绑定。亲读实际确认：fresh859 GP7982724/色23017；唯一808购入总价100、完整袋13记录；购买后GP7982624，与染色收据完整item记录相等；染色FC预期22176与85清源，恢复root_final808为epoch860/色22176/GP7982624，13空且无807/808；8326完整八字段与fresh一致。终态offline861、complete close860及login/manager/zone三角色相同。这里核选定记录和证据绑定，没有重做全原包/全资产独审，也不把请求或RX日志说成捕获了TX。

根外壳显式绑定root_purchase_proof的item808/quantity1/slot13/total_price100和真实gold_before/expected_gold_after，再与root_dye_proof同一完整item及颜色22176核同。100及13来自本次真实报告，不是沿旧历史报价/槽位预测。

## 查询和匹配

query.sql精确等于T1402已审模板仅两处源槽替换为13，正文SHA固定；1×24、LIMIT2。只owner1/order2/type0/BINARY1707120702，完整8326八字段及唯一行/地址/全角色计数、808和807所有socket零行零量、源13任何物品为空。无任意账号/商品/SQL入口，不新增serial或其它资产明细。

expected.json从同次恢复后像重建并核同expected-rows.json，颜色22176/GP7982624。抽取外壳实际纯matched表达式验证正常与缺/重复/少列/tuple/bool/float/NULL、旧GP/旧色、8326时长/地址计数、808与807残留及错源槽拒绝，不运行外壳函数。

## 来源、唯一执行与退出门

- `:17–21`必需pins含当前T1400外壳，已pin报告的全部source_sha256在动态module前验证；`:34`再次校验。亲验当前593个源逐SHA核同。T1404 audit的status/report/raw/archive/sourcecount/released/offline是明确附加门，检查时未读到该待产物，未伪造它。
- `:54–58`来源集合包含pins文件本身、原执行源、私有运输/loader源码、部署和matcher；--check在凭据与查询前返回。仅静态检查源码，没有调用其现场attest。
- `:59–67`新输出/active/released必须不存在，租约上限1/retries0；唯一run_fixed_query，allowed_queries=(query,)。load_credentials仅作为该实际调用参数出现，没有提前凭据读取；本审查未读取该文件。
- `:70–81`沿旧finally现场核验及来源异常置false；complete/offline_unchanged/release布尔门与T1390 AST相同。正常console退出、现场前后相同、源/证据稳定才能释放；selected匹配另决定complete。超时或未确认console退出不能当正常关闭；沿旧transport收尾，不宣称所有异常都能正常logout。

## 记录与界限

check-02.log六组通过。check-01.log失败是本探针把含r.source_sha256长度的source_count断言也统计进两个SHA断言；仅限定到真正sha调用后通过，check-before.py及原失败保留，外壳无修改。未import wrapper、运行main/check/attest、访问网络/SQL/浏览器/凭据/服务，未修改公共文件或提交。

外壳SHA：`1976e70c167b6077c04550fdebffd7e3859d790f2bd0724eea3f54d2118e7274`。
查询正文SHA：`469b800b34a1577bd51b3f0fbd8352155e9d374b13a62b8cfbc3531336ce3e18`。

本次尚无保存查询结果，不声称808所选保存完成、全库/串号/活动宠生命/Windows或崩溃耐久通过。完成有限审查后停止。
