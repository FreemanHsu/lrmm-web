# T396：入图角色 free_points 的有限离线确认

2026-12-07；主任务基线 `dfb05fc`。仅静态读取原文件、既有报告和非认证包；只新增本文，不修改生产代码、fixtures、缓存或既有报告，不访问实服、SQL、凭据或进程，不提交。

## 结论与实施输入

**已确认：1707 网络 `66` 的 106 字节角色 record，零起始 `record[97:99]`（`+0x61`）是与 `BC 03` 对应的自由属性点，类型 `u16 little-endian`。** record 从解密 body 的偏移 7 开始，因此等价于 `body[104:106]`；注意这不是当前 nickname 所用的 `record[104:106]`。

主 agent 后续可以在 `gateway/entry.py::map_entry` 的 player 投影增加 `free_points=int.from_bytes(record[97:99], 'little')`。原有 `Reader.take(106)` 已覆盖字段边界；不要用默认 0 代替真实读取，也不要使用 `record[79:81]`。本任务未改解析器，保留 root 冻结 loaded `2f19f85` 的保存/重登验证安排。

## 原服：入图与 BC03 同一个来源

沿用 `docs/research/core-entry-barrier.md` 的实际调用链，`SendInitData@080b4443` 调 `XHERO::MakeMyInfoPacket@080b4240`；该函数 `080b4267` 调 `MakeHeroPacketData@080b4110`，随后按顺序写 opcode66、tick:u32、entity:u16，再于 `080b42ba..080b42c9` 将所构造 record 以 **0x6a=106 字节** AddStruct。

在 `MakeHeroPacketData` 内，`ebx=XHERO*`、`esi=record*`：

```asm
080b419f movzx eax, word ptr [ebx + 0xb6]
080b41a6 mov word ptr [esi + 0x61], ax
```

在 `XHERO::SendRefreshSTS@0809de00` 内，先写 `bc 03` 与 `0x1c=28` 字节 stats，之后：

```asm
0809de9d movzx eax, word ptr [ebx + 0xb6]
0809dea4 mov dword ptr [esp], 0x82509c0
0809deab mov dword ptr [esp + 4], eax
0809deaf call XPACKET::AddWord@080cd460
```

因此 BC03 的 `body[30:32]` 和入图 record+97 有直接的同源字段证据。`AddStruct@080cd3b0` 经 `080cd3db` 调 memcpy 原样拷贝，`AddWord@080cd46f` 直接写 x86 word，未交换字节，确定为 LE。

`record[79:97]` 是另一段：`080b41e1` 设置目的 `record+0x4f`，`080b41f3..080b4212` 将 `XHERO+0x9c` 起的 18 字节拷入。这足以排除“stats 后紧邻即 free_points”的猜测；本任务不扩展这 18 字节的业务含义。

## Windows：入图与 BC03 写入同一客户端字段

直接读取 PE 的两级分发表 `00415024[opcode] → 00414e3c[index]`：66→`00414975`→`0040c2f0`；BC→`00414cc2`→`00403180`。

66 handler 在 `0040c353/0040c35f` 读取 tick/entity，`0040c37f..0040c388` 通过 ExtractStruct@00451760 读取 0x6a 字节到局部 record。`0040c3e2..0040c3fa` 按原顺序复制 26 个 dword 加一个 word（106字节），以值参数传给 `0041b7f0`，`ecx=this=0x891770`。

`0041b800..0041b81e` 将值参数复制到局部 `esp+0x10`；相关读写期间栈已平衡，随后：

```asm
0041b8c2 mov cx, word ptr [esp + 0x71] ; 0x71-0x10 = record+0x61
0041b8d5 mov word ptr [ebp + 0x312], cx ; ebp=this
```

BC handler 的 kind3 分支 `004031b6`，先在 `004031ba..004031c3` ExtractStruct(0x1c) 至 stats@0x891a54，再：

```asm
004031c8 mov ecx, edi
004031ca call 0x4516e0               ; ExtractWord，游标推进2
004031cf mov ecx, edi
004031d1 mov word ptr [0x891a82], ax
```

`0x891770 + 0x312 = 0x891a82`，入图与 BC03 落到**同一 Windows 字段**。ExtractWord@004516ec 也是直接 x86 word 读取，ExtractStruct@00451781/00451788 原样复制，无字节交换。双端互证闭合，调查在此停止。

## 样本边界

- 固定历史 `tests/fixtures/entry-packets.json` SHA256 `b6231da1921141e97d115f110cf9e413300187c1eb11e3691fdaaebd148da63a`：唯一66正文长120、record长106，`record[97:99]=0000`，解得0。该66正文 SHA256 `9b43e062efd9cddc3ca04d685a0f38cfb6fb8058002cda528016195137d0ef72`。这是旧固定样本，**不是本次重登实测**，零值自身不能用于推断 offset。
- `docs/evidence/t392-equipment-live-02/root-equipment-packets.json` SHA256 `7587ddc3f9baf3ae9edd9995db5d48006fd235cbdf8fddc419f82aeab9762801`：两条BC03均长33且 `[30:32]=0000`，没有66。不能据此补造 T392 入图字段或证明本次恢复已通过。
- 本任务只确认字段布局及同义性；非零自由点解析可由后续离线合成回放区分相邻字段与端序，合成结果必须单独标注。重登恢复结果仍以 root 已安排的实际检查为准。

## 可复验源及精确机器码

已读 `docs/research/equipment-basic.md`、`tools/research_equipment_basic.py`、`docs/research/core-entry-barrier.md` 及其源索引，使用 `tools/research_inventory.py::virtual_read` 读取下列 PE/ELF VA。四个源文件此次均重新 SHA256 校验通过，与既有 pin 一致：

| 源 | 本地路径 | SHA256 |
|---|---|---|
| client | `/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe` | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| server | `/private/tmp/lrmm-growth.eTFN7n/ZoneServer` | `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` |
| client_asm | `/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt` | `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` |
| server_asm | `/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm` | `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea` |

关键机器码存本文，避免仅依赖临时目录。地址为虚拟地址而非文件偏移：

| 源 | 起始 VA | bytes hex |
|---|---|---|
| server | `080b419f` | `0fb783b600000066894661` |
| server | `0809de9d` | `0fb783b6000000c70424c009250889442404e8acf50200` |
| server | `080b42ba` | `c74424086a000000895c2404891424e8e2900100` |
| server | `080cd46c` | `0fb708668954080666830002c9c3` |
| client | `0040c37f` | `6a6a8d44243c508bcbe8d3530400` |
| client | `0040c3e2` | `83ec6c8bfcb91a0000008db424a4000000f3a5b97017890066a5e8eff30000` |
| client | `0041b800` | `b91a0000008db424840000008d7c2410f3a58944247c8b450033db538bcd66a5` |
| client | `0041b8c2` | `668b4c24718985c0020000668955108d44241066898d12030000` |
| client | `004031ba` | `6a1c68541a89008bcfe898e504008bcfe811e504008bcf66a3821a8900` |

复验时先比较源 SHA，再 `virtual_read(blob, VA, len(bytes.fromhex(hex)))` 比较上述 bytes。样本仅使用标准库读取 JSON，`bytes.fromhex(row['data'])` 后按上述 body/record 相对偏移读取；无需认证或运行游戏。

在仓库根目录执行以下命令，可重验四源 SHA 并只提取表中九个最小机器码窗，不写缓存或产物：

```sh
python3 -B - <<'PY'
import hashlib
import re
import sys
from pathlib import Path
sys.path.insert(0, 'tools')
from research_inventory import (
    virtual_read, HASHES, CLIENT, SERVER, CLIENT_ASM, SERVER_ASM,
)
sources = {}
for name, path in [('client', CLIENT), ('server', SERVER),
                   ('client_asm', CLIENT_ASM), ('server_asm', SERVER_ASM)]:
    sources[name] = path.read_bytes()
    digest = hashlib.sha256(sources[name]).hexdigest()
    assert digest == HASHES[name], (name, digest)
    print(name, digest)
report = Path('docs/tasks/T396-entry-free-points.md').read_text()
rows = re.findall(r'^\| (client|server) \| `([0-9a-f]{8})` \| `([0-9a-f]+)` \|$',
                  report, flags=re.M)
assert len(rows) == 9
for name, va, expected in rows:
    actual = virtual_read(sources[name], int(va, 16), len(bytes.fromhex(expected)))
    assert actual.hex() == expected, (name, va)
    print(name, va, actual.hex())
PY
```

Root实施：重验上述4源SHA及9机器窗，entry.map_entry加入record97:u16LE真实字段。8个entry测试通过，包含非零/65535/端序/邻79与nickname隔离；T395实际66离线回放0。运行PID80279仍loaded2f19f85，不能将离线回放写成新代码实服执行。

后续root默认回归3231Python/102.246s+全部默认Node/地图/轨迹通过，无资源跳过；docs/evidence/t396-regression.json。仅关闭自有offline54旧网关，正常启动85268/父85261/session55913，loaded ec29cd8/76Python指纹相符，fresh offline54/close null；尚未在新进程入图。
