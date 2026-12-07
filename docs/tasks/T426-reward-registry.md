# T426 — 持久角色奖励登记

2026-12-07；基线 `dee0692`，分支 `codex/t426-reward-registry`。只新增 `gateway/starter_reward_registry.py`、`tests/unit/test_starter_reward_registry.py` 与本文。沿用 T424 snapshot/journal，不改 session、Standalone、adapter、UI 或真实运行状态。

## 接口与持久规则

`StarterRewardRegistry(legacy_path, directory)` 接受 host 固定程序路径。提供 `epoch_high_water`、`faulted`、同步 `advance_epoch(epoch)`、`journal(identity, *, create=False)`、`is_legacy(identity)`。身份严格沿 T424 的 slot/name/type；filename 为规范 JSON 的 SHA-256 加 `.json`，名称从不作为路径。最多256个新角色 namespace，无删除、逐出、清空或自动恢复接口。同 slot/name/type 删角重建仍保留原记录/墓碑。

- 旧身份固定 slot1/name1707120701/type0，永远返回稳定只读 wrapper。复用旧严格 validator 与旧 state/get 投影，拒绝全部 mutation，包括 advance_epoch。读取不创建旧文件或旧 lock。首次 clean install 缺失旧文件时保存 null digest，返回空只读视图，旧身份仍不能注册新本。旧文件存在时保存原始 bytes SHA-256，所有旧墓碑与字节不变；之后出现、消失或字节变化会拒绝启动/后续 mutation。
- 仅目录原先不存在时允许显式初始化：逐层 O_NOFOLLOW 打开父目录，mkdir 后 fsync 新目录与父目录，再写 registry。预存目录缺失/损坏 registry 永不重建。registry 和子文件沿 AtomicJSONStore 单链接、锁、原始字节 CAS、file fsync、replace、directory fsync。额外检查文件/目录 UID、禁止 group/other 可写、目录 inode，拒绝软链接、硬链接与 orphan 文件，不自动收养。
- 注册先持久写 `creating`，然后原子创建 T424 CharacterStarterRewardJournal、继承全局水位，最后持久写 `ready`。任一步失败锁定 registry；重启遇到 creating 同样拒绝。已缓存 child 保持同对象，不因切角/再次 create=True 替换故障实例。
- 全局 epoch 至少为旧本水位；advance 先写 `advancing` 和新水位，再推进所有已加载子本，最后写 `ready`。同 epoch 允许幂等调用但仍做 registry CAS；回退拒绝。新会话应由 host 分配大于水位的新 epoch。中断 advancement、子本/registry 水位不一致均拒绝重启，不自动补齐。
- 启动加载每一个 ready child，严格绑定身份、schema、完整 baseline/observation/postcondition digest，不只加载当前角色。缺失、损坏、换身份、未知 orphan、登记身份 hash 不符均关闭。child mutation 共享 registry 线程锁，并持 registry 文件锁检查 registry 原始 bytes CAS，再写 child；旧 registry writer 不能绕过新的登记/epoch。存储/CAS失败锁定 child 和 registry，无重试。
- `journal(create=False)` 和已缓存查询只读内存，不注册、不创建、不查文件；fault 后仍可读取历史。新 child 不能自行提升超过 registry 的 epoch。完整空角色 baseline、真正66绑定、选角前停旧操作、异步操作捕获 journal、正常退出与公共门禁由 root 集成。

## 验证

只使用私有临时目录合成 journal/registry。未读写真实 journal、var、SQL、凭据、服务、缓存或进程。未新增任何真实奖励请求。

最终定向 **119项通过，4.670秒**（其中27项新 registry 用例）：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway \
  /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest \
  test_starter_reward_registry test_starter_reward_character \
  test_starter_reward_journal test_starter_reward_snapshot test_durable_json_store
```

覆盖旧 bytes/digest/墓碑只读与缺失旧本预留；不同身份独立记录/重复查同对象；create=False 无IO；名称路径隔离；缺失/损坏/错身份/错hash/孤立文件；creating 和 ready提交中断；全局水位重启、旧writer CAS、同水位registry变更也拒旧writer；不退回/越水位；容量不逐出；软/硬链接、不安全UID/权限、目录替换；初始化fsync及write/file fsync/replace/directory fsync故障。第一轮fixture只改顶层epoch未同步完整barriers，已使用原 snapshot(epoch=...)修正；最后加强CAS后补齐child fault latch，最终上述全过。

## 边界与后续

这是当前单部署/单账号的保守 namespace，不提供跨账号认证，也不能识别可信本机所有者删除整个登记目录后伪装新安装或还原整套旧磁盘备份。目录/文件需按资产证据保留，禁止手工删除重试。hash用于绑定/完整性检查，不是授权。全部 interrupted creating/advancing 会保守关闭整个 registry，需离线调查；host必须仍允许正常退出。应用层无需把这个故障当成允许再发奖励。

已有旧奖励证据直接复用，实际地图入口、新角色唯一奖励和恢复验证由 root 继续，不将本次离线测试宣称玩法实服完成。提交后停写；无 var 产物需要额外归档。root在里程碑验收/集成并确认补丁等价、停用和干净状态后安全清理本任务工作树与临时分支，保留活跃/待验成果。
