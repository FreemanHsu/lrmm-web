# T656：合成技巧的独立入图消息与实际成长校验

2026-12-08，基线6d5fad5；工作树t656，分支codex/t656-synthesis-technique。只新增纯模块、专项、有限研究工具/归档与本记录。没有修改entry.py、standalone、web或共享执行模型，没有任何SQL、实服、API、Chrome、进程、配置、凭据、缓存操作。旧原资料只读；交付待root接线验收，不是合成功能或保存已完成。

## 最小问题已收束

**合成技巧前像不在66的106B角色record中，而在独立22B消息：`44 0A exp1:u16LE ... exp10:u16LE`。** 每个经验对应协议索引1..10，`body[2*skill:2*skill+2]`。数组零基位置为`skill-1`，不能补造索引0经验。完整A3的skill字段必须等于当前C2，并属于1..10；C2=0的查询结果可原样显示，但不是可执行技巧槽。

此前猜测的record79..96从`hero+0x9c`复制，与`hero+0x18aa4`技巧结构不同。T396已有来源，本次只取72B相关窗口确证排除，不为66增加猜测数组。

## 双端最小证据

新归档`docs/evidence/t656-synthesis-technique.json`含8窗口共809B与2个Windows分发表项；来源四文件SHA沿research_inventory固定值，创建归档时已逐一核对。所有必要原字节/汇编和历史源引用都跟踪，不依赖子树var。

- 原服`XHERO::SendMixSkillInfo@0809c0c0..0809c1fe`写opcode44、count10，随后依次把`hero+18aa6,18aa8,...18ab8`作为十个AddWord发送。不是从18aa4起发11个值，也没有逐行skill字节。
- `ZC_CLIENT_DATA::SendInitData@080b4653..080b466c`在初始4A和46之后调用上述函数；66是较早的独立消息。root需在新entry等待真实44，不能由66已到就宣布技巧完整。
- Windows两级dispatch44→414849→402750。handler读取count、以每次ExtractWord将经验写到`0x896ce0+12*i`，i从0开始，配置指针限制最多10行。当前固定原服永远发送10，纯模块因此只接受exact22B/count10，不接受任意count扩展。
- Windows A3→414b46→4134a0，取skill后先减1，负数或>=10不更新技巧；合法值读取实际u16经验写`0x896ce0+12*(skill-1)`。与44的存储位置逐槽一致。
- `GetMixSkillLevelByLevel@0806aee0..0806af68`可返回0..10；上下限外返回0，合法配置区间返回1..10。本任务不猜配置阈值、技巧升级等级或显示百分比。
- 复用原T646两个归档窗口（JSON记录原SHA，不重复完整研究）：`GetMixSuccessRate@080cb363..080cb390`用结果物种baselevel求技巧索引并返回；MixCore以该索引读`hero+18aa4+2*skill`，成功+2、失败+1、封顶9999，再把同一实际字段发A3。成功比较上限9997，失败9998；并不是无条件可见经验增加（9999保持9999）。

本次归档SHA：`48808b875cd84842bef9a561f47cc0b2b8ca288bb4ff15cafba4c23dbf7bd371`。工具默认只核新归档、被引用T646窗口与历史样本；`--full-source`才核四原源和八新窗口，不重新扫描T646全部研究范围。

## 交付接口与校验边界

`gateway/pet_synthesis_technique.py`：

```python
parse_synthesis_techniques(body) -> list[int]  # exact44/0A，10项，索引1..10
validate_synthesis_technique_growth(before, body, *, expected_skill) -> list[int]
```

parser保留所有实际u16，不把>9999静默夹紧或归零。原成长路径封顶9999，但本任务没有证明所有DB装载和外部分支永远产生有效值，故超界前像只表示已观察到异常/未支持数据，不声称合法成长。执行前root应拒绝目标槽前像>9999；validator也拒绝目标旧值或完整A3值>9999。非目标原u16严格保留，函数不推测修复它们。

validator要求before为恰10项整数list（拒bool/浮点/字符串），expected_skill为1..10且与A3相同；成功实际A3经验必须等于`min(old+2,9999)`，完整result0失败则`min(old+1,9999)`。仅使用实际A3值写返回副本，不预测生成权威状态。精确3B税拒绝返回原数组副本，不填经验/不当随机失败；其他畸形包原子失败。函数不修改参数，不保存会话、不自己发包、不发布经济confirmed。

root已确认接线：world新增`synthesis_techniques:list10|None`及`synthesis_techniques_complete:bool`；新entry先None/false，收到实际44后true。候选必须当前完整44、C2索引合法和目标前像有效。写前应冻结/复核整张技巧前像；完整A3只有在当前owner+gold等证据不冲突且本函数通过后更新实际经验/发布收据。C2只是技巧索引，不提供经验前像。陌生44、变化、旧epoch/序号、部分经济结果归属与新入图屏障由adapter处理，纯函数不能证明其归属。

恢复新44只展示当前权威十槽，不补旧A3，不把旧未明收据变confirmed。正常成功/失败及中断恢复后的技巧数组一致性、数据库保存或崩溃耐久均未实测；不能以本模块通过替代这些范围。

## 历史样本、验证与清理

`tests/fixtures/entry-packets.json`固定SHA `b6231da1921141e97d115f110cf9e413300187c1eb11e3691fdaaebd148da63a`中的旧非认证44解得十个0。它证明兼容已有样本，不是当前角色新实服技巧或新的保存验证。T649真实transition-packets.ndjson完整扫描计数44为0；不能从其66猜数组，未复制/冒充新增raw。root下一次实际登录需捕获新44。

专项覆盖10槽端序、u16原值、索引0/11/255拒绝、实际C2/A3不匹配、每槽成功/失败、9997/9998/9999封顶、缺前像/错误类型、超界经验、所有截断44、错误count/尾随字节、短税拒绝与完整随机失败、畸形A3及输入不变。只有明确标出的历史44是真实，其余边界消息全部synthetic。

本次没有新增子树var产物。新归档、工具、模块和测试随提交保留；root验收集成后按里程碑规则核补丁等价和独有成果再清理，不由本任务自行删除分支/worktree。

最终验证：`python3 -B tools/research_pet_synthesis_technique.py --full-source`通过8窗口/809B、2客户端dispatch、旧44及T649无44检查；`PYTHONPATH=tests/unit python3 -B -m unittest test_pet_synthesis_technique test_pet_synthesis_execution test_pet_synthesis_execution_dispatch test_pet_synthesis_dispatch -q`通过67项/0.695s（新模块9项）。未跑整仓默认测试、浏览器或实服。最初默认沙箱禁止向专用worktree创建文件，未产生文件；随后按已授权任务路径以沙箱升级写入，无自动审批拒绝。必要产物全部跟踪；临时归档生成脚本只写已提交JSON，不是复验依赖。

## root接线与复核
954601c→5fd6474；root原四源及8窗口809B/2dispatch复验通过。独立44→world/SSE、A3实际成长→receipt及正常UI经验已接，字段见CONTRACTS。88合成相关unit1.587s通过，增加后29执行/入图/旧复活派发0.529s通过，36合成UI组通过。额外覆盖真实派发前44校验、缺44不假零、错误A3经验不confirmed、pending时44恢复、不相关A3只改当前绝对值不补旧收据。全部新增经济消息为明确离线数据，没有真实合成或保存声明。
