# T419 真实力量分配与保存

source b511792，loaded43e1551/PID98494（含db506d7成长位置修复），root独占slot2/1707120702。allocate epoch63先正常重登核T415自然成长保存：130/(68,135)，lv6、free25、GP12000、SP5、HP22/22、空背包/装备/宠物/技能/任务，旧两角色完整02未变。

正常Y入口预览→取消零HTTP/零BB→再预览→确认唯一BB0301；当前BC与收据216d170e-27f8-4b0a-a4b4-2c4faf6fbf41确认自由点25→24、力量6→7，其他字段保持，正常offline64/close63。没有假值/注入/GM/SQL写入。随后reentry02正常epoch65只读Y核完整所选资产/GP/SP及实际stats/free保存，正常offline66/close65。四截图的source/HTTP/图片hash已root复核。实际过程通过，不等于所有加点异常/死亡/并发/断线/SQL持久化全部验收。

reentry01原failed保留：root把expected-zone-connections误填当前0；该参数实际核上次close63角色中zone数量1，登录前失败、零POST；修改命令参数为1后reentry02通过，没有重发加点。

{
  "t419-allocate-01": {
    "status": "observed",
    "sha256": "ca695cb172745bf9e34c7ce288be2ed1432e40cbf006c0a576c34e23caf937b7",
    "sources": 173,
    "assets": 64,
    "screenshots": 3
  },
  "t419-reentry-01": {
    "status": "failed",
    "sha256": "0ea3296452b285534a40b4e1b4954209719b74c82bcc36dc4ad919ce9145c3f2",
    "sources": 173,
    "assets": 0,
    "screenshots": 0
  },
  "t419-reentry-02": {
    "status": "observed",
    "sha256": "9c48923366ae598a9cf2f93977d96e61df1370e7dc97d761f1b46a8e64b51c9d",
    "sources": 173,
    "assets": 64,
    "screenshots": 1
  }
}
