# T1503 公共集成离线验收归档

T1510有限归档；基线33f45024加root公共集成工作区。原始来源保持不变，没有执行原脚本、重新测试产品、浏览器、游戏、SQL、部署或服务动作。

- `integration/`：var/t1503的24件有限原始产物，含模型/会话/UI/公共集成/后文案窄测日志（gzip）、集成前原源码/driver副本（gzip）、实际默认运行脚本（仅存档）、文案差分记录及root新7两图目视记录。
- `default/`：原start.json完整1885源SHA、result.json与default.log.gz；整条`sh scripts/test.sh` exit0。Python8843运行/7skip，后续JS/地图/mock Canvas完成，另1可选JS skip。
- `browser-shield01/`、`browser-shield-old201/`：原正常Chrome新7/旧2报告各1份及截图各2张。16/14 checks；真实浏览器、合成事件和生产pure收据；无游戏服务器收据。
- `post-default/`：默认时world-player原源码压缩副本。之后恰一次中性中文文案替换，无分支修改；monster-integration02六组及playshell01通过。

共34件来源文件。`archive-manifest.json`逐件列来源/原长度/SHA/归档长度/SHA；gzip以mtime0构建。`checks.json`含回归、浏览器与后文案差分核对。`source-manifest.json`列本目录交付文件SHA（不含自身）。

复验：`python3 -B docs/evidence/t1503-owner-pet-shield-integration/verify.py`，只读本归档。`verification.log`为本轮实际复验输出。

关联独审见相邻`t1504-owner-pet-shield-assets-review`与`t1506-owner-pet-shield-integration-review`。T1506无执行阻断；其唯一文案建议已由root修复。T1505候选15项有限检查已冻结但不在这里冒充实际执行材料；首次7部署/租约/fresh/施放仍由root后续负责。当前运行旧后端与新待部署源码分开记录在CURRENT。没有实服7已通过、宠效果持续/收益/结束/保存或Windows结论。
