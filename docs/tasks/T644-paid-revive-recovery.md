# T644：付费复活首 BE 中断恢复

有限实现，基线 d490b93。root 唯一实服/API/Chrome/SQL/配置/共享缓存操作者。本任务离线，仅新增本任务四文件；不改生产或旧 driver。复用 T641 正常 UI 实际验收，不重新走四门或付款 slot1。

前像固定归档 T641 report、rootproof、offline264 及 T643 selected-save proof 的实际 SHA256，见 driver.PINS。目标角色 slot2/1707120702、serial7716523971272904706、057[130,97]、GP1718891、口袋2 resource208/Lv16/variant1；全六宠、全12背包、技能/任务/HP原样保护。新启动必须 fresh264/retry0/last_closeNone，历史 offline264/retry1 不代替新网关。

当前可见 resource28 与 key/generation/真实报告距离≤16 才允许唯一9B查询；必须实际9C当前可信正费报价，税100时1024，目标金币1717867。唯一9F由生产 api_post 发起，不称正常 UI；9F证据是本自有client传入真实send_guarded的payload、原Connection锁内生产guard批准、生产write_started与已应用BE；不伪造原出站包。guard批准不冒称write/drain完成，drain后trace计数单列，可为0或1，迟到trace记录原write_epoch和观测epoch。原BE必须经生产 on_packet 完成实际扣款，目标仍完整原死态、receipt pending、pure已观察金币且未确认、9F唯一，才记录 cut.json/原包/完整state。只abort捕获的自有zone并抛ConnectionResetError阻止同批后续A4。切点错过不支付其它宠物、不补包、不重发或退款。

恢复要求新66/六67/68/43、完整当前目标存活及钱包扣款、所有其它资产保持；新67只允许已证96..99计时字节和本次合法状态改变。旧收据必须保持unconfirmed且prior_session=true，新代次无本次请求。若目标仍死或任何资产漂移，保留partial/未解决与实际恢复快照，正常关闭，不冒称完整成功。

复用 T128 GET-only loopback observer、真实Chrome initial/refresh/reload：旧历史提示与当前真实资产分离，零POST，无选项/确认动作；明确不是正常网关页面登录。页面不要求活宠显示旧“暂无报价”文字。无SQL保存或崩溃耐久声明。

## root 执行

冻结集成HEAD后：`.venv/bin/python -B tools/run_pet_revive_payment_recovery.py --print-source-digest`；唯一实际运行：`.venv/bin/python -B tools/run_pet_revive_payment_recovery.py --execute`。

launcher仅显式execute建立privatecontrol SSH隧道，检查18800与四隧道端口不占用未知服务；child写fresh快照/PID lease/invocation后同PID exec probe。driver复核完整源、输入哈希、PID与lease；各业务前及末尾复核源。已存在输出拒绝重跑，正常/异常均仅关闭自有连接，父finally释放自有control隧道。root负责实际进程/lease最终核对。

保留必要产物：var/t644-invocation-01.json、t644-fresh-offline-01.json、t644-root-lease-01.json、t644-paid-revive-recovery-actual01/ 下 report.json、events.ndjson、raw-packets.ndjson、cut.json、history-view.json 与三个PNG。里程碑root验收/集成后先归档完整材料与复现source bundle，核停止使用/补丁等价/无独有成果再清本树与临时分支；不动main/主集成/活跃未验分支。

## 离线交付验证

`/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p test_pet_revive_payment_recovery.py -v`：11 tests / 2.611s / OK。真实 Connection 写锁至合成 writer，生产 payment/BE/owner lifecycle 分发不替换；包括首BE pending/同批A4未达、A4先到或异额首BE拒绝、完整前像/单写、替代zone不误关、实际reset历史保持及全其它资产限变、正费slot2报价、历史fresh区分、源/PID/lease门禁。

两个CLI help、launcher print-source-digest纯离线通过，git diff --check通过。未执行actual/preflight实服、Chrome、SQL、SSH或读取配置凭据，无独有var产物；仅临时目录内的测试运行时夹具，测试后清理。冻结集成后由root重新取digest，不沿用本子树数字。

独审指出并已修复drain竞态：实际BE可先于send trace到达，切点不再要求trace计数1。真实send_guarded/Connection锁/生产guard完整保留，仅本自有client临时wrapper采样guard批准后恢复原方法。新增锁等待期BE零write/零cut及drain内BE后reset封存旧unconfirmed；同测试还覆盖drain在新epoch正常返回产生真实迟到trace，无伪造trace或第二frame。partial/unresolved_result使用guard_approved，避免写边界已过但drain计数0时遗漏经济不明。

## root实际验收
原88a1281+fb23ec0→0a0d5b3+afac816。root11专项2.620s通过，T642有限独审通过。实际冻结f28cde41a107f466c2669ee8cd9638e8bcb8f567：265首BE减1024时pending切自有zone，266新66/六67/68/43确认slot2存活/HP121、GP1717867、所有其它资产保持；旧receipt不升级、不重发。真实只读Chrome三轮零POST，正常offline267/retry1/close266。root20原包及368源指纹与全部资产核验通过，T642独核通过，见evidence/t644-root-verification-01.json及原8件归档。PID12061已退出，launcher87928 exit0已收，自有隧道释放/五端口无监听、lease released。截图已目视。没有本次SQL/原始出站9F/正常UI发起声明；只称客户端未接收/应用A4，不能推定服务器未发。
本树/临时分支/附件已按里程碑验清，完整bundle及两提交完整binary补丁等价记录见evidence/paid-revive-recovery-milestone-cleanup.json；无独有var产物。
