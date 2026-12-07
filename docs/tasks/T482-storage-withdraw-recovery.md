# T482 普通5904独立新取回单证恢复

离线实现，实服尚未执行。范围仅本任务四文件，production/T477及原证据不变；复用 T477 Probe 的选择、生命周期、事件和自有连接清理，方向相关方法显式覆写。

固定真实 T477 report/cut/events/root-verification SHA，source c83188b6be2ed2dd994ec21169cddf860697a0f0。旧存入532dc2ce-f98a-431b-ad0d-d17a1b4dec64已执行且仍unconfirmed，绝不重发/补偿。新进程不含该旧receipt是正常事实，不伪造继承。

当前完整前像：专用1707120702槽2、057/[75,92]、11背包且槽3空、6口袋宠、GP9000；仓库40/40、库0普通5904×1且附加/协同/时效0、库宠空、存金4200000000。先新完整66/68，再明确08/action3源详情核完整资产。仅一个全新UUID取回库0×1；attempt在首await前占用。production应用85到实际服务器选择背包槽之后，只有目标证据且源未清除时，保存cut、abort自有zone并raise，禁止同一缓冲后续F8归约。

自动同角色重入一次、新完整66/68、第二次明确08核空物品库；唯一5904须在实际cut背包槽0..79，不能硬编码3；其余所选资产/GP/存金不变。旧取回receipt仍unconfirmed/prior_session且上下文/单证不回填，3.2秒迟timer再核无重发，正常close，最终物品在背包。未切中、源先到、confirmed、拒绝、身份丢失或第二重连均停止，不再经济操作。实际F7严格open2/detail1/withdraw1，总4；deposit/purchase/move为0。其它物品不存取。

导入/help/digest/preflight不读账号、缓存或持久registry、不联网。源码/Git字节、固定真实报告和最新完整offline输入SHA锁定；实际入口才核持久epoch。T477正常offline109实际retry为1，T482离线输入接受真实非负retry并严格核完整close；fresh登录仍要求retry0，恢复后仅+1。root必须先判断是否存在网关，核独占lease、完整normalclose/offline及当前持久epoch，再运行；不能以旧109推断仍可用。wrapper只用自有ControlPath、loopback和ExitOnForwardFailure，不终止既有服务。无配置/cache工作树可正常执行离线检查。

```
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_storage_withdraw_recovery_driver.py'
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_storage_withdraw_recovery.sh --help
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_storage_withdraw_recovery.sh --print-source-digest
```

root集成后重新取source-commit/digest；先准备最新完整offline文件及SHA，替换全部占位值。若仍是T477终态，offline109/close108；若已变更，重新核最新完整状态及资产，不能盲用旧参数。

```
LRMM_PYTHON=.venv/bin/python sh scripts/check_storage_withdraw_recovery.sh \
  --exclusive-root-lease --allow-one-real-withdraw --gateway-stopped \
  --source-commit FULL_COMMIT --source-digest SOURCE_DIGEST \
  --offline-state var/latest-offline.json --offline-state-sha256 OFFLINE_SHA \
  --expected-offline-epoch LATEST_OFFLINE --expected-close-epoch LATEST_CLOSE \
  --output var/t482-withdraw-01 --timeout 45
```

可先加`--preflight-only`，不会启动SSH、初始化Bridge或读registry。执行生成report.json/cut.json/events.ndjson，失败保留stage和异常类别。只能声明真实单侧结果后恢复和当前资产，不称原请求confirmed、SQL耐久、浏览器、服务端原子性或崩溃恢复。

交付commit后停写留树，root完成有限里程碑验收、集成、补丁等价与独有var产物归档核查后统一清理，不等总项目结束，不由子agent自行删除。

## 离线交付验证

- T482专项29项通过，覆盖真实production 85归约后阻断buffered F8、服务器目标槽79、源先到/confirmed/拒绝/冲突/身份替换、首await前attempt、取消drain预算、读取/经济发送guard、只允许一次恢复、完整68/新明确空目录、旧receipt/旧timer隔离、完整终态资产、实际T477 pins、无网络help/digest/完整preflight。
- 既有production相关45项通过：storage_integration 11、storage_item_session 15、storage_transfer 19。shell语法/help/digest和diff空白检查通过。上述只为离线验证，不代表实服成功。
- 首轮暴露T477真实offline retry1与旧helper要求0不兼容，已在新driver明确处理，fresh entry/recovery计数仍严格；合成68夹具顺序和macOS临时目录symlink夹具路径也已修正。没有改production或历史证据。
