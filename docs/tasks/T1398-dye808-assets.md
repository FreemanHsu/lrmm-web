# T1398 · 普通808闭合资产守卫

基线 `728c8474cbe9698b525b10849a1eaf10084773a0`，独占分支 `codex/t1398-dye808-assets`。适用AGENTS实际检查：上级 `/Users/jun/.codex/AGENTS.md` 为空；仓库及tests/docs无另设AGENTS。依据T1396、T1385、当前CURRENT/CONTRACTS及T1392前件；仅拥有资产helper、其unit、本task和独占var。

## 实现

沿现 `Dye807Assets(fresh,rows,*,prepared=False,item=807)` 与两个proof的keyword `item=807`，只接受真int807/808。prepared只807。808固定初始111、色23017、GP7982724、无808，旧807初态和prepared13来源不变。808两entry/300秒/12move、normal shop open→buy→close→dye→resync，移动仅在shop前，不NPC283/切图或其它业务。原动态首空槽和完整八字段按真实85，不能硬编码13。

购买继续真实OrdinaryPurchase/当前完整9C/税100/正报价≤500/唯一85→BE，染色继续真实DyeItemUse/FC22176+源85清槽双顺序。proof必须绑定完整实际请求与原公开收据；新entry不能补缺失旧ACK。恢复重放实际完整66/67/68/43/44/4A/46，六宠raw、owner/BD、strict duration、原包前缀与代次守卫保持。

计数仍仅过滤已证None空heartbeat，并核真int/非负/同连接单调与时界；808预算11、300秒，仅完整恢复新连接reset。其它send opcode严格。没有新认证、transport、driver、provider或cache。

## 检查记录

- `var/t1398/old-01.log`：改helper后旧13项首轮通过。
- `dependency-missing01.log`：19项中4项808购买组合因真实provider尚未交付为None而错误；完整保留，不能称产品回归或用stub绕过。其余15项通过。
- `check_compatibility.py`：旧807完整/已购prepared各两种真实FC/85顺序，共4模式完整proof和恢复输出canonical逐字同；结果和SHA见compatibility.json。
- 新6组覆盖闭合ID/初态、动态首空13/19、完整双proof/恢复、缺包/错旧模式/完整expected、12/13移动界/300秒/禁NPC/非法顺序、heartbeat与全资产/报价反例。新轨迹明确synthetic，以原历史849形状生成；不称808实际。

T1394配置由root独立实际查询，完成事实不等于本子任务游戏验证。冻结provider逐字复制到独占 `var/t1398/provider/`，源SHA `9398d2f80bb24137aafc6c86ce0fd4d8949181904d04c1dd031a7d319ded3526`；组合runner先按该SHA显式导入真实模块，无stub，不改本树产品文件。`combined-01.log`首次19组中1失败是测试误猜占13后的首空为14，原完整库存实际首空19；只改测试预期，并让808夹具选择重复目录中首个wire槽0与正常flow一致（807仍原槽1）。`combined-02.log`新6+旧13=19全部通过；compatibility02四模式完整输出仍同。未因依赖提交再机械重跑。

最终helper SHA `5503c71ddd1b80a05978a61091b2ade32ce62b52cd87cb795d4b2c4a9b29c81d`；unit/fixture SHA `db44d6967ef226438a81deb12c8d544f920b72320511fd24f793a93e84a7f794`。两文件冻结后通知root和T1399只读副本组合，之后仅文档/manifest/提交。原entry_proof/current/interval/heartbeat相关7函数AST保持；git diff --check通过。副本、原源码、首次失败和全部日志SHA见var/t1398，不提交依赖副本。原807 failed、所选保存、全局活动宠vital债均保持；无网络/SQL/浏览器/登录/服务/凭据/主库源码或共享缓存操作。
