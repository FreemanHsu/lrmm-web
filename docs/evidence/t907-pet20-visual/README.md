# T907 root · 宠20原表现有限验收

源提交d2cb0ebc加root公共接线工作树；各正常Chrome report逐文件SHA记录确切版本，不能用历史实服报告称本代码实测。Chrome仅临时loopback静态服务，所有游戏API/WS/SSE禁止；合成0/1/14明确标注。原T899实际只得0失败，未新增游戏操作或改变资产。

`browser03`：19项正常页检查，包括208原action3纹理、目标本体后090→091→308层、500/850ms显露、600ms宠动作、2050ms末帧及下一阶段移除、重复收据不重播、快照/目标离开/离页清理、真实RAF驱动与权威不变。`browser02`原18项通过保留；截图root目检，抵挡原MISS可见。声音默认关闭，原97/148/190字节及合成定时/释放通过，不声称设备试听或Windows同tick对照。目标action2与物种音轨仍未实现。

`pet-ui-regression`：旧正常宠技能/两页快捷栏16项通过，激活只预览、不自动POST。`asset-tests.log`：显式原源9项通过，非跳过。表现14合成组通过；`actor-check.json`由verify_actor.py直接读取原AN/INA独立核全部48clips/432引用/196纹理像素和anchor。`cache-publication.json`证明主构建与隔离11输出逐字相同，发布只新增pet-target及208；原40演员结构与207其它缓存文件全保持。

保留失败：browser01在打开本地HTTP前被sandbox拒绝，无浏览器/服务启动；同一只读静态检查经工具授权后通过。root独立脚本初次把decode.ROOT（已经data目录）再拼data，修正路径后完成原像素核验；旧UI回归初次输出名不满足harness前缀，未启动浏览器，修正调用后通过。JS regression01/02为旧actorDraw摘录夹具未加载新增两辅助函数，已加载实际生产函数，不修改断言或放宽实现。

可复验：

```sh
LRMM_PET_TARGET_CLIENT='<原客户端根>' .venv/bin/python -B -m unittest discover -s tests/unit -p test_pet_target_assets.py -v
node tests/js/test_pet_target_presentation.js
LRMM_CONFIG=/dev/null LRMM_CLIENT_ROOT='<原客户端根>' .venv/bin/python -B docs/evidence/t907-pet20-visual/verify_actor.py
.venv/bin/python -B tests/browser/test_pet_target_presentation_offline.py --output var/t907-pet20-visual-fresh
```

`publish.py`是本次首次出版记录（要求新208、新目录以及隔离树），非日常重复执行命令。原资源重建用tools/build_pet_target_assets.py与build_gameplay_assets.py，先输出独占var再审查发布；清理后隔离原输出仍在私有里程碑归档。完整客户端、真实成功/抵挡/未决、Windows同类操作对照均未完成。

默认JS/地图段分段全部通过：03在未改动的pet-heal Node进程发生exit139/Segmentation fault，独立重跑原20项通过，随后剩余全部JS/地图exit0；保留三次日志，不声称一次完整默认检查通过。默认Python未为纯表现重复整套，沿用T899历史6878且1跳过，新增资源9项单独验证。
