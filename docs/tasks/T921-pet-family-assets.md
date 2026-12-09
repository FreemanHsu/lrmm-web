# T921 · 原15/21四family资源包构建

目标只实现T920固定原资源builder与有限验证，root发布共享缓存。基线由root派发。必读research/t920、evidence/t920 source/probe及T906 builder、CONTRACTS最新T921/922合同。root --sources已复核53源/26窗口，全过；只静态，不代表实服。

独占 tools/build_pet_family_assets.py（新）、tests/unit/test_pet_family_assets.py（新）、本task交付段。可在本树var独立构建、追加自己的docs/evidence/t921-pet-family-assets/验证报告；不改公共decoder、build_preview、web/index/manifest、配置、其它产品或原资料。禁止网络/API/SQL/SSH/Chrome/游戏/进程，所有原源只读。root独占部署与共享缓存。

实现精确53source/固定evidence哈希，输出schema按CONTRACTS；13资源含marked与普通308，所有steps/hidden/empty/后继/声音/四演员八方向引用严格源核。复用已有decoder，不复制所有渲染/协议；不导出全地图/全演员。明确--client-root --output，fresh隔离输出，完整校验前不得覆盖；必要发布/总构建接线root做。

以真实原资源运行一次，核全引用/像素hash/帧尺寸/anchor/actor refs/WAV元数据及错误源拒绝，必要少量单元；不跑经济/网络测试。交付commit、生成包路径/输出哈希、测试/未验边界、独有var清单并停止；子成果只待root验收，不能自称产品已发布或实服通过。

## 子任务交付（待root验收）

已实现独占builder/tests并完成真实固定原源构建，53源/13ef/192帧/939354像素、四actor八方向472引用、四WAV核验通过；6组窄测试全过，原源mtime/hash未变，测试两次fresh输出逐字一致。细节、复现命令、输出hash与未验边界见 `docs/evidence/t921-pet-family-assets/README.md` / `verification.json`；独有var为本树 `var/t921-pet-family-assets-01/`，root清理前应归档或核同重建。无共享缓存/部署/产品接线/实服操作。successor_trigger按root澄清仅15 base=2，其余null。完成即停，等待root顺序验收集成。

## cache接线追加交付（待root验收）

在原交付4280c4cc后依root追加范围，新增 `build_pet_family_cache(client_root)`，固定本checkout `web/pet-family`。调用原fresh API先在本树var完整构建校验，再按四WAV、manifest、JS顺序替换六文件，JS最后；前后复核缓存目录，拒绝异常文件/目录、cache路径或成员symlink、原源重叠。CLI `--cache` / `--output` 必选且互斥，原output API兼容，无公共build_preview修改。

本次 `python3 -B -m unittest discover -s tests/unit -p test_pet_family_assets.py -v` 为8组通过、1原源组显式skip。新增三组验证临时合成cache重复内容一致/JS发布顺序/失败旧文件保全、八种异常目录/链接/源重叠拒绝和CLI互斥分派；沿原fresh完整校验函数，未重跑原源、不改变原解析/包数据。之前原源六组结果保持历史事实，本次不冒称真实cache已发布。测试只使用自动删除的临时fake ROOT，不写本树或主库web/pet-family、不联网。持久var仍仅原 `var/t921-pet-family-assets-01`，无新增独有产物。root独占生产接线、缓存发布与实际验证；子提交后停止。
