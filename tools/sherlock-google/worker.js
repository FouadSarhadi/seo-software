const extractVisible = () => {
  if(location.hostname!=='www.google.com' || location.pathname!=='/search' ||
      document.querySelector('#captcha-form,form[action*="/sorry/"]'))return null;
  const query = new URL(location.href).searchParams.get('q');
  const visible = node => node && node.getClientRects().length && getComputedStyle(node).visibility!=='hidden';
  const select = (root,selector) => [...root.querySelectorAll(selector)].filter(visible);
  const link = a => {
    try {
      let u=new URL(a.href);
      if(u.hostname==='www.google.com' && u.pathname==='/url')u=new URL(u.searchParams.get('q')||u.searchParams.get('url'));
      if(!['http:','https:'].includes(u.protocol)||u.username||u.password||u.hostname==='www.google.com'||u.href.length>2048)return '';
      return u.href;
    } catch{return '';}
  };
  const unique = a=>[...new Set(a.filter(Boolean))].slice(0,20);
  const heading=select(document,'h1,h2,h3,[role=heading],span').find(n=>/^(AI Overview|مرور کلی هوش مصنوعی|نمای کلی هوش مصنوعی)$/i.test(n.innerText.trim()));
  let block=heading?.parentElement;
  for(let i=0;block && i<7;i++,block=block.parentElement){
    if(['search','rso','main','center_col'].includes(block.id)||block.matches('body,main,[role=main]')||block.querySelector('a h3')){block=null;break;}
    if(block.innerText.length>heading.innerText.length+60)break;
  }
  if(!block || block.innerText.length>12000 || block.querySelector('a h3') || block.innerText.length<80)block=null;
  const answer=block?.innerText.trim().slice(0,6000)||'';
  const links=block?unique(select(block,'a[href]').map(link)):[];
  const organic=[];
  for(const h of select(document,'#search h3,#rso h3')){
    const anchor=h.closest('a[href]');
    if(!anchor || block?.contains(h)||h.closest('#tads,#bottomads,[data-text-ad]'))continue;
    const url=link(anchor);
    if(url && !organic.some(r=>r.url===url))organic.push({url,title:h.innerText.trim().slice(0,300)});
    if(organic.length===20)break;
  }
  const questions=unique(select(document,'[data-q],.related-question-pair [role=button]').map(n=>(n.dataset.q||n.innerText).trim().slice(0,300)).filter(q=>/[?؟]$/.test(q)));
  const related=unique(select(document,'#bres a[href],#botstuff [data-snhf] a[href]').map(a=>{
    const u=new URL(a.href);
    return u.hostname==='www.google.com'&&u.pathname==='/search'?u.searchParams.get('q')?.slice(0,300):'';
  }));
  if(!query || !(answer||organic.length||questions.length||related.length))return null;
  return {query,date:new Date().toISOString(),answer,links,organic,questions,related};
};
chrome.action.onClicked.addListener(async tab=>{
  const feedback=async(text,title)=>{
    await chrome.action.setBadgeText({tabId:tab.id,text});
    await chrome.action.setTitle({tabId:tab.id,title});
  };
  try{
    if(!tab.url?.startsWith('https://www.google.com/search?'))throw Error('Click on a Google results tab.');
    const [{result}]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:extractVisible});
    if(!result)throw Error('No readable Google results. No changes saved.');
    const tabs=await chrome.tabs.query({url:'http://127.0.0.1/seo/keyword-magic-tool*'});
    const targets=tabs.filter(t=>new URL(t.url).port==='8766');
    const matches=[];
    for(const target of targets){
      const [check]=await chrome.scripting.executeScript({target:{tabId:target.id},func:()=>document.querySelector('#km-mini[open] header bdi')?.textContent||''});
      if(check.result===result.query)matches.push(target);
    }
    if(matches.length!==1)throw Error('Keep exactly one matching Sherlock mini overview open on port 8766.');
    const [sent]=await chrome.scripting.executeScript({target:{tabId:matches[0].id},args:[result],func:record=>{
      if(document.querySelector('#km-mini[open] header bdi')?.textContent!==record.query)return false;
      document.dispatchEvent(new CustomEvent('sherlock-google',{detail:JSON.stringify(record)}));
      return true;
    }});
    if(!sent.result)throw Error('The overview has changed.');
    await feedback('OK','Sent visible results to Sherlock. Verify the preview.');
    await chrome.tabs.update(matches[0].id,{active:true});
  }catch(error){await feedback('!',error.message);}
});
