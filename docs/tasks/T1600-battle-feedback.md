# T1600 原战斗通知与掉落音效

基线e6efb39d。T1596原1707静态原证、T1597独占原WAV、T1598解析与会话候选经root顺序接入；T1601独立有限审查。只有root修改公共接口/页面/共享cache/部署；所有子任务无现场权限。

`decode_battle_feedback`只收具体bytes/bytearray：92精确2B、槽0..2；5F精确3B、两u8保留。合法形状在开启capture时按真实epoch/received_ms捕获一次。坏形仅`battle_feedback_ignored(opcode,bytes)`，不记正文、不触发重连。当前online/ready、owner context、完整PetSnapshot才发`battle_feedback`，顶层entry_generation/received_ms与既有emit的epoch/bridge_ms/id；payload `feedback={kind,...}`避免emit的kind形参冲突。92附当前宠resource/generation/name（派生字段，不是wire）；5F不归约资产、收据、掉落或攻击结果。

LiveConnection只转发当前ready/epoch/entry/流。页面使用现战斗状态栏提示当前活动宠等级上限；文案为网页适配，未解原消息表中文。5F的item_result==1播放原159，core_result==1播放原51，依序独立发起，均不为1则无声。不从snapshot或历史补播。沿现SFX开关和音量；默认关闭、静音通知消费、切图/离线/pagehide停止。迟到Audio Promise不得复活旧音，BFCache只重建无context对象并沿唯一既有refresh。最多16音源、待播2秒为网页资源策略，不宣称原mixer规则；起播后保留完整WAV自然结束。

原WAV由固定EXE/Sound.sct/PCM/SHA与tracked T1596证据核验后逐字复制；builder接build_preview，只准web/drop-notice或独占var/t1600新目录。原282缓存字节不变，增加4项共286；生成音频不提交、不分发。逐文件原子替换不是整目录断电事务。

根检查：8解析/真实内存dispatcher、5原Standalone、7JS事件/生命周期及原live/hard-reload/shield检查通过。真实Chrome正常页面12组：适配提示、真实两WAV解码/正常速率推进/自然结束、静音音量、entry隔离、pagehide及受控BFCache返回；全部为合成通知、无游戏请求。browser01误读combat-log而非实际battle-status的断言失败保留，02只修测试定位后通过；桌面/窄屏截图根目视。T1601另9JS/5构建路径门通过。资源原字节核同、可复现重建不改mtime、错源零产物通过。未机械重跑默认全套。

T1593 actual907只有92/5F计数，无payload，不补造槽或结果；新真实通知、Windows听感继续欠项。正常组合907只有pet0真实结果，owner未见命中、原等待failed保持。下一次真实采集须独立fresh位置/完整资产前像，不能重演907或借party72当自动75证明。
