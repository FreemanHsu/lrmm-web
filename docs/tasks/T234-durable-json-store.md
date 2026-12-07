# T234 — 有界原子 JSON 存储基础

2026-12-07；root 分派基线 `378ff24`。只修改 `gateway/durable_json_store.py`、`tests/unit/test_durable_json_store.py` 和本文件。已读 CURRENT、CONTRACTS、T221 的写前耐久要求以及现有 `CreationJournal` 实现和测试；不修改创建 journal，不连接任何真实服务，不读取现有运行 journal、凭据或原项目，不执行 Git。

## 接口与责任

`AtomicJSONStore(path, validator, max_bytes=65536)` 在构造时读取和校验现有文件；文件不存在时 `value` 为 `None`，读取、解析或 schema 失败直接抛出，不能降级为空文件。路径只由程序配置提供，不得接 HTTP 输入；父目录必须预先存在且没有符号链接。构造不创建或改写数据文件；与创建 journal 相同，它会创建／加固单独的 0600 sidecar lock。

`value` 属性每次返回深拷贝，`faulted` 属性表示该实例已经发生存储故障。`write(value)` 同步完成写入，成功返回 `None`；没有重置、删除、恢复、重试或网络接口。只在两次 fsync 均完成后返回，因此调用方可以在真实业务 write 之前同步调用它，不能把此调用放到后台线程或异步队列后提前放行。

`validator` 由上层提供纯 schema 校验：必须确定、幂等，显式返回通过验证的 JSON 值或抛异常，可以进行幂等规范化。仅检查但不返回的函数会得到 JSON null，因此不属于此回调约定。存储在调用前后分别隔离 JSON；调用方、validator 返回对象及公开缓存之间不共享可变容器。JSON null 可以作为合法值，与“缺失文件”虽然都公开为 `None`，内部 CAS 仍严格区分。

存储接受严格 JSON 类型：dict 的键必须是 str，数组必须是 list；拒绝 tuple、bytes、非字符串键和循环结构，不使用 JSON 序列化的隐式类型转换。读入拒绝所有层级的重复 key、NaN、Infinity、-Infinity 以及指数溢出为非有限浮点值。读入使用有界 UTF-8，写出使用排序 key、紧凑分隔符及末尾换行的 ASCII JSON。原始读入字节以及规范化输出都受 `max_bytes` 限制；非 ASCII 文本写出后的转义字节计入上限，不以字符数代替字节数。

## 持久边界

每次构造和写入都从根目录逐层用 `O_DIRECTORY|O_NOFOLLOW` 打开并固定父目录。数据和 lock 必须是普通单链接文件；数据读取使用 `O_NONBLOCK`，不会在 FIFO 上等待。lock 通过 `flock(LOCK_EX|LOCK_NB)` 非阻塞竞争；没有等待锁或自动重试。

写入先做隔离、schema 校验和大小检查，随后在锁内重新有界读取磁盘，并对比构造／上次成功写入保存的原始 bytes。格式变化、类型变化及 validator 规范化前的变化同样触发 CAS 冲突。另一个实例的更新不会被静默采纳；缺失与字面 null 也不能互相覆盖。CAS 是当前值比较，不提供跨任意外部改写的 ABA 历史检测；业务 revision、request 历史和不可逆墓碑由上层 schema 管理。

CAS 通过后，创建唯一名称的 `O_CREAT|O_EXCL|O_NOFOLLOW` 0600 临时文件，处理完整／短写，文件 fsync 后执行同目录 replace，再目录 fsync；finally 尝试清理自己的临时文件。名称碰撞不删除已有临时文件。无第三方库，没有线程或异步 fsync。

触盘前的 schema、类型或大小错误不改变缓存，也不锁存 faulted。进入存储流程后的任何异常（包括取消类 BaseException、锁忙、CAS、读失败、临时文件创建／写入、文件 fsync、replace、目录 fsync、清理／关闭失败）都锁存 faulted，之后的 write 在任何文件访问之前拒绝。成功缓存只在整个存储流程结束后更新。

目录 fsync 失败时，磁盘可能已经显示新值；旧缓存只表示最后一次成功返回的值，不能证明磁盘仍是旧值，也不能证明业务没有发送。`faulted` 后不得重新构造实例以当作自动恢复或重试。奖励层须按 T221 对持久化不明保守封锁，不把此原语的“文件写入成功”解释成奖励、服务器保存或事务成功。

owner 必须串行处理同实例的业务操作；独立实例间有 flock/CAS 保护。文件和目录由程序控制，sidecar 锁用于协作写入者，不声称能防御具有目录修改权限的任意非协作进程替换 lock 或回滚全部历史。此边界与现有创建 journal 一致。

## 离线验证

- `python3 -B -m unittest discover -s tests/unit -p test_durable_json_store.py`：26 项通过。覆盖私有权限、深层别名隔离、schema／规范化、字节上限、UTF-8、损坏／重复键／非有限数字、读权限／IO 错误、有界增长读取、逐父目录符号链接、数据／lock 硬链接和非普通文件、陈旧 CAS、缺失与 null、两实例并发唯一胜者、锁忙、磁盘删除／损坏、临时文件创建／权限／短写／零写／碰撞、fsync／replace 故障、目录 fsync 不明以及 BaseException 锁存。
- `python3 -B -m unittest discover -s tests/unit -p test_character_creation_journal.py`：现有 19 项通过，只读对照，未更改该模块或测试。

所有数据文件均在测试临时目录中创建，未读取或修改现有 var journal。没有真实奖励请求、业务状态转换、自动恢复、SQL 或实服验证。具体奖励 schema、历史容量政策、prepared／may_have_sent 墓碑和 owner 门禁由 root 后续模块负责。
