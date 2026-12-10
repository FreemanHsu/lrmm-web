# T1383 · 807实际后审准备（尚未执行实际审计）

交付 `audit807.py`，可导入纯 `replay(report, rows)`；无导入时动作，不导入root执行wrapper、不启动浏览器或调用任何网络/SQL。当前没有807 actual结果，也没有生成实际通过报告。

未来已结束原件可显式调用：

```text
PYTHONDONTWRITEBYTECODE=1 python3 -B var/t1383/audit807.py --report <已结束report.json> --raw <对应packets.ndjson> --output /Users/jun/Repos/lrmm-web/var/t1383/actual-audit01.json
```

输出必须是var/t1383下不存在的新文件；report128MiB/raw32MiB界、regular非symlink、原包末行完整、report/raw SHA绑定。当前执行源中的gateway/browser Python必须逐SHA相同才允许CLI重放；未来若发生合法开发漂移，停止并要求另行审查归档源隔离，不自动执行任何旧root脚本。不得为通过修改原件。

## 覆盖

- 严格只接受已结束原report passed/actual/非synthetic、无原错误、正常close及source稳定声明；原failed不被重新标成passed。
- 仅固定非移动路径顺序login/select/283open/choice2/66shopopen/单buy/close/单dye/单resync/logout，全HTTP200；24move总界/两段每段12，动态epoch、目录slot/报价/源槽均由实际记录推导。
- 请求前缀按每快照原send计数、当时catalog关闭状态和completed recovery切分；fresh只有已完成两条认证，绝不传未来全请求。边界原request_count与推导值互核。shop close不伪造wire ACK。
- 购买/染色同时重建flow和root两套真实前像，完整before/after/body/receipt/raw逐项相同；只要求两者实际业务事实一致，不错误要求不同前写时刻快照整份相同。分别赋proof后才observe；每个完整在线step、五边界before/after、两套proof前后按实际bridge_ms重放。
- 三entry057→111→111、原B0/66/六67/68/43/44/4A/46、实际85/BE与FC/85、所有非目标资产/完整pet记录和代次、原75、尾BD/退休epoch晚包由冻结Dye807Assets及原parser重证；不新增时效、到达或生命例外，不伪造状态。取消和硬刷新零POST依据浏览器请求原日志及原counts/receipt，不称独立网络抓包。
- root五边界仅入口记录不能自证成功：仍要求原请求、原包、真实业务proof、root transition/accepted recovery及origin close完整相合；最终offline从实际恢复epoch推导，完整transport包含manager_login_result=null。当前无任何未来epoch常量。
- 最后完整online后的尾包只接受原当前epoch、已支持ownerBD或既有visibility；单独重放到审计副本并列出尾事实，不插回原snapshot或旧收据。未知/经济尾停止另审。

## 根补证核对

原flow没有把283 A7后的完整before直接存入steps，而helper过图必须使用该真实菜单/revision/实体前像。根已在dye807_boundary入口加两行：完整保存stage/before/after/request_count并save。`root-before-boundary-evidence.py`保留原稿，check_preparation逐字核当前差分仅此两行，没有业务行为修改。未来失败调用也可留记录，但本脚本绝不单靠该记录判通过。

## 已完成的有限准备验证

`check_preparation.py`仅使用现已冻结生产模型fixture阶段验证请求切分：fresh2、menu3、transfer4、catalog5、purchase6、shopclose7、dye8、recovery9（此处是请求数量，不是实际未来epoch），不构造passed/actual报告、不调用完整replay接受合成实际。另核未完成报告立即拒绝、导入/语法正常、根差分两行。共11个准备检查首轮通过，preparation-01.log及preparation-checks.json明确标记offline_preparation_checks_only；没有新失败，不制造失败记录。

## 仍须在实际结束后另核

本脚本不接SQL/数据库、不验证租约释放文件、runtime/deployment/当前offline独立原件、执行source tar成员/Git对应或Windows画面；结果明确这些项未在此处验收。root后审须补这些独立绑定，不能把source_hashes_stable布尔当归档重算。认证/关闭来自过滤记录，不是本审计重新监听连接。截图新色由前端等待条件与原图审查另证。全局活动宠生命回退债、全部长期保存仍未关闭。

只写var/t1383，未改公共实现、Git/HEAD、旧原件、共享缓存或运行服务。准备完成停止；等root另行明确实际原件结束后再开展实际审计。
