# T1068 root两主缺口修后复验

本次外壳SHA96e90887326ee0b21543df68b8de402de1b72798aa66919935fa8178bfffbe34。原review-01及preparation-01反例均保留。

结论：原两主缺口已在本次有限外壳探针中补齐；还有一项准备材料关闭字段自洽校验建议修补。尚未集成T1067，未认定整个准备实服流程已通过。

## 原六反例已拒绝

preparation_probe_recheck.py补全实际current/party_motion所需合成就绪字段，调用真实RootOwned.guard+OwnedSession.guard。基准继续派发；前一recall pending、unconfirmed、global pending、源C!=T、source.position_valid=false、inventory_operation pending全部abort，不调用continue。日志preparation-02.json；不是靠缺fixture字段误拒。

## 确认回调与下一只

recheck_details.py实际构造PetLifecycle/PetRecall，依次应用53→8E→完整67并由原reducer返回confirmed；将真实public字段加status作为宿主收据。root confirmed回调核最后已派发ID、active_slot/source_generation/epoch/kind后释放，下一slot正常prewrite通过。

错request_id、source_generation、active_slot、epoch、kind、status及prior_session七类回调均拒绝，confirmed_recalls不前进。前序requests ID必须和confirmed_recalls完全一致，不能凭HTTP返回或源消失开始下一只。

## 准备材料与fresh映射

临时目录内生成完整固定路径report/audit及实际SHA，调用原preparation_baseline。正确材料返回唯一8口袋ready_for_close；错路径、report/audit SHA、failed状态、不同offline epoch、活动宠混入均拒绝。

实际RootOwned.npc300_boundary('fresh')调用原tree_handoff_flow.asset_observation：8份完整120B口袋PetView构成相同准备末态和新entry时通过并记录preparation_entry_mapping；fresh gold增加1则拒绝，未产生mapping，不授权后续导航。阶段采用前像SHA、原audit及离线链；route preflight和每笔非cleanup写前重复读取校验。新main保存preparation_ready_for_close并按phase分别判返回码。

四组定向test均通过，含多子例，见details-02.log。source/lease与外部I/O在必要边界mock；PetRecall reducer、current/party、root最终guard、callback、材料读取/SHA及tree资产比较均为实际代码。

## 仍需补的材料自洽门

preparation_baseline只把terminal的mode/phase/epoch/retry/world/pending/transport与offline比较，没有核connected/ready/latest，也没有要求prepared.ended_offline=true。terminal-flags-02.json确认：原report terminal.connected=true、ready=true，而root offline二者false，当前仍接受。

建议明确要求terminal是mode standalone/phase offline、connected=false/ready=false/world=None/pending=None/latest=[]，prepared.ended_offline=true，并将这些字段与实际offline核同。这不指实际准备已发生异常；是为了拒绝与normal_close_verified声明相矛盾的输入，符合本次正常close材料门。外部root audit仍负责原包链和实服事实，不能用上述schema检查代替。

未修改root/task源文件，未运行组件/main/preflight/HTTP/SSH/实服/凭据/服务。所有产物在/private/tmp/t1068-review，原失败未覆盖。
