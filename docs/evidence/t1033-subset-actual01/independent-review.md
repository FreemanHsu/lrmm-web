# T1033 执行前独立有限审查

审查结论：在本次静态范围和纯离线probe内，未发现root最终候选还有需要阻断的额外动作、业务重试、保存假结论或关闭归属缺陷。此结论不是执行授权，也不是实服通过结论；root仍负责冻结最终输入、执行和独立复核实际结果。

审查对象：原 `/private/tmp/t1033-subset/one-shot.py`、`review.md`；随后复审root最终候选 `/Users/jun/Repos/lrmm-web/var/t1033_subset_live.py`。最后本地读取候选SHA256：`d3c3910ae0fd2d54acd7a9d66ceaac421f4dfa1335266a8e3ba6cdb5a208c356`。另读生产原73/74发送入口与复用的OwnedSession、PositiveOwnedSession、full_assets、preparation_lifecycle、PetSummon、PetRecall、cross_entry_pets及原decode_update。未运行run/main、未访问网络/HTTP/SQL/账号/服务，也未启动浏览器或修改产品；本报告是本轮唯一文件产物。

## 真实动作及重试边界

候选仅允许7个POST路径：login、characters/select、pets/summon、move-members、pets/recall、resync、logout。guard在所有POST上先查路径与历史重复，底层OwnedSession再查armed精确body、UUID唯一、同源和源文件指纹。请求在dispatch前记账，未知结果不重新放行。正常动作序列为：选角、208 pocket1→active0召唤一次、正常Digit5+可见保存按钮、刷新零POST、再次Digit5、至多一次subset、召回first-empty1、一次resync、退出；刷新确实在移动前。

移动候选仅12个有限goal；每人local和reported native路线最多4步，target不是reported C，local非零步，原interior检查及当前活怪C/T六格排除保留。commandSelected经过正常产品入口，截获POST重新规划并精确核body，不直接循环单成员接口。正常分支write预算只能增加8D、73、74、8C各一次；后续fresh resync只允许64/69。没有18/98、7A、72、道具、复活或经济入口。没有安全目标时不替换路线或循环尝试，沿原范围只做一次召回/resync/logout。

出现异常后跳出整个业务try，finally只尝试一次normal logout；不会自动召回、移动补发或再次resync。若召唤、部分移动、召回后失败，208可能保持active或会话已自动恢复到另一epoch，脚本保留失败供root处理，不声称修复成功。这与任务给定失败边界一致。

## 生命周期与资产保存证据

召唤使用原PetSummon(1,0)，实际8F+BC重放；召回使用原PetRecall(active0)并检查first-empty1及53→8E→67完整链。完整before/after lifecycle、receipt、代次、revision、retired清空、raw控制包计数与send_delta均核，没有合成67、伪造到达或凭后继重登补确认。

full_assets补回完整owner stats（含MP）以及44、synthesis techniques。跨entry六个口袋宠走growth.q.cross_entry_pets；已确认该私有q模块被growth包装为cross_pets，但六口袋布局会立即回到原original_cross严格比较，所以不会意外走旧active0宽例外。原120B只允许已有96..99时间字节变化，所有功能字段继续相等。within-entry非目标完整行精确相同；选中宠转移只允许已有raw reducer证明的placement/budget/duration变化，14项stats仍精确。

移动成功陈述区分HTTP written_slots、原75/76目标/原C、current generation/request_id与local completion；移动76的position_valid=false不被伪装成静止。fresh resync后验证原66实际cell等于移动后owner target，并再次验证六口袋完整资产。save_claim始终false、最终status仍requires_root_review；没有把“六口袋恢复后资产和主人位置保存”泛化成所有active-pet跨entry持久化。

两个明确证据限界：

- 本次可见保存的是默认组5值[0,1]，且检查localStorage字节留存、刷新零POST、默认current=all及再次数字选择。它证明这次本机值保留和正常入口；不额外证明非默认模板的反序列化/身份隔离，也不声称真实浏览器Ctrl+5已验证。现review对此无扩大声明，无需为本次加游戏动作。
- 唯一75/76或资产精确比对若被合法自然后续包/回复覆盖而失败，脚本会保守停下，不应修改结果或据此自动重试。当前排除集合只有owner+pet0之外的成员，正常为空；不能将空集合检查宣传成另两只active宠的真实不受影响证据。

## 会话所有权与关闭

exact核epoch、retry、previous close、无handoff，online还核当前角色/类型和zone_connections==1。登录只能来自root冻结offline前像；选角只能是该次selecting上下文。resync将唯一预期recovery设为epoch+1/retry+1和原roles完整close；新状态必须精确匹配才替换owned_context，不能广泛接管任意新epoch。

normal close先检查本次历史没有logout，固定一次空body logout；只有最终epoch+1、retry不变、world/pending清空、ready false、zone_connections0、精确roles/last_close全部成立才owned=false和ended_offline=true。已发送未核实logout在finally保留SentLogoutUnverifiedNoRetry，不重复写。新epoch或意外retry不会被旧清理当成自己的上下文关闭。由此可能留下非当前owned上下文供root处理，是保护新连接的预期限制。

## Root修正复核

1. 原交付将BASE_SHA当压缩文件SHA，正确.json.gz输入会在登录前被拒；root现先核传入文件SHA，再解压核原报告SHA，rootproof继续绑定原报告。独立读取确认：压缩文件 `c20f8ee4779782240dc86094dc9f14dba4f8ee81944a0c8316046d2ab7fcc41c`；解压原报告 `d0195da9ea6df30fd128f609682464497f7f500aa71e4b95b59eeb20c7fa13fb`。
2. original_owner和preparation_lifecycle均使用snapshot.bridge_ms上界；生命周期和移动证明使用完整(before.bridge_ms, after.bridge_ms]区间，而非单独len(rows)偏移，避免漏掉冻结before之后、写前到达的实际变化；epoch另行过滤。
3. reload先等待window.worldPreview.live.get、MemberUI、PetUI对象存在，再等ready/current all，避免模块尚未初始化的旧race。
4. 每个非logout POST检查lease_expires；logout仍允许过期但必须通过脚本/lease固定摘要和精确owned上下文。
5. runtime manifest SHA、backend/driver完整源pin和actual web asset hash/bytes均核；PID/loaded commit仍明确为root attestation，脚本没有伪称OS进程独立核验。

## 本次实际执行的纯离线检查

- Python -B编译及隔离import原稿/最终root候选；不调用run/main：PASS。
- 固定7个allowed POST paths：PASS。
- 原actual705 final_assets的scope和完整六口袋cross-entry自比较：PASS。
- 修改owner MP、208 MP、protected278 MP、其它宠HP四种前像分别被完整资产检查拒绝：PASS。
- 使用实际SubsetSession.close方法、替换为纯内存write/wait（不创建浏览器/网络）的close probe：精确最终态释放owned并标记ended_offline；错误epoch/错误retry均拒绝且不标记成功；再调用close不会第二次写logout：PASS。该probe证明方法控制逻辑，不代替实服正常关闭证据。

未运行任何实际动作，未声称subset移动/召回/保存/关闭在当前服务成功。完成审查后停止。
