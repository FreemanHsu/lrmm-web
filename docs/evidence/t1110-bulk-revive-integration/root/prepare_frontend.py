from pathlib import Path
import difflib
root=Path.cwd();changes={}
p=root/'web/pet-revive-ui.js';s=p.read_text();changes[p]=s.replace('this.paymentBusy()||root.petReviveScrollUI?.busy','this.paymentBusy()||root.petReviveAllUI?.busy||root.petReviveScrollUI?.busy')
p=root/'web/world-player.js';s=p.read_text()
for method,arg in [('sync','state'),('event','e'),('clear','')]:
 s=s.replace(f'window.petReviveUI?.{method}({arg});',f'window.petReviveAllUI?.{method}({arg});window.petReviveUI?.{method}({arg});')
s=s.replace('window.petReviveUI=new window.PetReviveUI(window.worldPreview);','window.petReviveUI=new window.PetReviveUI(window.worldPreview);\nwindow.petReviveAllUI=new window.PetReviveAllUI(window.worldPreview);')
s=s.replace('window.petUI,window.petReviveUI,window.petSynthesisUI','window.petUI,window.petReviveUI,window.petReviveAllUI,window.petSynthesisUI');changes[p]=s
p=root/'web/index.html';s=p.read_text();old='<small>仅服务器提供可信报价后可确认单只复活。未报价不估算费用；发送后不可撤销，结果未明只同步，不会自动重发。</small></div></section>'
assert s.count(old)==1
new='''<small>仅服务器提供可信报价后可确认单只复活。未报价不估算费用；发送后不可撤销，结果未明只同步，不会自动重发。</small></div><section aria-label="全体口袋复活"><h3>全体口袋复活</h3><p>复活口袋中全部需要恢复的宠物，逐只收费并显示结果。实际费用可能随服务费率变化；确认前请核对预计费用与最高总费。</p><div class="controls"><button id="pet-revive-all-preview" disabled>预览全体复活</button><button id="pet-revive-all-confirm" disabled>确认全体付费复活</button><button id="pet-revive-all-cancel" disabled>取消预览</button></div><p id="pet-revive-all-summary" aria-live="polite"></p><ul id="pet-revive-all-targets" aria-label="全体复活目标与逐只结果" style="overflow-wrap:anywhere;padding-left:1.5rem"></ul><p id="pet-revive-all-status" role="status"></p><small>可能只有部分宠物完成。发送后不能撤销；结果未明请同步当前连接，不会自动继续或重复收费。</small></section></section>'''
s=s.replace(old,new).replace('<script src="pet-revive-ui.js"></script>','<script src="pet-revive-ui.js"></script><script src="pet-revive-all-ui.js"></script>');changes[p]=s
p=root/'scripts/test.sh';s=p.read_text().replace('node tests/js/test_pet_revive_payment_ui.js','node tests/js/test_pet_revive_payment_ui.js\nnode tests/js/test_pet_revive_all_ui.js');changes[p]=s
patch=''
for p,new in changes.items():
 old=p.read_text();assert new!=old
 rel=str(p.relative_to(root));patch+=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+rel,tofile='b/'+rel))
(root/'var/t1110-root/frontend.patch').write_text(patch)
print('Prepared frontend patch for',len(changes),'files; apply only after component delivery')
