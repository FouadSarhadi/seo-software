if(document.querySelector('.sa-work')){
  const area=document.querySelector('.sa-work');
  if(location.hash==='#templates' && area.querySelector('#templates'))area.querySelector('#templates').open=true;
  const dialog=id=>document.getElementById(id);
  for(const button of area.querySelectorAll('[data-share]'))button.onclick=()=>{
    const modal=dialog(button.dataset.share);
    const feedback=modal.querySelector('output');
    if(feedback)feedback.textContent='';
    modal.showModal();
  };
  for(const button of area.querySelectorAll('[data-open]'))button.onclick=()=>{
    const panel=dialog(button.dataset.open);
    panel.open=true;
    panel.scrollIntoView({block:'center'});
    panel.querySelector('summary').focus({preventScroll:true});
  };
  for(const button of area.querySelectorAll('[data-sa-print]'))button.onclick=()=>window.print();
  for(const select of area.querySelectorAll('[data-go]'))select.onchange=()=>location.assign(select.value);
  for(const button of area.querySelectorAll('[data-sa-copy]'))button.onclick=async()=>{
    const modal=button.closest('dialog');
    const target=modal.querySelector('textarea');
    const text=target?.value||[...modal.querySelectorAll('section p')].map(x=>x.innerText).join('\n\n');
    try{
      await navigator.clipboard.writeText(text);
      modal.querySelector('output').textContent='Copied';
    }catch{
      if(target){target.focus();target.select();}
      modal.querySelector('output').textContent='Select the text and copy it manually.';
    }
  };
  const toggle=area.querySelector('[data-sa-all]');
  if(toggle){
    const picks=[...area.querySelectorAll('[name=pick]')];
    const update=()=>{
      const n=picks.filter(p=>p.checked).length;
      toggle.checked=!!n&&n===picks.length;
      toggle.indeterminate=n>0&&n<picks.length;
      area.querySelector('#sa-selected button').disabled=!n;
    };
    toggle.onchange=()=>{for(const p of picks)p.checked=toggle.checked;update();};
    for(const item of picks)item.onchange=update;
    update();
  }
  for(const details of area.querySelectorAll('.sa-export'))document.addEventListener('click',e=>{
    if(!details.contains(e.target))details.open=false;
  });
}