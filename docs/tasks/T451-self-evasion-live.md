# T451 · 单次回避术真实验证驱动（离线交付）

仅新增工具、专属单测与本记录。没有实服、账号、进程、SQL、共享 cache 或游戏资产操作。root 集成后负责唯一有界真实执行；本交付不声称真实施法、画面、声音、自然结束或恢复成功。

复用 T436/first、reward、base 的来源发现、完整旧角色保护、正常页面登录、固定新角色选择、静态响应哈希、同 owner 清理和来源复验。最终资产取固定 SHA 的 T439 `steps[before_normal_close].selected_public`，不是猜测 `after_public`；两旧角色完整02使用 T439所沿用的固定SHA T436重入报告。slot2/name1707120702，lv6/HP22/GP9000/SP1/free24/skill1 lv1 allocated4，057(92,112)，12bag/6pocket，无装备/活跃宠物。允许 MP 自然恢复，施法前实际 MP 至少7；其余稳定资产全量比对，同会话宠物原始来源等连接字段亦不允许变化。

正常 index/#character-login → 唯一 slot2 → I 选择 → 取消零POST/业务发送 → 重选 → 一个 `/api/skill/self-evasion` → 三证确认 → 本人真实45自然结束 → 正常“同步当前连接”读取 → 正常下线。请求、当前 epoch/MP、发送计数严格门禁；未知结果、来源变动、异角色、非授权发送均停止业务。最多一次98(152)，一个99(153)，禁止补施法、移动、NPC、其他资产、故障、重启。刷新不可用disconnect替代。

在原页面 EventSource 上被动监听结构化 MP、99、45、skill_operation 及 root 的 self_evasion_visual 布尔诊断；不另建连接、不复制认证/原始98/99尾数值、不注入事件。收据三观察位、原SSE实际MP减7、唯一匹配99、本人45开始/结束和零值视觉诊断分别验证。计时使用原 `bridge_ms`，不以截图或本地3秒预测效果结束。自然结束和读取刷新不构成断线、保存或重登验证。

匹配 confirmed 后页面端一次100ms只读采样 current/pose/seen/audio playing，再尝试一次真实地图截图；没赶上或截图失败只记表现缺失，绝不重cast/改时钟/冻结效果。正常勾选游戏音效，允许冻结来源中原 `web/evasion/*.wav`，实际响应需逐字节匹配本地hash。音频playing只是浏览器播放观察，不声称人已听到。T449未在此基线集成，root执行时来源哈希发现当前gateway/web和evasion缓存；不在此工作树复制公共实现。

异常保留原report；清理独立35秒/8次读取预算，同owner正常释放后再次核验发送预算。旧输出目录、symlink、重复参数、无execute/lease或source/loaded commit/digest/PID/cwd/offline epoch不完整均拒绝；不盲目重跑。root须先冻结并独立确认实服当前离线归属，不能凭文件hash声称进程已加载新源码。

离线命令：

```sh
python3 -B -m unittest discover -s tests/unit -p test_self_evasion_live_driver.py -q
python3 -B tools/check_self_evasion_live.py --help
python3 -B tools/check_self_evasion_live.py --print-source-digest
```

root 在最终集成checkout、提交所有三文件并准备该checkout必要原资产后运行；以下参数是占位，不是可直接执行的授权凭据：

```sh
python3 -B tools/check_self_evasion_live.py --execute --exclusive-root-lease \
  --source-commit FULL_CURRENT_COMMIT --source-digest OFFLINE_PRINTED_DIGEST \
  --loaded-gateway-commit FULL_LOADED_COMMIT \
  --gateway-owner-pid ROOT_VERIFIED_PID --gateway-owner-cwd /absolute/frozen/checkout \
  --expected-offline-epoch ROOT_OBSERVED_EPOCH \
  --expected-close-epoch ROOT_OBSERVED_CLOSE --expected-zone-connections 1 \
  --output var/t451-evasion-01
```

新进程无关闭历史时以 `--fresh-start --expected-zone-connections 0` 替换 close/zone 两项，不混用。当前实际epoch由root观察，不沿用旧T439 epoch87。`--help`/digest/import/单测不发网络请求。digest需要复用链所列的只读原资产已在最终checkout准备；缺失时停止并报失败，不自动构建或访问共享cache。

里程碑验收集成后由root核补丁等价、无活跃写入及独有成果，先归档真实report/SSE/截图再清理任务树和临时分支。离线交付必要材料均为跟踪文件，没有仅存于var的独有成果。

离线结果：22项专属单测通过，包括实际Node VM执行被动SSE监听器、一次100ms采样和溢出保护；socket.connect硬阻断下import/digest成功，help成功。未运行任何真实浏览器/实服cast。

## root首轮预览前失败与修复

source4f2b047/loaded498d7be，实际epoch88登录并选中专用角色，完整前态与T439相符（MP15）。勾选声音后input保有焦点，I键按既有输入保护不打开面板；driver预览断言失败，未产生cast intent、零98，最终仅login/select/logout，close88三角色连接完整。原var/t451-evasion-01/report.json保留，不能当施法通过。root把驱动打开步骤改为正常技能toolbar按钮；不修改产品热键保护。下一次只在独立核对zero98与当前离线关闭状态后允许执行此前未发生的一次cast。
