# T1483 固定 057 原背景音乐资源构建候选

候选 `candidate/tools/build_map_bgm_assets.py` 拟落 `tools/build_map_bgm_assets.py`。本批仅在独占 var 构建，没有修改公共源或共享缓存，没有播放、浏览器、Windows、网络、游戏或 SQL 操作。

## 固定来源与输出

只接受 T1480 已冻结的原客户端三文件精确 SHA/长度：MixMaster.exe、data/script/map.sct、data/bgm/101.mp3；复核六个原 EXE 消费窗口及固定路径/999 参数，并以已固定 SHA 的现有纯 decoder 解密完整 212 行地图表。唯一 057 完整行必须为 `57 / 马吉利塔 / 461 / 565 / 101 / 0 / 0 / 0`。不接收额外 map、track 或音轨配置。T1480 source-evidence.json SHA `764e606451aa313dd178252f0249e829e893cd5d77f7128dccd40c38b8db6482`。

`build02/` 三文件：

- `map-bgm-assets.js` 定义 `window.MAP_BGM_ASSETS`（同时支持纯 CommonJS 核验）；profile 为 `original1707-map057-bgm-v1`，唯一 maps `057:101`。
- `101.mp3` 是原音轨原字节，1281779 B，SHA `85483ce5c917e89f48ecd7090f4ec20079432375698b713d6c53b6c190a7fc62`，没有重新编码。
- `manifest.json` 记录原件/decoder/代码窗/输出 SHA、固定映射、原 volume_max130/loop_count999 与验证限制。不包含凭据、机器配置或生成时间。

JS 中音轨 src 固定 `map-bgm/101.mp3`，按网页 document 基址使用；root 接 index/build_preview/共享 manifest，不由本候选接线。

## 调用与输出保护

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/build_map_bgm_assets.py \
  --client-root '/absolute/original-client' \
  --output-dir '/absolute/repository/web/map-bgm'
```

当前候选本地调用见 `build02.log`，实际参数是候选脚本路径、既有本地原客户端根和独占 `var/t1483/build02`。所有来源校验在创建输出目录之前完成。原件或 decoder 错 SHA/长度即拒绝；路径不允许 symlink/别名，不读取 play/system.dat 或自动发现配置。

输出仅允许本库精确 `web/map-bgm` 或 `var/t1483` 的新鲜子目录；后者已存在即拒绝。共享缓存仅可含本组三个文件，额外条目/文件 symlink 一律拒绝。源与输出不可互为祖先。先在同父目录临时 staging 写完整三文件，再发布；新目录 rename，已有缓存每文件 os.replace。已有缓存全字节相同时完全 no-op（mtime 不变）。这是单文件原子替换，不宣称三个文件部署事务，也不抵抗其它进程同时恶意替换目录。

## 有限验证与原失败

`check.py` / `check01.log` / `checks.json`：20 项本地检查通过，覆盖固定 schema、来源与输出 SHA、MP3 原字节、两次新鲜构建确定性、错误三来源拒绝且不创建输出、路径/额外文件/symlink 拒绝、缓存恢复及幂等性。缓存分支通过独占 `check-work/fixture-repo/web/map-bgm` 跑真实 builder；三 decoder 是原 SHA 副本，未 mock provenance gate，未触碰真实共享 web 缓存。检查脚本要求新的 check-work，重复检查应另存原产物后显式指定新的隔离位置。

`builder-draft01.py` / `build01.log` 保留首轮失败：map 路径常量是 22 B，草稿误读取 23 B 导致原件门拒绝；当前改为精确 22 B，`build02.log` 成功。不把该候选校验错误归为产品/原资源错误。

## 边界

原 `999` 只记录实际 Miles API 参数来源，本候选不决定浏览器重复次数，也不称其无限循环。精确 Miles 耗尽/计数语义、无缝衔接、encoder padding、浏览器播放时序、Windows 实际播放与听感未验证。未新增 UI、音量映射、自动播放、地图状态生命周期或其它地图映射。公共接线与后续正常页验收归 root。
