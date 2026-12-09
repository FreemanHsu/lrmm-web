# T1068 root外壳草稿有限独审

审查SHA：var/t1060_root_runner.py = 7f86fc17db1587582a1aaefc09f401e9e219eae6d34652799d2f5075130e6bca；以原before_t1068差异及T1063/T1066/T1067/T1068合同为依据。T1066/T1067尚未集成，本轮不把缺文件当产品回归，不运行main。

结论：两项应在实际执行前补齐的root门缺口；已加载后端/当前静态分离的设计正确，本次205后端本地字节核验通过。

## 1. Preparation→route fresh缺少冻结末态绑定

当前main route只接runtime/lease与当前fresh flow，没有prepare报告路径/SHA/已验末态或对照前像。npc300_boundary('fresh')仅验证选角/auth/角色/transport然后adopt；不会把新八口袋及完整资产与准备末态比较。T1066合同也只负责本次fresh受控profile基线，不能替root完成T1063/T1068要求的独立准备→新entry映射。

影响：即使prepare真实确认后出现新entry口袋raw/HPMP/其它资产回退，route仍可能把它作为新基线开始导航。root事后审查不能替代首次move之前的绑定，且会掩盖仍需保留的宠生命保存债务。

最小补齐方向：route输入/lease固定原prepare报告SHA、状态/正常close/源与完整末态；fresh hook在任何移动前核同角色、准备后实际正常close、新独立entry/八份67、末态roster地址/raw与完整保护资产映射。只允许已审timer/实际入图语义，未知差异拒绝并正常close。若采用root手工审阅明确豁免，应有具体前后证据与单独授权，不能默认忽略。

## 2. Preparation root最终守卫尚未落实未决/静止互斥

当前prewrite('/api/pets/recall')核了map003/Lv200、八宠、完整expected_source、active_slot0..2、空袋、motion generation、主人活着且无combat；但未核global pending、前一笔recall receipt、其它经济未决、source position_valid及静止状态。recall_preparation_boundary('confirmed')也只核同context/entry，不绑定对应已派发request_id和实际confirmed收据；root因此未建立“前一笔真实确认后才允许下一slot”的独立门。

preparation_probe.py调用实际RootOwned.guard和OwnedSession.guard，armed/fresh UUID为当前slot1，source与当前投影核同。原preparation-01.json保留7项：正常基准continue=true；前一slot0 pending、unconfirmed、global move pending、源C!=T、源position_valid=false、inventory_operation pending各例同样continue=true、errors=[]。这些是root末门放行证据，不表示后端也会接受；产品后端预计还会拒绝部分不合法动作，但不应靠多发一次POST实现本次root“任何未决只close”的策略。

建议最终prewrite与confirm_before核完整当前互斥/权威有效静止状态；root记录本阶段唯一pending召回ID/source/context，confirmed回调只有匹配当前已派发原收据confirmed后释放。阶段状态须在继承guard未continue时回滚，进入continue后未知不释放；异常只能对当前归属close。整体非源/完整资产分类仍由已审组件及root前后映射共同核，不要用宽泛HPMP豁免补门。

## 已核范围

- preparation路径白名单仅login/select/cancel/recall/logout；route明确禁recall。每active槽0..2最多一次、总3次；正常select使用受控SLOT/CHARACTER；profile只有slot2-pocket6与slot0-pocket8，prep必须后者。
- expected_source使用strict_equal当前world.pet整值；motion generation与源generation匹配；无HTTP目标口袋字段，仍由产品首空机制选择。fresh UUID/独立请求不重复沿父guard；script/lease SHA及expiry/error门保留。
- root回调fresh/confirm_before/confirmed只通过既有RootOwned，不复制登录或导航；错误stage拒绝。route auth_progress现在显式expected_character=CHARACTER，initial auth归档只证明选角前身份无关认证，实际select的slot/name由root严核。public/attempt分离与已修283 cleanup仍保留。
- 通用未知结果/错误不自动重发；正常exact close不受普通业务error/expiry门影响。非当前epoch/owner不盲接管。未实际验证T1067正常调用的字段、stage顺序和真正收据回调；待其集成后必须复核，不能仅凭合同认通过。
- prep max_seconds=180目前是lease声明，root仅检查lease未来<=300秒；组件自身180秒落实尚待交付核验。route同理保留原组件1800秒与root lease2100秒分工。应确保报告所述时间预算与实际组件起点一致。

## 原后端绑定与当前静态

本地独立核验var/t1060-startup.json与var/t1060-runtime01.json的gateway集合完全一致、恰205份，source_commit均09b33b4691f2ad26cb8418dd5bac8da9e9037a03；逐文件当前磁盘SHA和git show该原提交blob SHA全部核同。日志backend-records.log保留结果。

原startup SHA 2700e38ff9a1638ffb83f2b5863bd4c6e09daf98400e75c1513519b3c5b595e5；原process record SHA 8e98191b1a8b747a6c2cc737af11626d74ce29e6dff2e44fcd1a39cc0866717e。原actual01归档root脚本仍185eb1d1ad275badf48b4c3fd3c5490ed9168ac75d4b656a53dae95bcd7d589b，未被本草稿覆盖。

main将当前HEAD与driver source绑定，另将startup/process record SHA、原startup_commit/PID与205gateway原blob和当前磁盘核同；没有用当前HEAD声称已载后端。manifest/本地cache/HTTP当前SHA另验。这是正确分离。实际PID/cwd/listener/SSH和HTTP fresh归属本轮未检查、仍是root执行前责任；本地字节一致不单独证明进程加载。

## 产物及边界

全部位于/private/tmp/t1068-review：preparation_probe.py、preparation-01.json、backend-records.log、review-01.md。未修改root/task源码，未执行main/preflight、组件run、HTTP、SSH、实服、凭据读取或服务/实进程检查。探针仅内存构造并调用原root/父guard，不是第二套执行驱动。
