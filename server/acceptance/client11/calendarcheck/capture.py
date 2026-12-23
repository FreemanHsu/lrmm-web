"""Two synchronous DOM snapshots around the existing submit. No separate driver."""
from hashlib import sha256

READ = """id => {
 const journal=document.querySelector('#quest-list');
 const option=id===null ? journal.selectedOptions[0] :
   Array.from(journal.options).find(o=>Number(o.value)===id);
 const counts={};
 for (const item of document.querySelectorAll('#game-bag li[data-kind]')) {
   const key=item.dataset.kind;
   counts[key]=(counts[key]||0)+Number(item.dataset.qty);
 }
 return {quest:Number(option.value),state:Number(option.dataset.state),
         version:Number(document.querySelector('#battle-panel').dataset.version),counts};
}"""
ITEMS = {1:(354,355,356),2:(354,355,356,357),138:(4417,),139:(4418,),
         201:(8624,),202:(8624,),401:(376,)}


class MaterialCapture:
    def cmd(self, control, p=None, status=200):
        if control!='quest-submit':
            return super().cmd(control,p,status)
        page = p or self.a
        prior = page.evaluate(READ,None)
        value = super().cmd(control,p,status)
        if value.get('code'):
            return value
        n = prior['quest']
        final = page.evaluate(READ,n)
        assert final['quest']==n and final['state']==prior['state']+1
        assert prior['version']<value['version']<=final['version']
        counts = [[k,prior['counts'].get(str(k),0),final['counts'].get(str(k),0)] for k in ITEMS[n]]
        self.mark('material',quest=n,state=final['state'],costs=counts,version=value['version'],
                  request_sha256=sha256(value['request_id'].encode()).hexdigest())
        return value
