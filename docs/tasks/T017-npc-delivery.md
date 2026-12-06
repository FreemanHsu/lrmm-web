# T017 通用 NPC 有界协议模块交付

日期：2026-12-06。状态：有限实现完成，待主 agent 集成验收。
基线：`de4af93`；隔离 worktree：`/Users/jun/.codex/worktrees/t017-npc-protocol/lrmm-web`。
仅新增 `gateway/npc.py`、`tests/unit/test_npc.py` 和本交付单。
依据主仓库 `docs/research/npc-dialog.md` 静态研究、`docs/CONTRACTS.md` 与既有 `gateway/entry.py`，未重新验证服务端或研究源二进制。

## 交付行为

- `npc_request(npc, choice=1)`：仅接受严格内置 int，拒绝 bool、浮点和隐式转换；NPC 为 0..63、choice 为 1..65535。固定 `A6 + npc:u16LE + choice:u16LE`。choice0 永远拒绝；本地关闭由调用方处理，没有关闭发包函数。
- `npc_dialog(body)`：只接受 bytes/bytearray；A7 正文总长 4..1000、NPC 0..63；按 u8 项数读取 u16LE ID 和 NUL 结束文本，GB18030 替换解码，必须完整消费无尾部。返回 `{npc, items, text, options}`，保留正文 ID、全部原始项、重复和零 ID；text 为首项文本或空串，options 为后续项。允许结构合法的 count0，以及上限内的完整 u8 项数；不附加成功或可点击标记。
- `system_message(body)`：只接受 bytes/bytearray；严格 `F3 + message_id:u16LE + argc:u8 + args:u16LE[]`，argc0..10、精确长度。只返回 `{message_id, args}`，不发明文案，不关联 NPC、请求或业务结果。
- 模块仅依赖标准库 struct，不导入 entry/settings/client，不读取配置、资源缓存或服务器状态，方便主 agent 将 entry 的旧 npc_dialog 改为导入而不产生循环依赖。

## 离线验证

环境：本地 Python 3.14.4，设置 `PYTHONDONTWRITEBYTECODE=1`。所有测试均为离线；没有连接游戏、启动服务、登录、角色操作、控制台、SSH、数据库或缓存改写。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_npc.py -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_entry.py -v
```

结果：新协议 19 tests OK；既有 entry 7 tests OK。新测试只读取已提交的 `tests/fixtures/transition-entry-fixture.json` 中历史 A7，其他向量为合成数据。

覆盖：请求两 u16 小端与边界、严格类型、全部合法 NPC 的 choice0 拒绝；历史菜单及其每个截断位置；首 ID、非序号 ID256、重复/零 ID 和空文本；0/1/255 项；GB18030 中文、四字节字符和错误替换；1000/1001 总长度；坏 opcode、非法 NPC、短头、截断 ID、缺 NUL、count 不符及尾数据；F3 argc0/10/11、message_id/参数小端、全部截断及额外尾部。

## 未覆盖与集成边界

未修改 entry、standalone、UI、已有测试或公共状态。既有 entry 测试通过只证明旧代码未受影响，不代表新模块已完成公共集成。主 agent 负责导入替换、会话 epoch/pending、选择策略、只读脚本启用、系统提示路由、浏览器和实服验收。空 A7 不代表成功；重复或零选项不能由本模块自动启用；收到 F3 不证明任何请求成败。

## 工作树指纹

- `gateway/npc.py` SHA256: `5abbafae9990a86144718d3a15c5fa694bc76876a7fdf3b18524ba34d8216d05`
- `tests/unit/test_npc.py` SHA256: `ebaca15790266d16ff3a2dc293674ea187092dac5878802c5f5ced9db3a67152`
