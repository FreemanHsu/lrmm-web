panel => {
  const get=s=>panel.querySelector(s);
  const selected=get('#quest-list option:checked');
  const submit=get('#quest-submit');
  const fields={};
  for(const key of ['npc','dialog','objective','reward','reason']){
    const n=get('#quest-'+key), b=n.getBoundingClientRect();
    const range=document.createRange();
    range.selectNodeContents(n);
    const lines=Array.from(range.getClientRects(),r=>({
      width:r.width, height:r.height, top:r.top, bottom:r.bottom,
      hit:n.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))
    }));
    fields[key]={text:n.textContent, rendered:n.innerText,lines,top:b.top,bottom:b.bottom,
      height:b.height,overflow:n.scrollWidth>n.clientWidth+1||n.scrollHeight>n.clientHeight+1,
      whiteSpace:getComputedStyle(n).whiteSpace};
  }
  return {fields,id:selected.value,data:{...selected.dataset},title:selected.textContent,
    submit:submit.innerText,disabled:submit.disabled,focus:document.activeElement.id,
    controls:Array.from(panel.querySelectorAll('button,select'),e=>[e.id,e.tagName,e.disabled,
      e.tagName==='BUTTON'?e.innerText:e.getAttribute('aria-label')]),
    art:panel.querySelectorAll('img,canvas,picture,svg').length,
    scrollable:Array.from(panel.querySelectorAll('*')).filter(n=>
       ['auto','scroll'].includes(getComputedStyle(n).overflowY)&&n.scrollHeight>n.clientHeight).map(n=>n.id)};
}
