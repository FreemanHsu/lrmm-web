# T070 · 固定自疗原表现整合
基线35cb170，root独占web/world-player.js、avatar.js、index.html、scripts/test.sh、tools/build_preview.py及总状态/文档/缓存。T068原pack、T069renderer、T071商店codec独占其他路径。无活跃实服租约，HTTP84068/c100530离线。
入场默认349Python+全部JS通过，无地图跳过。T066默认/full-source主复验PASS。实施：成功事件唯一播放，快照不重播，当前装备action3/dir0/20步，target后效与一次声音，settings本地；新world/stream/phase清理。待离线Chrome、源像素测试与实际可见性验证。

主整合验收：默认376Python+全部JS、地图无跳过；11自疗资产+5es017资源回归PASS；真实Chrome完全离线自疗表现/控件两套PASS，API访问0；已查看带OFFLINE标记截图。T073发现BFCache永久destroy及同context迟到音频，均修复并回归。证据t070-*.json与synthetic截图；未声称当前代码实服表现或Windows对照通过。
