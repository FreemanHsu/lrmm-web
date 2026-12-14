# S8.3 离线扩展资源

[五段选表](../../acceptance/v010/inventory/batches.json) · [221 文件摘要与逐图步数](manifest.json) · [原版图转换](../PUBLISH.md)

在独立工作树仓库根运行。Python 环境需 Pillow，本次用 13.0.0。LRMM_CLIENT_ROOT 是获准客户端根，V09_WEB 是本机 v0.9 完整缓存目录。读取 Git 889a1420 的 v3 基础索引并与 v07 摘要核对。运行服不依赖 Python、Git、研究资料或原客户端。

```sh
D=server/world/v010
.venv/bin/python -B "$D/export.py" "$LRMM_CLIENT_ROOT" --web "$V09_WEB"
.venv/bin/python -B "$D/assemble.py" --base "$V09_WEB" --write
.venv/bin/python -B "$D/assemble.py" --base "$V09_WEB"
python3 -B "$D/test_assemble.py"
node "$D/verify.cjs"
```

转换脚本只写 var/v010/expanded-web/。可分 --only maps、--only actors 或 --only minimap，单独重建某图用 --only maps --zones 103。合入前不改基础 Web 目录。复验已备好的扩展缓存可跳过导出。assemble.py 默认核对清单、现有扩展文件和 var/v010/expanded-atlas.json，--write 只更新暂存索引。仅在重新审定全部资源时用 --record 更新本目录摘要。索引 SHA-256 为 `e712b06576fa51ee91a0ad4ebb5d1e2db462b6dc5dbb810c8348380b48cc7674`。

复现已发布版本时，先用 cmp 确认 var/v010/expanded-atlas.json 与 server/internal/maps/atlas.json 一致。将扩展目录中 manifest.json 的 files 对应 221 项覆盖到带本轮代码和基础缓存的独立候选 web 目录。包含三份替换文件 gameplay-assets.js、remake-frontier.js、remake-frontier.png，其余为 34 份三件套及 116 个物种 PNG。不要覆盖旧版缓存。用 --web 与 --base 同时指向合并后的完整 Web 副本复核，verify.cjs 也可传此目录。发布运行时按文件摘要与 Go 白名单核对。旧 publish.py 仅生成历史 47 图，避免直接用于新版。

## 复核结果和边界

- 81 图、106 普通有向门、78 有向站线、245 份地图资源摘要。新增 34 图各用层 254 重制站点连到本段主站，不启用旧门。站点到刷点用低三位无阻挡且属性小于 100 的四向连通分量，区域矩形与原表一致。原 003 的新增 5 单独核对，另 167 点经 Node 调用 Web 的地图物件校验和双向 A* 检查。摘要的 steps 为四向步数，204 隔墙的三点要绕行约 370 步，可保留作深入探索或在投放时调整。针对断路、阻挡和站点异常的反例见 test_assemble.py。仍须实测乘车、重返、追击、掉落和地图切换。
- 250 个选中物种各核六动作八方向、步骤引用、纹理边界与持续时间。合并 JS 保留历史 159 键，启用哪些物种由服务器决定。网页需在真实浏览器抽验主宠、怪物和死亡动画。原 287 限已核准单层表现。新增装甲与武器需沿用四职业已验证外观映射，不能直接假定所有装备号均有独立精灵。
- 103–110 的原始物件图集过高，按帧无损重排到 6144 宽、高小于 8192，逐帧比较像素，保持锚点和遮挡。单图解码约 175–180 MiB，建议实机抽查 103、108 与换层内存。天空地面由背景物件覆盖，沿用共享渲染器静态首帧、标记混色和淡化。没有额外实现原生动态背景或区域事件。238、246、251 额外尾部仅核摘要，不解释为开关。
- 扩展小地图 44 格，新增图只标重制旅行站，不显示已关闭的旧门。重制网页仅支持扩展曲 4、7，各覆盖 14、20 张新增图，原曲号见 original_bgm；需实际试听和检查标记位置。离线通过不算网页实玩。
