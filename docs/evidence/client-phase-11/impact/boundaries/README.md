# rc7 首发范围复核草稿

仅由持有本次样本的主会话在专树根运行。Python 3.11+，启用断言。参数是本次 scope.main 完整输出目录，勿传账号目录。工具不启动服务、浏览器或数据库，不查找其他样本。标准输出为 TSV，请仅写到新文件。

```sh
B=docs/evidence/client-phase-11/impact/boundaries
python3 -B "$B/test_check_scope.py"
python3 -B "$B/check_scope.py" "$SCOPE_REPORT"
```

逐份核 run、requests、before、after、observed 及 27 份 JSON 快照，用当前 catalog 复算 195 行并与 rows.json 全量比对。输出只含 72 项延期和 3 项取消。原版出处、入口、依据和复验来自公开矩阵及 review，运行数据只列匹配索引、数量和已核固定事实。没有读取旧签收。脚本或源码锚点变化后需先查差异。

screens 的各段指向同名 JSON 与截图。enabled、disabled、hidden 是 controls 下标，copy 和 hints 是 lines 下标，均从零开始。hints 仅指同时命中范围提示词与项目模式的文本。回看原图和控件，优先排查可用命中，核对提示含义、遮挡、权限和其他前置状态。无命中也需按入口查漏。未学习、未死亡、空仓和未入会等状态不能替代满足条件后的检查。

请求与账本按整场核对。重登前后资产相等限于驱动保存的投影，两个角色前期存在正常准备写入。scope 没有尝试旧动作，不能以此推断逐项拒绝、回滚或零写入。另核相邻开放能力、对应负例、实际包及样本来源。工具不验证截图或采集真实性，不生成签收，不更新矩阵。
