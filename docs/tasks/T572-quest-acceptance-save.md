# T572：任务1日志与隐藏开关的限定只读存档观察

只新增 `tools/check_quest_acceptance_save.py`、纯测试与本记录；基线a5e6602。没有修改生产代码、共享console、DB或服务器。复用T569真实领取/缺珠拒绝/新43恢复与正常offline168/retry1，固定三份已归档证据SHA，并绑定root核验。这里只准备工具，实际SQL仅root可执行。

## 有限查询与结果含义

同一新console内固定5条SELECT：u_hero唯一serial/name→owner/slot、两任务表12个选定列metadata、u_QuestLog任务1、u_hero_quest开关7/8/1000、再次同身份。角色固定1707120702/slot2/serial十进制字符串7716523971272904706；任务业务来源直接见T570，不再研究旧driver链。身份前后owner必须相同，数据查询内部以固定serial/name/slot标量子查询解析owner，不接受用户SQL或账号键。LIMIT分别2/13/2/4/2，多出一行即拒绝，不静默截断。

公开日志要求唯一task1/state1/end_count0，与T569新43状态相符；start/end时间原样观察。三个隐藏开关各自报告present/count/time，允许缺行，NULL与缺行分开，不把NULL变0。没有SQL前态，不声称switch1000增加，也不声称缺珠拒绝前后隐藏值不变。新43不补旧ACK。无背包、宠物、仓库查询，无全存档、原子快照、队列提交屏障或崩溃耐久保证。

metadata将固定表/列名映射成白名单数字tag，保留ordinal、type、unsigned、nullable；拒绝缺列/重列/错误类型。时间仅datetime/timestamp，当前UNIX_TIMESTAMP结果可NULL，不猜零日期和时区。旧共享帧解析会将任意非数字文本置None；本工具只在新remote模板中替换单元格解析：字面NULL→None，有限整数→精确Python int，其它文本立即受控失败、正常退出可证明时退出，不派发下一查询。serial输出为字符串，u64不经过浮点。共享传输代码保持原样。

## root执行与lease

先集成提交，再由root离线取当前digest；不能用子任务提交号代替集成后的当前HEAD：

```sh
python3 -B tools/check_quest_acceptance_save.py --print-source-digest
python3 -B tools/check_quest_acceptance_save.py \
  --source-commit "$T572_COMMIT" --source-digest "$T572_DIGEST" \
  --root-lease "$T572_LEASE" --root-lease-sha256 "$T572_LEASE_SHA" \
  --setup-doc "$T572_SETUP_DOC" --output var/t572-quest-save-01.json \
  --read-only --exclusive-root-lease --gateway-stopped --preflight-only
```

实际执行仅把最后 `--preflight-only` 换成 `--execute-fixed-queries`；没有其它模式或自动重试。help/digest/preflight不读取credentials内容、registry，不联网、不建输出。源码完整Python import closure及本次证据/文档须与当前Git提交逐字一致。root须在工具外确认网关停止、没有在线角色/SQL会话、独占权有效；工具不探测进程、不调用API。

lease JSON必需字段如下（所有SHA值可从工具PINS直接核对，禁止改写真实证据）：

```json
{
  "owner": "root", "status": "active", "purpose": "T572 selected quest save",
  "character": "1707120702", "slot": 2, "serial": "7716523971272904706",
  "source_commit": "<当前完整40位HEAD>",
  "offline_epoch": 168, "offline_retry": 1, "gateway_stopped": true,
  "offline_state_sha256": "01c354aa7660e527a455be12a0b43ecc114192ba9639d73be0db72d3620c213a",
  "live_report_sha256": "ae39298cbd79be71d5f21d7e06d6c67de997233dce12b4bd116250214ee55d53",
  "root_verification_sha256": "558ad11347dfb7e925c009be3bd42aa335c21325fef72ac0ad2a7c0b30eafd73",
  "account_ref": "configured test account (not emitted)",
  "expected_end": "normal console logout then root verification"
}
```

执行前、每条派发前和结束后重核源、Git、固定offline/root证据/lease；仅实际执行读取registry，必须168ready且全文件SHA不变。派发许可前先持久记录queries_dispatched，输出新建var/t572-*.json且不覆盖已有证据。凭据仅在全部门禁后读取，输出不含凭据。正常新console登录一次，结果逐条写证据并验证后才继续；只有五条完整、匹配、正常console退出且最终本地门禁成立才能非provisional。

未知退出、部分结果或schema不符都保留失败和已派发计数，root_action_required=true，不重发。root先归档实际报告并确认console/离线状态，再明确下一次范围；不能简单以新路径重跑。lease与停止声明是root证明，不是进程锁。当前registry若已推进，必须另行复核任务边界，不能把epoch参数改成新值绕过。

## 纯测试与未实服边界

纯测试仅使用已归档T569证据与合成SQL/console包，覆盖身份/metadata/NULL/u64/重复行/当前源码门禁、未知退出及每步失败不再派发、离线模式不读registry/凭据。运行命令：

```sh
python3 -B -W error -m unittest discover -s tests/unit -p test_quest_acceptance_save_driver.py -v
```

有限纯测试8项通过，无skip；初次测试发现T569真实报告5,887,692B超过旧4MiB上限，已设本工具固定8MiB上限并重验。完整import closure与固定证据SHA也在纯测试中核对。

本子任务未执行工具实际模式、无网络/Chrome/API/SQL/进程发现、未读取凭据/config/registry/共享缓存。没有独有var产物；提交后停工。root有限验收与集成后按里程碑清理规则核补丁等价和独有成果，先归档必要实际报告再清理本树/临时分支；保留活跃/未验成果、主集成分支与main，无外推或历史重写。

## root实际01验收

root在集成5cb8426冻结源执行，一新console、五固定SELECT完整、正常logout，命令78637 exit0。27个跟踪源逐字核Git、开始结束SHA一致、12列当前metadata；两次身份同uid1/slot2/charserial7716523971272904706。实际u_QuestLog任务1 state1/start1796684025/end0/end_count0；隐藏switch1000存在count1/time0，7/8不存在。与T569新43进行中一致；没有before SQL，不能称switch1000增量或缺珠拒绝前后隐藏值不变。没有读其它资产/账号表，也没有写入。证据evidence/t572-quest-save-01.json及t572-root-verification.json。root lease released，五端口仍free，角色offline168不变。

此有限只读保存子任务已验收；完整任务采集、完成状态2及其保存仍待。树已停工无独有var，保留至当前批里程碑统一安全清理。
