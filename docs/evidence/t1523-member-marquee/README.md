# T1527 框选证据紧凑归档候选

仅打包已存在的有限证据，没有重跑测试/浏览器/实服、修改公共文件或Git。root可将 `archive/` 的目录整体复制到正式evidence位置，保留本目录 `manifest.json`；目标均以archive内原仓库相对路径排列。文本`.gz`解压后必须等于manifest的source_sha256；PNG保持原bytes。原件仍在原var，没有清理授权。

## 已包含

- T1514/T1520：原有限反汇编窗口、研究结论、生成/核验脚本、原失败、来源SHA。
- T1521/T1522：完整组件与测试候选、patch、日志、说明/指纹。
- T1523：root集成脚本、早期输入/公共源码副本、busy/chord/stream修前副本、描边前副本、纯检查日志；nonunit执行脚本/起始1887清单/原日志/result。
- T1524：候选与修前fixture、静态结果；正常Chrome01原失败（hydration fixture）保持failed，02/03各28检查passed及8张原截图；旧成员组15检查、成员选择22检查的报告/截图一并保留。
- T1525：首轮具体反例与原代码、修后纯提取7组结果、最终有限审查及两轮来源清单。
- 本次最终公共UI/host/index/tests/test.sh/共同合同与.gitignore，独立markerSHA和描边精确diff。

## 三个不能混同的覆盖范围

1. nonunit结果exit0、HEAD/原1887个非忽略源稳定，是其原记录的范围；不称全仓库或生成缓存/传递依赖全闭包。`web/member-marquee.js`不在这份原清单，另固定SHA `4e8568f9b46f17fb0609717e3099c237ef6b51774b576410eedcbc839f0bff59`，与Chrome03一致。当前.gitignore已补例外，不能倒填原清单。
2. T1525独审world SHA `586071b71cef1cb043840d65bcead0c9f093b90cb6596ee579cdc81d04d611cc`。Chrome02亦此版。
3. 最终world SHA `559904257021837a08a2ef36839793e3039417a6a0ebf075a758208cd447c5ff`，Chrome03覆盖。精确差分仅原1px浅描边改4px深底/2px浅线及同色fill绘制顺序；不追认T1525已审该最终hash。

所有浏览器业务权威均synthetic；没有本次真实右键选集→服务器移动原包验收。原hover像素/空框条件全选和其它特定选择模式仍欠，旧活动宠生命债不因框选变化关闭。

`manifest.json` 每行包含原路径/原bytes/SHA、目标路径、编码、压缩bytes/SHA和解码SHA，全部回读核同。`evidence-summary.json`汇总原报告，不虚构actual。没有嵌套旧tar或拷贝原大型EXE/共享cache；这些上游引用的路径/SHA由原source-evidence和报告保留，不称此包包含全部上游资源。

`build_archive.py`仅写var/t1527；完成态无需重跑。根安装公共改动/提交/正式归档由root执行。本目录task草案不是已写入公共docs的任务记录。
