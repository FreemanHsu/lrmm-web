# T404：加点期间的角色经验/等级通知

2026-12-07；T399的有界补充，仅新增本文，无其它文件修改或提交，无网络/实服/SQL/凭据/进程/缓存操作。原四源SHA本次重验通过；不调查经验公式、宠物成长系统或所有升级来源。

## 足够解除阻断的结论

角色自身经验通知是 **B6 03，10字节**；等级/自由点/属性全量通知是 **B8 03，50字节**。原自然升级走B8，不要求伴随BC。**正在等待BB单点结果时，任何B6/B8 source=3都应使当前分配结果归因失效，转conflict/unknown并按既有受控恢复，不自动重发。** 同值B6、同等级B8也不能直接忽略。

无需完整经验系统或经验公式即可做上述防误认。若暂不实现B8状态更新，则非pending时收到B8不必全局断线，但必须锁存“成长上下文待同步”，禁止以旧level/free_points/stats创建下一次BB，直到新66重建或实现已验证的完整B8投影。否则仅pending钩子会漏掉“先升级、后点按钮”的旧前像问题。

## 最小精确布局（解密正文，均little-endian）

| opcode/长度 | 字段与body偏移 | 原端来源 |
|---|---|---|
| `B6 03` / 10B | source=`[1]`；当前累计经验u64=`[2:10]` | `XHERO::SendRefreshExpPercentData@0809cb10`；写B6、3、AddStruct(hero+34,8)。名字含Percent，但线上发送的是完整u64，不是百分比 |
| `B8 03` / 50B | source=`[1]`；level:u16=`[2:4]`；free_points:u16=`[4:6]`；本级经验基线:u64=`[6:14]`；下级经验阈值:u64=`[14:22]`；stats14*u16=`[22:50]` | `XHERO::SendLevelUpData@0809db60`：20B成长头，再28B实际stats。没有当前经验字段、budget字节或事务ID |
| `BA 03 actor:u16` / 4B | source=`[1]`；裸actor=`[2:4]` | `XHERO::AlarmLevelUp@0809cfc0`，发可见邻域升级表现；可能是别人，不是自己的完整等级状态或加点ACK |

B8的20B头局部地址`ebp−1c`：hero+22(level)→+0，hero+b6(free_points)→+2，hero+44/+48→+4/+8，hero+3c/+40→+12/+16。这些经验基线/阈值分别由自然升级链的GetBaseExp/GetNextExp写入；不据此推导公式。B8 stats源hero+52，与BC的14*u16相同，亦用hero+ae/b0替换已有派生位置。原B8没有budget，不能把stats末字节或经验字段当速度；BC的整包解析器不能直接套用B8。

B6/B8 source0..2是本人出战宠物槽域，不能当角色3处理。此处只确认域隔离，不新增宠物状态解析。B6服务端宠物发送`08092a3a`取槽字节，客户端`00409105..0040911d`也按0..2分支。B8客户端同样在`004091e9`走0..2宠物分支。未知source或截断时不可猜自己/宠物；pending期间可以保守记“无法判定的成长通知”并恢复，不把它记为成功或已知业务拒绝。

## Windows互证

原两级分派`00415024[opcode]→00414e3c[index]`：

- B6：index91→`00414c77`→`00409050`。`0040906e`读source，`00409073`判3；`00409089..00409092`读取8B到`00891a38`（累计经验）。后续比较新旧u64，正增量显示提示；客户端不自行增加经验。
- B8：index93→`00414c95`→`00409140`。`00409157..00409175`依次读source、20B头、28Bstats；source3分支将stats写`00891a54`，level写`00891a28`，自由点写`00891a82`，两u64阈值写`00891a40..4f`。因此只接BC会漏掉真实升级后的level/free_points/stats。
- BA：index95→`00414cb3`→`0040dfa0`。`0040dfab/0040dfb4`读source/actor，随后按对象查找播放表现；不是原角色level赋值路径。

## 自然升级、经验与BC的实际顺序

`AddExp@080b47c0`非零经验先写hero+34/+38。未升级分支`080b47eb..080b47ee`只调用B6发送。升级分支：

1. `080b4816..080b4835`加等级并重算两经验边界；`080b483a`加5自由点。
2. `080b484b`调用Refresh；`080b4850..080b4864`把当前HP/MP设为重算后的最大值。这是原自然升级分支的明确行为，不应由加点代码模仿或本地治疗。
3. `080b486b`调用SendLevelUpData：先把B8加入本人发送队列（`0809dc58`），再`0809dc60`调用SendSkillPoint（既有46技能点）；后续11/0B发向GMS，不是浏览器Zone消息。
4. `080b4873`调用AlarmLevelUp，构造BA邻域广播；随后队伍HP/等级通知。
5. 多级升级可能循环上述步骤；最终回`080b47eb`发送B6。满级分支也可发送B6。

**此AddExp升级链没有直接调用SendRefreshSTS/BC；B8就是它的属性全量。** T399的单点链则Refresh→SendRefreshSTS/BC，不产生B6/B8。不能以“必须先见BC才可能升级”设计确认器。

根据这些同步调用和入本人队列顺序，若自然升级先于单点处理，先收到它的B8，再可能收到随后单点的BC；如果单点先处理，先BC，随后自然成长的B8/B6。这里没有真实抓包，也没有为多线程/所有其它来源作全局顺序保证。不要靠固定延迟等待或把未来所有成长事件归罪于已完成的旧操作；只在当前pending生命周期内阻止归因，终态不能被旧timer/旧epoch覆盖。B8-first、B6-first与BC-first后续新成长都应分别测试。

还有一个直接相关来源：`Q_AddAbilFreePoint@0809dd80`在修改自由点后`0809dda9`调用同一个SendLevelUpData。因此**B8不保证等级增加**；即便level==expected.level，也表示自由点/属性上下文被外部流程刷新。此证据已经足够，不继续追其所有调用者。

## 接线建议及必要检查

1. 在当前epoch/client的zone包入口、现有BC确认observer之前增加有界成长通知分类；长度与source校验成功后，B6/3或B8/3先递增角色成长revision并通知当前pending冲突。B8可按上表独立严格解析并原子更新level/free_points/stats/HP等现有派生投影，不能把B8称为加点成功。
2. 若选择最小未映射事件路线：B6/3只记录revision/并发冲突即可，无需计算经验百分比；B8/3设置growth-context-valid=false。非pending不主动断线、不清全局世界；下一次分配须先受控同步或等待正确B8解析完成。BC不含level，不能单靠后续BC解除该锁存。新66清除旧revision/失效状态并重建上下文。
3. BA仅在严格4B、source3且actor等于自己的已验证裸ID时可作为额外pending冲突信号；其他玩家BA和宠物BA不能影响自己的分配。B8已提供主要可靠通知，最小方案不依赖BA一定发回本人。不要将任意BA/46/F3视为自己升级。
4. 明确source3的畸形B6/B8或缺source在pending期间按无法确认处理，锁住本次并恢复；非pending不因尚未支持的成长opcode引入全局强制断线策略。若采用完整严格parser，其格式错误处理沿项目既有协议策略，需与仅加点钩子的策略区分。
5. 用合成正文覆盖B6长度9/10/11、B8长度49/50/51、source3与0/1/2/未知、u64高位不丢失（公开JS时用十进制字符串或明确不公开）、B8 stats与BC偏移不同、同level不同free_points、pending冲突不可再被BC确认、非pending不关闭连接但旧成长前像不能再发BB、旧epoch忽略/新66重置。无需实际消费点数或重跑地图验证来验这些分支。

本轮没有生产实现、实服升级抓包、实际BB并发验证或保存验证。已达到解除当前误判阻断的证据范围，在此停止。

## 固定源与最小机器窗

复用`tools/research_inventory.py`的四个路径，四SHA本次重验：

| 源 | SHA256 |
|---|---|
| client | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| server | `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` |
| client_asm | `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` |
| server_asm | `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea` |

VA是虚拟地址，不是文件偏移；未归档整函数或整份反汇编。

| 源 | VA | bytes hex |
|---|---|---|
| server | `0809cb26` | `c7442404b6000000c70424c0092508e896fc0200c744240403000000c70424c0092508e882fc02008d433489442404c744240808000000c70424c0092508e847080300` |
| server | `0809db6e` | `0fb743228b5348668945e40fb783b6000000668945e68b43448955ec8945e88b433c8b53408945f08955f4` |
| server | `0809dbe8` | `c7442404b8000000c70424c0092508e8d4eb0200c744240403000000c70424c0092508e8c0eb02008d45e489442404c744240814000000c70424c0092508e885f7020089742404c74424081c000000c70424c0092508e86df70200c7442404c00925088b83d0ae01000fb74002890424e8636b0400891c24e88be7ffff` |
| server | `080b483a` | `668383b600000005895348894344891c24e890d5ffff0fb7436a6683839c8a010001668943660fb7436c66894368891c24e8f092feff891c24e84887feff` |
| server | `080b47eb` | `891c24e81d83feff` |
| server | `0809dd9f` | `66018bb6000000891c24e8b2fdffff` |
| server | `0809cfea` | `c7442404ba000000c70424c0092508e8d2f70200c744240403000000c70424c0092508e8bef702008b83d0ae01000fb74002c70424c009250889442404e834040300` |
| client | `0040906e` | `e84d8604003c030f858a000000568b353c1a8900578b3d381a89006a0868381a89008bcbe8c9860400` |
| client | `00409157` | `e8648504008ad86a148d442410508bcee8f48504006a1c8d4c2424518bcee8e685040080fb03756a` |
| client | `0040917f` | `668b54240c668b44240eb9070000008d742420bf541a8900f3a58b4c2410890d401a89008b4c241c668915281a89008b54241466a3821a89008b442418890d4c1a8900b9f8739f018915441a8900a3481a8900` |
| client | `00414c77` | `68b05d5300e8cf43ffff` |
| client | `00414c95` | `68b05d5300e8a144ffff` |
| client | `00414cb3` | `68b05d5300e8e392ffff` |
| client | `00409105` | `3c0277e60fb6d069d2f80100006a0881c2206f8900528bcbe83e860400` |
| client | `004091e9` | `80fb020f87800000000fb6db69dbf8010000` |

只读复验命令：

```sh
python3 -B - <<'PY'
import hashlib, re, struct, sys
from pathlib import Path
sys.path.insert(0, 'tools')
from research_inventory import virtual_read, HASHES, CLIENT, SERVER, CLIENT_ASM, SERVER_ASM
blobs = {}
for name, path in [('client', CLIENT), ('server', SERVER), ('client_asm', CLIENT_ASM), ('server_asm', SERVER_ASM)]:
    blobs[name] = path.read_bytes()
    assert hashlib.sha256(blobs[name]).hexdigest() == HASHES[name], name
report = Path('docs/tasks/T404-growth-level-notices.md').read_text()
rows = re.findall(r'^\| (client|server) \| `([0-9a-f]{8})` \| `([0-9a-f]+)` \|$', report, re.M)
assert len(rows) == 15
for name, va, expected in rows:
    assert virtual_read(blobs[name], int(va, 16), len(bytes.fromhex(expected))).hex() == expected
for opcode, target in [(0xb6, 0x414c77), (0xb8, 0x414c95), (0xba, 0x414cb3)]:
    selector = virtual_read(blobs['client'], 0x415024 + opcode, 1)[0]
    assert struct.unpack('<I', virtual_read(blobs['client'], 0x414e3c + selector*4, 4))[0] == target
# Layout-only synthetic vectors, never sent; not proof of real level/XP.
exp = struct.pack('<BBQ', 0xb6, 3, 0x102030405060708)
level = struct.pack('<BBHHQQ14H', 0xb8, 3, 2, 5, 100, 300, *range(14))
assert len(exp) == 10 and int.from_bytes(exp[2:10], 'little') == 0x102030405060708
assert len(level) == 50 and int.from_bytes(level[4:6], 'little') == 5
assert struct.unpack('<14H', level[22:50]) == tuple(range(14))
print('PASS: 4 source hashes, 15 machine windows, 3 client dispatches, 2 synthetic layout vectors; no live operation.')
PY
```

上述命令实际执行通过；布局向量只是离线偏移核对，非新增完整解析器测试或实服验收。
