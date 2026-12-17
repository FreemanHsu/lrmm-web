# v0.10 主线合入记录 · 2026-12-17

主线 `f9ae6651` 已包含客户端七至十阶段 `6d93ef55`。本次合入服务端 `d72fb7ce` 的 12 个提交，保留双方历史。服务端运行代码和内容与独立候选一致。共用网页有变化，第十一阶段仍须按[客户端交接](matrix/RUNTIME.md)和[原服检查点](../../../docs/evidence/client-7-10-checkpoint.md)联调。原服、既有候选、试玩存档和运行配置均保持原状。

## 选包与核验

|用途|本机归档内的相对路径|SHA256SUMS 文件的 SHA-256|
|---|---|---|
|复验[独立候选结论](DECISIONS.md)与[安装步骤](RUNBOOK.md)|`server-v0-10/var/v010/final/package`|`1e10ed4f11fb753766a1ff7f5db71dbab1d382704eb96182468a2adfee0075e3`|
|验证主线的共享网页|`main-package`|`096db8e984ab1d12324fa5b1dc465c20b1f1b3810705b9477d9103800f1b03ad`|

本机归档位于仓库根下的 `var/merged-20261217/`，不进入 Git。两包各 562 项，均核对清单和文件。Go 可执行文件的 SHA-256 均为 `4070c17f701a92b8e47681fc0f0cc7db790e280a025f91b2d71f575c44f8b52d`，数据库版本为 015，[内容发布表](../../content/v010.json)的 SHA-256 为 `6d7bc9eb1da5f0e11b798619e192e3b79cd942a4a27df5e19a9c21dcf092030f`。

清单差异限于 `web/` 下的 `avatar.js`、`battle-hud.js`、`frontier-index.js`、`index.html`、`map-object-renderer.js`、`minimap-ui.js`、`world-player.js`、`world-scene.js`。独立候选的[网页长测](play/README.md)、[容量与连续运行](soak/ENDURANCE.md)和恢复记录均对应原包。本次未重跑这些长测，也没有切换服务。

## 从主线复验

原服与自研服的生成资源存在同名异版文件。请分两个全新目录准备，保留各自的 Git 源码。原服按[项目说明](../../../README.md)构建网页缓存，重制版按[扩展资源说明](../../world/v010/README.md)准备 81 图缓存。禁止混用两套生成文件或直接覆盖正在使用的目录。

本机有授权缓存时，可在**全新且无生成文件**的独立工作树中执行下列命令。先将 `ARCHIVE` 设为本机归档的绝对路径。每棵工作树只选一个版本。归档中的 `web/` 仅包含对应版本的未跟踪生成资源。

```sh
set -eu
cache="$ARCHIVE/server-v0-10"  # 原服使用 "$ARCHIVE/client-7-10"
(cd "$cache" && shasum -a 256 -c web.sha256 >/dev/null)
cp -Rn "$cache/web/" web/
shasum -a 256 -c "$cache/web.sha256" >/dev/null
git diff --exit-code -- web
```

- 原服缓存用于 `sh scripts/test.sh --client-7-10` 与 `sh scripts/test.sh`。
- 重制版按[本机开发说明](../../README.md)准备工具和 Go 模块。核对 `server/contentctl check` 后，用 `server/deploy/package "$PWD/var/main-package"` 输出到不存在的新目录。更换工具链或资源后须重新核对摘要。
- 归档内各开发版本的 `HEAD.txt` 标明历史提交，原始验收材料在各自的 `var/`。其中可能有账号、测试库与旧绝对路径，仅限本机私有保存。复查固定目录的历史脚本时，在原路径重建对应提交的隔离工作树，核实实例归属后再使用。不要直接启动归档中的库或复用其账号。

## 合入复核

- `server/s1 test` 在全新 PostgreSQL 17 测试库运行，20 个包通过，263 个顶层测试未报告数据竞争。重制版和管理页 JavaScript 共 84 项通过。
- `server/check.py` 和 `matrix/runtime.py --git` 核对 352 条映射、30 个场景。另有 81 项 Python 离线测试通过，其中 20 项实玩辅助测试在固定目录的原隔离树复核。新增 34 图通过网页校验与 167 条双向行走检查。
- 主线代码在本机回环端口用临时库和两个 Chrome 上下文完成新建角色、057 互见、领取新手物资、同行至 003、保存下线和其中一人重登复核。临时服务和数据库已关闭。
- 客户端七至十专项和默认回归脚本均成功退出。默认 Python 套件报告 9,858 项，跳过 8 项。JavaScript 报告 1 项可选检查跳过。涉及原始资源和隔离 i386 回放的可选验证不计作通过。
