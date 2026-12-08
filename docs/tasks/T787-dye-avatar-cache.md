# T787 · 已知type0装备组合的三固定发色资源

任务基线由root给出。目标在现有hair-layer4-v2精确渲染规则下，给806/807/808颜色8569/23017/22176导出已知type0原装备组合及type0空装备组合；不能染全body、猜其它造型或重写渲染器。必读T783研究原FC→layer4映射、tools/build_supported_avatars.py、build_avatar.py和已有对应资源测试。已有颜色算法/动作映射证据复用，不重查所有资源。

修改范围tools/build_supported_avatars.py、tests/assets/test_dye_avatar_cache.py、必要tests/unit/test_dye_avatar_cache.py及本task。为build(client_root=None, output_dir=None)增加独立输出能力，默认仍web；所有构建输出自有worktree var/t787-build，实际不写root缓存。最小新增是两已证组合×新增两个固定颜色，保留原未染65535和8569。index严格真实组合、旧缺图回退规则保持；不要把新颜色造型离线可用说成实服颜色使用通过。

有意义检查：生成index唯一精确key、各组合像素只由既有hair-layer4规则变色、源素材和未染层保持、重建确定性；可复用已有shader测试。禁止读取私密配置/联网/API/SQL/Chrome/游戏/进程控制或旧目录修改。独立树提交代码、测试与manifest/hash，root归档并重建共享缓存后验收。完成停止。
