const extractVisible = () => {
  if(location.hostname!=='www.google.com' || location.pathname!=='/search' ||
      document.querySelector('#captcha-form,#recaptcha,[aria-label="reCAPTCHA"],form[action*="/sorry/"]'))return null;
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
  const unique = a=>[...new Set(a.filter(Boolean))];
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
    if(organic.length===100)break;
  }
  const folds=s=>s.replace(/[\u200c-\u200f]/g,' ').replace(/\s+/g,' ').trim();
  // Localized headings are a fallback when Google changes the CSS classes on a block.
  const headings=select(document,'h2,h3,[role=heading]');
  function section(pattern,selector){
    const result=[];
    for(const head of headings){
      if(!pattern.test(folds(head.innerText)))continue;
      let node=head.parentElement;
      for(let i=0;node&&i<5;i++,node=node.parentElement){
        if(['search','rso','main','center_col','botstuff'].includes(node.id)
          || node.matches('body,main,[role=main]')||node.querySelector('a h3'))break;
        const found=select(node,selector);
        if(found.length){result.push(...found);break;}
      }
    }
    return result;
  }
  const pairControls=section(/^(People also ask|Others want to know|(?:افراد|مردم) .{0,42}(?:می پرسند|پرسیده اند))$/i,
                             '[role=button],button,summary,[data-q]');
  const questions=unique([...select(document,'[data-q],.related-question-pair [role=button],.related-question-pair summary,[data-sgrd] [role=button]'),...pairControls].map(n=>{
    if(n.closest('#tads,#bottomads,[data-text-ad]'))return '';
    const value=(n.dataset.q||n.innerText).split('\n')[0].trim();
    if(value.length<2||value.length>300||/^(feedback|show more|more|بازخورد|بیشتر)$/i.test(value))return '';
    return n.closest('.related-question-pair')||/[?؟]$/.test(value)||n.dataset.q&&pairControls.includes(n)?value:'';
  }));
  const extraRelated=section(/^(Related searches|People also search for|Explore more|جستجوهای مرتبط|جستجو های مرتبط|(?:افراد|مردم) .{0,55}جستجو می کنند)$/i,
                             'a[href*="/search?"]');
  const related=unique([...select(document,'#bres a[href],#botstuff [data-snhf] a[href],#botstuff a[href*="/search?"]'),...extraRelated].map(a=>{
    if(a.closest('#tads,#bottomads,[data-text-ad],#foot,[role=navigation]'))return '';
    const u=new URL(a.href);
    if(u.hostname!=='www.google.com'||u.pathname!=='/search')return '';
    const candidate=u.searchParams.get('q')?.trim();
    return candidate&&candidate!==query&&candidate.length<=300?candidate:'';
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
    if(!matches.length){
      const receivers=[];
      for(const t of await chrome.tabs.query({url:'http://127.0.0.1/seo/data-providers*'})){
        if(new URL(t.url).port!=='8766')continue;
        const [active]=await chrome.scripting.executeScript({target:{tabId:t.id},func:()=>!!document.querySelector('#receive-google:checked')});
        if(active.result)receivers.push(t.id);
      }
      if(receivers.length===1){
        const [saved]=await chrome.scripting.executeScript({target:{tabId:receivers[0]},args:[result],func:async record=>{
          const form=document.querySelector('#capture-topic');
          if(!form?.querySelector('#receive-google:checked'))return false;
          const body=new FormData(form);
          body.set('record',new Blob([JSON.stringify(record)],{type:'application/json'}),'result.json');
          const response=await fetch('/seo/data-providers/capture',{method:'POST',body});
          if(!response.ok)return false;
          const data=await response.json();
          form.querySelector('output').textContent=record.query+' · '+data.related+' related searches · '+data.questions+' questions saved';
          return true;
        }});
        if(!saved.result)throw Error('Could not save the Google capture.');
        await feedback('OK','Saved. Follow a related search or analyze saved searches in Sherlock.');
        return;
      }
      if(receivers.length>1)throw Error('Keep only one collection receiver checked.');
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
