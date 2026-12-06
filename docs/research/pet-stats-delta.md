# T125 · 主人宠物 BD 单属性增量

2026-12-07，分派基线 `78c1e40`。有限静态核验与纯离线实现，未接入网关。仅使用 T103/T116 固定白名单四源，没有读取配置、凭据、system.dat 或其它版本二进制。

## 已确认布局

主人宠物 BD 正文严格 **5 字节**（含 opcode，不含外层包头）：

|正文偏移|类型|含义|
|---|---|---|
|0|u8|0xBD|
|1|u8|主人出战槽 0..2；这是主人槽，不是口袋槽或实体 ID|
|2|u8|属性索引 0..13|
|3..4|u16LE|该项属性的绝对新值，不是加减差值|

BD 不包含完整14项属性、synergy、equipment duration、serial、请求ID或新的67记录。角色 kind3 与远端 kind4 不属于本 codec；kind4 在客户端另读一个 u16，不能因此把主人宠物 BD 放宽为7字节。

### 客户端消费与分派

分派表 `C:415024+BD` 得到 `0x61`，`C:414e3c+4*0x61` 指向 `414cd1`，后者调用 `40e080`。

`40e08c/40e097` 依次调用 `4516c0` 读两个 u8，`40e0a0` 调用 `4516e0` 读 u16。`40e0ab` 检查 kind≤2，`40e0af` 检查 index<14；`40e0c2/40e0d5` 调用 `41bf60` 取得主人出战对象，`40e0dd` 将 u16 写入 `object+0x160+2*index`。这是 T116 中67/BC共用的14项属性数组；HP=index10，maxHP=index12。客户端这里没有加法、synergy或装备写入。

`41bf60` 先限制槽<3，并检查对象存在标记；未知对象不更新。`40e107..40e10d` 的 kind4 分支才额外读取 u16。`4516c0` 前进读指针1字节；`4516e0` 在x86上原样读word并前进2字节。

### 服务端构包交叉核验

`Z:XBATTLE_HENCH::SetAsyncSTS(unsigned char,unsigned short)@80931c0`：

- `80931ed` 把给定值写入 `B+0x62+2*index`（B是出战宠物内部基址）；与 T116 的BC数组一致。
- `80931f2..809320d` 清包并 AddByte(0xBD)。
- `8093212..8093221` 从 `B+0x11` 取出战槽并 AddByte。
- `8093226..8093231` AddByte(index)。
- `8093236..8093244` AddWord(value)，随后直接发至主人 `AddTo_ZC_SendQ@8093269`，无追加字段。因此正文是1+1+1+2=5字节。
- `AddWord@80cd460` 直接写x86 word并把长度加2，确认LE。服务端对index10/11先按最大HP/MP夹值；客户端模型只保存已经收到的绝对值，不补本地夹值，也不自行改其它属性。

## 来源与机器码

先运行 `python3 -B tools/research_pet_conversion_fields.py --sources`，四源SHA、26个既有映射锚、BC分派及内存损坏负向验证均PASS。再读取上述固定函数范围，按既有 `research_inventory.virtual_read` 的PE/ELF映射核验下列BD锚。所有地址为VA。

|源|固定路径|SHA-256|
|---|---|---|
|C|`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|D|`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
|Z|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`|`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`|
|A|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm`|`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`|

|源|VA|12字节机器码|
|---|---|---|
|C|0x00414cd1|68b05d5300e8a593ffffe90e|
|C|0x0040e08c|e82f3604008bce8844240ce8|
|C|0x0040e097|e8243604008bce8ad8e83b36|
|C|0x0040e0ab|3c02773d80fb0e0f839e0000|
|C|0x0040e0da|0fb6cb6689bc48600100005f|
|C|0x004516e0|33d2668b91e41500000fb7c2|
|Z|0x080931ed|6689745f62c7042480e92408|
|Z|0x080931fe|c7442404bd000000c7042480|
|Z|0x08093212|0fb64711c7042480e9240889|
|Z|0x08093226|895c2404c7042480e92408e8|
|Z|0x08093236|0fb7c689442404c7042480e9|
|Z|0x08093244|e817a203008b5df4c7450c80|
|Z|0x080cd46f|668954080666830002c9c38d|

可从repo根目录复验本报告全部13锚及BD分派；仅读固定四源，不执行原二进制：

```python
import re, struct, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, 'tools')
from research_pet_conversion_fields import SOURCES, verify_sources
from research_inventory import virtual_read
data = {name: path.read_bytes() for name, path in SOURCES.items()}
verify_sources(data)
rows = re.findall(r'\|([CZ])\|(0x[0-9a-f]{8})\|([0-9a-f]{24})\|',
                  Path('docs/research/pet-stats-delta.md').read_text())
assert len(rows) == 13
for source, address, expected in rows:
    name = 'client' if source == 'C' else 'server'
    assert virtual_read(data[name], int(address, 16), 12).hex() == expected
client = data['client']
index = virtual_read(client, 0x415024 + 0xbd, 1)[0]
branch, = struct.unpack('<I', virtual_read(client, 0x414e3c + 4 * index, 4))
code = virtual_read(client, branch, 10)
assert index == 0x61 and branch == 0x414cd1
assert code[0] == 0x68 and code[5] == 0xe8
assert branch + 10 + struct.unpack('<i', code[6:])[0] == 0x40e080
print('Four source SHAs, 13 BD machine anchors and BD dispatch: PASS')
```

## 纯模型约束与未验证范围

`PetView.updated_stat(index,value)` 仅接受active视图、严格非bool原生int index0..13/value0..65535。返回新投影，revision+1、provenance=`stat_delta`，只替换对应stats项及同步hp/max_hp派生；origin、synergy、budget、装备等不变。保持原stats_current：已有67/BC完整基线可以继续为true；转换造成的false不会因一个或全部14个独立BD升级为true。没有将BD当全量刷新或同步完成屏障。

`PetLifecycle.apply` 将BD与BC同样路由至当前active或其retired预像，保持generation。retired上的更新是T122保留最新源投影的本地策略，**不是实服已经观察到53后BD的声明**；原客户端存在检查与53实体/预像细节不扩展为新的网络时序保证。后续8E、8F继续继承最新投影；未知源拒绝，不能把口袋相同槽当作active。错误、旧epoch/序号维持原子零变更。

现有 `standalone.py` 的BD路径接受5或7字节并就地更新旧字典；本任务只读检查，未改接线。纯模型测试使用合成向量，无实服、HTTP、SQL、浏览器、包捕获、发送或存档验证。槽复用后新收到但实属旧代的BD仍无法凭包内信息辨认；调用方提供的epoch/sequence仅防已识别的旧接收序列，不能当服务端serial。主人BD不支持直接更新口袋；未实现其他actor布局。
