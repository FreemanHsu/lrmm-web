# T1459 有限最终集成复核

结论：对 dbf443d5 的指定增量未发现确定阻断。只读源码、归档日志/报告、清单和T1455静态交付记录；未重跑测试、构建、Chrome、默认回归或任何现场操作。21个文件/记录一致性检查在checks.json。

T1454三处窄修均已进入产品：builder显式自身ROOT/gateway；drawAfterBody先retainActor清死亡/身份漂移且不推进tick；pending音频instance.tick>=59失效，已playing原声不被动画完成截断。world-player的当前真实entry绑定、唯一7lv1三证分派、两处25ms推进、body后绘制、move姿态取消、death即时及retain兜底、各hydrate/phase/map/pagehide reset、音量与声音开关入口保持完整；index先pack后presentation。归档2资产/9JS/13Chrome及旧相关日志与报告表述相符，原失败解释留存；两份13检查Chrome与旧森林/反击17检查均passed、actual_game_server=false，其所记新运行时源与当前文件相同。未将离线合成显示写成新施放、Windows或减伤验收。

tools/build_preview已调用新builder，README给固定web/owner-shield CLI，scripts/test.sh列入新JS；受限输出仅固定web缓存或新var/t1452目录，先完整验证/生成两文件、同目录暂存再各自os.replace并清理暂存。这里是逐文件原子替换，不是两文件事务；固定源两文件重建逐字相同，不存在本批半新版本语义。当前两缓存SHA/尺寸吻合manifest及冻结candidate；manifest恰好274→276，旧274项声明逐项不变。归档root-source-sha256当前9项全部与最终文件相同，没有发现需解释的历史SHA落后；候选旧SHA仍作为原候选记录保留。

T1455记录准确区分source_commit=dbf443d5静态交付与backend_source_commit=2767d6c4旧已加载后端：217后端源、276缓存、40 HTTP、static_files_only_same_process、gateway_restarted=false、game_POSTs=0；offline878/完整close877。新presentation/index/world-player/pack/WAV的记录HTTP SHA与磁盘核同。本审查未另做HTTP/进程/attest，不能把静态交付称重启后端；CURRENT中的“接下来只读交付”是先前提交时点，后续T1455事实应另续记，非产品阻断。

保留原874 failed、新876/877完成态恢复、所选保存和本次离线表现各自证据边界。未扩其它等级/技能/资产范围；完成停止。
