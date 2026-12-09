# T1104 清理前独立审查

四树均可进入本里程碑归档准备；当前没有删除、改branch/ref、建bundle或解除附件。正式清理仍需完成下面恢复前置并由root复核使用状态；当前默认回归由root继续运行，本审查没有读取/干预其进程。T1103活跃树和主库明确保留。

| 树 | fresh HEAD | 原提交→主库等价提交 | ignored var | 尚无已核归档副本 |
|---|---|---|---:|---:|
| T1087 | b9405bd6 | b9405bd6→6ff6f5e1 | 6 | 6 |
| T1088 | 2ec1f14f | 58f29260→72099e8c；2ec1f14f→ba713d04 | 9 | 5 |
| T1090 | 8a32e589 | 8a32e589→8a21664f | 5 | 5 |
| T1096 | fd985a11 | 8c761e33→d837d698；fd985a11→1dba5f95 | 30 | 0 |

六组stable patch-id全部完全相等；主库对应提交均为7571b8a4祖先。每树main..HEAD独有原提交数量与上表完全一致，无额外未集成commit；原提交身份仍不同，不能用cherry-pick存在替代恢复bundle。四树前后fresh status均空，无非ignored未跟踪文件；未发现symlink或无法归类的ignored材料。

后续主库覆盖有明确记录：T1088的22b9927d仅补目标resource0边界及对应JS断言；T1090的87c21a08补完整MP窗口/6E保护，7f2bc7a3补显式窄packet字段比较；T1096/T1100的bf347a8e修公共末次delay守卫、控件窄屏和宠用药文案，并增强原浏览器检查。原交付patch已完整集成，并非用后续实现猜测替代。原任务、后续commit列表和blob映射详见report.json。

建议将T1087 var/t1087、T1088 var/t1088和var/t1089、T1090 var/t1090整目录归档，合计20件约50KB。其中T1088四份日志已有同SHA归档，但为保留原路径关系，仍建议一起存并附路径映射；其余16件尚无本次已核归档副本。不要只保留源码而丢掉测试/manifest。

T1096的30件独有var产物全部与已提交docs/evidence/t1102-delayed-shortcut-integration对应原件逐SHA核同，包括adapter首次失败/公共1POST反例、T1100三轮报告和9张截图。三轮status依次failed/passed/failed；原03的溢出失败没有被root修复后的通过报告覆盖。保持该归档及映射即可，不能将原失败改成passed。

T1096另274个web生成文件共312,399,861 bytes，与cache-copy.json、源deployment SHA及主库当前274份缓存逐一一致。属于可重建副本，不是独有研究材料；保留cache-copy与deployment映射即可。正式清理仅限树内副本，不能动主库共享缓存。

四树两轮只读lsof +D均exit1且stdout/stderr空，即当时未见打开句柄/cwd使用者。这是瞬时OS观察，不等于自动证明所有chat已释放；root实际清理前须再次确认任务停止、fresh status/head相同且无使用者。没有发信号、停止进程或运行服务。

每树恢复前置：在树外保存delivery.bundle，包含上表原branch/head及全部原提交；git bundle verify成功，list-heads必须出现精确原HEAD；记录bundle SHA、原路径/branch/head、归档SHA映射。若bundle带prerequisites，须明确保留并证明可满足，不能仅保留一个可能悬空的ref。审查时约定var/milestone-archives/<task>下未发现已有材料；本次没有创建或验证bundle，不假称已可恢复。

待root当前默认回归及本里程碑验收收束、上述归档/bundle前置完成后，四树可按root既有流程清理。/Users/jun/.codex/worktrees/t1103/lrmm-web保持活跃且完全排除。报告只提出建议，不授权额外删除动作。已完成并停止。
