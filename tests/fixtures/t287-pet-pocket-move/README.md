# T287 固定机器码依据

`machine-evidence.json` 保存 14 个有限静态窗口的原始 hex、地址、范围 SHA256 及四原源 SHA256。来源是 T103 固定原 EXE/ELF 与既有反汇编；这些不是实服抓包，也没有执行任何 83。

`python3 -B tools/research_pet_pocket_move.py` 只验证归档自洽性；加 `--verify-sources` 才读取四个原路径、核完整 SHA 并把每个窗口与映射后的原机器码比较。缺源、错 SHA 或错字节直接失败；不会网络获取、查配置或写缓存。

unit 的 67/91 全部由测试内明确合成。成功序列只验证生产纯确认器对实际 PetLifecycle 的行为，不能作为实服成功、时效类型识别、永久身份或保存证据。字段依据及保守支持域见 `docs/tasks/T287-pet-pocket-move.md`。
