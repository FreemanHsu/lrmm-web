# T1389 · 已购807首次不同色实际独审

结论：`audit.json.status=independent_prepared807_actual_verified`。本次855→856恢复→857正常退出的有限prepared流程证据相符；旧T1377 failed保留。此结论不包括SQL保存、原Windows一致性或全局活动宠生命持久化修复。

## 实际证明

- 原报告 SHA `5b88ba733e8bd43786385b18e7ca7935dc8a2ad2fa01494b5290d5691c7fb670`；原32行包 SHA `802ed170e7fa2b1a1b3b5936b3ebfe2212ffd781f99ceee4578d22f2b54572a8`。
- 恰好5条HTTP200：login/select/dye/resync/logout。零move/buy/NPC/shop。源13为旧失败中实际购得的普通807×1，不再采购。
- 两条唯一经济/颜色原包为855的 `fc00e959`（主人新色23017）→`850d00`（袋13清槽）。没有BE扣金，GP全程7982724；原色8569，新色23017。
- 以生产纯 `dye_proof` 分别重算root/flow保存的真实before/after/body/raw，完整canonical JSON与两份证据各自相同，收据相同、confirmed。不是仅检查status。
- `Dye807Assets(prepared=True)`按实际clock顺序重放所有steps、boundary两端和双proof两端，合并重复完整state后8份；每份仅传入截至当时实际发送计数支持的请求前缀（2、3或4），fresh不见未来业务。purchase始终None，没有伪造购买收据。
- 每次entry完整66、六份67、68、43/44/4A/46均重放；六宠完整来源和decoded字段保持，855→856没有任何pet raw字节变化。完整owner、inventory、技能/SP、任务、44、预算及严格duration由同一原包资产守卫核对；唯一允许消费源13及主人颜色变化。
- 新855 fresh另与旧T1377 before_buy加仅实际85/BE派生映射独立比较：完整稳定资产、14stats、budget、44、六宠及旧最后75 target对应。旧报告没有public after这一缺证未被改写；映射明确是原包派生证明。

## UI/恢复/关闭证据边界

取消、硬刷新零POST标记与完整请求日志一致；刷新前后packet_counts和完整染色收据相等。856恢复没有send132、没有重新消费807。两个entry同图111，唯一completed resync。

从原本地日志有限字节窗口只保留phase/protocol/login_status/选角身份三字段等过滤元数据：核对初次855实际认证事件与记录，再用既有纯auth_progress从恢复前事件边界重算，结果完整等于root保存的accepted856/retry1/extra_usedfalse及完整close855证明。没有读取认证内容、票据或凭据。

末次完整在线后无捕获尾包；末态offline857、world=None、latest空、ready/connected false，完整close856的login/manager/zone。独立核对root新鲜offline-after文件与terminal所有相关字段一致。active lease/runtime/report指纹、源提交及前offline854链核同；released lease绑同report/raw，offline857、normal_close已核。

本轮没有查看PNG，视觉由root另审；不能将脚本谓词或此报告写成我方图像观测。零POST证据来自实际受守卫请求日志和计数，非第三方网络抓包。

## 来源

585项当前执行来源均按原report SHA核同。归档 `execution-sources.tar.gz` SHA `cc0ee0b0a8d8bc30ab3a2d99d3055ffa16f62de07f83b859d7336f0aceb12105`，585个普通文件成员路径/大小/SHA逐项与原source map及members.json相符，无解压/执行归档脚本。565个tracked文件逐blob核同执行提交 `727037d9eb46fa68dbe47cc838b5fbbfb6139bee`；其余20个未跟踪执行证据按原source map和归档约束，不冒称Git已收录。

`audit.json`已含root后续所选保存需要的已证字段：status、report_sha256、raw_sha256、archive_sha256、source_count、offline_epoch、lease_released。它不是新SQL授权，也没有预填SQL结果。

## 可复现及保留失败

- `audit_prepared.py`由T1383成功审计骨架有限适配为prepared两entry/无purchase，T1383原脚本未修改；`build_audit.py`记录适配生成过程。首轮完整原包/资产重放通过，结果`replay01.json`。
- `finalize.py`补原认证、Git/tar、旧失败前像映射及lease/offline证明，只写本目录。`finalize01.log`保留首次审计器错误：把原选角对象的附加角色字段与已有三字段身份投影直接整对象比较。`finalize02.log`保留改投影时漏处理后续合法selection=null的错误。修为既有身份三字段投影且保留null后，`finalize03.log`通过；没有改变原证据/生产helper或放宽业务条件。
- 所有原件前后SHA核同。无网络、浏览器、SQL、账号登录、服务控制、live main/prepare/attest执行或公共源码修改。有限审计完成停止。
