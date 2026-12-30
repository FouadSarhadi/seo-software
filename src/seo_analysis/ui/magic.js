// The first Keyword Magic report has its own source chooser and row actions.
if (byId('km-app')) {
  const config = byId('km-app').dataset;
  const one = s => document.querySelector(s);
  const all = s => [...document.querySelectorAll(s)];
  const el = (tag,text) => {
    const node = document.createElement(tag);
    node.textContent = text;
    return node;
  };
  const storeKey = 'km-history:'+config.project;
  const recent = JSON.parse(localStorage.getItem(storeKey)||'[]');
  if(config.seed && basket) {
    const path=location.pathname+location.search;
    localStorage.setItem(storeKey,JSON.stringify([[config.seed,path],...recent.filter(r=>r[1]!==path)].slice(0,20)));
  }
  all('[data-help]').forEach(b=>b.onclick=()=>byId('km-help').showModal());
  if(one('[data-history]')) one('[data-history]').onclick=()=>{
    const box=one('#km-history div');
    box.replaceChildren();
    for(const [label,path] of JSON.parse(localStorage.getItem(storeKey)||'[]')) {
      if(!path.startsWith('/seo/keyword-magic-tool?')) continue;
      const link=el('a',label);
      link.href=path;
      box.append(link);
    }
    if(!box.childElementCount) box.textContent='No previous keyword searches in this browser.';
    byId('km-history').showModal();
  };
  const siteForm=one('.owned-source form');
  const expand=byId('km-expand');
  const ideaList=byId('km-ideas');
  const message=byId('km-message');
  const ideaSeed=expand.elements.seed;
  const sourceLanguage=expand.elements.language;
  const sourceMarket=expand.elements.market;
  const start=byId('km-search');
  const providerBox=byId('km-sources');
  const saveIdeas=byId('km-save-ideas');
  const undoIdeas=byId('km-undo-ideas');
  const formToken=expand.elements.token.value;
  const suggestionKey=s=>s.normalize('NFKC').replace(/[ىیي]/g,'ی').replace(/ك/g,'ک')
    .replace(/[أإٱ]/g,'ا').replace(/[\u064b-\u065f\u0640\u200d-\u200f]/g,'')
    .replace(/[۰-۹٠-٩]/g,d=>String(d.charCodeAt(0)%16)).replace(/[\s\u200c]+/g,' ')
    .replace(/^[ ؟?!.،,؛]+|[ ؟?!.،,؛]+$/g,'').toLowerCase();
  if([...sourceLanguage.options].some(o=>o.value===config.language))sourceLanguage.value=config.language;
  async function postJson(endpoint,fields){
    const response=await fetch('/seo/discovery/'+endpoint,{method:'POST',body:fields});
    const data=await response.json();
    if(!response.ok)throw Error(data.detail||'Check the fields and try again.');
    return data;
  }
  function params(obj){
    return new URLSearchParams({token:formToken,project:config.project,catalog:config.catalog,...obj});
  }
  const ideaHistory=[];
  let displayed=null;
  function chosenIdeas(){
    return [...ideaList.querySelectorAll('input:checked')].map(c=>displayed.items[Number(c.value)]);
  }
  const includeSeed=byId('km-include-seed');
  const keepParents=byId('km-include-parent');
  const seedItem=term=>({term,sources:['Seed keyword'],surfaces:[]});
  const initialLanguage=sourceLanguage.value;
  const initialMarket=sourceMarket.value;
  function previewScope(){
    sourceLanguage.value=initialLanguage;
    sourceMarket.value=initialMarket;
  }
  const mergeIdeas=rows=>{
    const map=new Map();
    for(const r of rows){
      const k=suggestionKey(r.term);
      const old=map.get(k);
      if(!old){map.set(k,{...r});continue;}
      for(const field of ['sources','surfaces'])old[field]=[...new Set([...(old[field]||[]),...(r[field]||[])])];
    }
    return [...map.values()];
  };
  function selectedItems(){
    if(!displayed)return [];
    const chain=keepParents.checked?ideaHistory.filter(row=>row.market===displayed.market && row.language===displayed.language):[];
    const selected=chain.flatMap(row=>row.items.filter(r=>r.checked));
    return mergeIdeas([...(includeSeed.checked?[seedItem(chain[0]?.seed||displayed.seed)]:[]),...selected,...chosenIdeas()]);
  }
  function updateIdeas(){
    const any=Boolean(ideaList.childElementCount);
    const total=selectedItems().length;
    byId('km-picked').hidden=!any && !ideaHistory.length;
    byId('km-keep-parent').hidden=!ideaHistory.length;
    byId('km-selection').textContent=total+' selected';
    saveIdeas.hidden=!any && !ideaHistory.length;
    byId('km-mark').hidden=byId('km-unmark').hidden=!any;
    saveIdeas.disabled=!total;
    undoIdeas.hidden=!ideaHistory.length;
  }
  includeSeed.onchange=keepParents.onchange=updateIdeas;
  function showIdeas(items,note,seed,{track=false,live=false,language=sourceLanguage.value,market=sourceMarket.value.toUpperCase()}={}){
    if(track && displayed){
      const selected=new Set(chosenIdeas());
      ideaHistory.push({...displayed,items:displayed.items.map(item=>({...item,checked:selected.has(item)}))});
    }else if(!track){ideaHistory.length=0;includeSeed.checked=live;keepParents.checked=true;}
    const seen=new Set([suggestionKey(seed)]);
    for(const prev of ideaHistory){
      seen.add(suggestionKey(prev.seed));
      for(const item of prev.items)seen.add(suggestionKey(item.term));
    }
    const unique=items.filter(item=>{
      const key=suggestionKey(item.term);
      if(!key || seen.has(key))return false;
      seen.add(key);return true;
    });
    displayed={items:unique,note,seed,language,market};
    sourceLanguage.value=language;
    sourceMarket.value=market;
    ideaList.replaceChildren();
    ideaSeed.value=seed;
    const fragment=document.createDocumentFragment();
    unique.forEach(({term,sources,checked},i)=>{
      const label=el('label','');
      const check=el('input','');check.type='checkbox';check.value=i;check.checked=checked!==false;
      label.append(check,el('bdi',term),el('small',' · '+sources.join(', ')));
      const line=el('div','');
      if(unique[i].overlap!=null && !checked){
        const review=el('small',' · Review relevance');
        review.className='km-review-note';label.append(review);
      }
      line.append(label);
      if(term.length<=150){
        const deep=el('button','↗');
        deep.type='button';deep.title='Find suggestions for this phrase using selected sources';
        deep.setAttribute('aria-label','Explore '+term);
        deep.onclick=()=>lookup(term,true);
        line.append(deep);
      }
      fragment.append(line);
    });
    ideaList.append(fragment);
    message.textContent=unique.length+' distinct suggestions for “'+seed+'”. '+note;
    updateIdeas();
  }
  ideaList.onchange=updateIdeas;
  undoIdeas.onclick=()=>{
    const previous=ideaHistory.pop();
    const allPrevious=ideaHistory.splice(0);
    sourceMarket.value=previous.market;sourceLanguage.value=previous.language;
    const wasChecked=includeSeed.checked, wasKept=keepParents.checked;
    showIdeas(previous.items,previous.note,previous.seed);
    includeSeed.checked=wasChecked;keepParents.checked=wasKept;
    ideaHistory.push(...allPrevious);
    updateIdeas();
  };
  for(const id of ['km-mark','km-unmark'])byId(id).onclick=()=>{
    for(const input of ideaList.querySelectorAll('input'))input.checked=id==='km-mark';
    updateIdeas();
  };
  let requestNumber=0;
  async function lookup(seed,track=false,quick=false){
    seed=seed.trim();
    if(!seed){ideaSeed.focus();return;}
    if(track && displayed && (displayed.language!==sourceLanguage.value || displayed.market!==sourceMarket.value.toUpperCase())){
      message.textContent='Use Find suggestions to start a new search after changing market or language.';return;
    }
    if(!expand.reportValidity())return;
    if(seed.length>150){message.textContent='Use 150 characters or fewer to fetch suggestions.';return;}
    const id=++requestNumber;
    const launch=start?.querySelector('[type=submit]');
    const prompt=start?.querySelector('output');
    if(quick)launch.disabled=true;
    message.textContent='Checking your selected sources…';
    if(quick)prompt.textContent=message.textContent;
    const button=byId('km-find');
    button.disabled=true;
    const fields=new URLSearchParams(new FormData(expand));
    fields.set('seed',seed);
    try{
      const data=await postJson('suggest',fields);
      if(id!==requestNumber)return;
      const note=Object.entries(data.counts).map(([k,n])=>k+' '+(n??'unavailable')).join(' · ');
      const language=fields.get('language'),market=fields.get('market').toUpperCase();
      showIdeas(data.items,note,seed,{track,live:true,language,market});
      if(quick){
        prompt.textContent='';
        if(data.items.some(item=>item.checked)){
          await openIdeas(selectedItems(),seed,language,market,true);
        }else{
          providerBox.open=true;
          message.textContent+=' No close matches selected. Review the suggestions or open the seed alone.';
          expand.scrollIntoView({block:'center'});
        }
      }
    }catch(err){
      if(id===requestNumber){
        message.textContent=err.message;
        if(quick)prompt.textContent=err.message;
      }
    }finally{button.disabled=false;if(quick)launch.disabled=false;}
  }
  expand.onsubmit=e=>{e.preventDefault();lookup(ideaSeed.value);};
  async function openIdeas(items,seed,language,market,quick=false){
    if(!items.length){message.textContent='Choose at least one suggestion.';return;}
    if(!seed.trim()){message.textContent='Enter a seed first.';return;}
    saveIdeas.disabled=true;
    try{
      const data=await postJson('ideas',params({items:JSON.stringify(items),seed,language,market}));
      let target=new URL(data.url,location.href);
      const same=market.toUpperCase()===initialMarket.toUpperCase() && language===initialLanguage;
      if(same && config.measure)target.searchParams.set('measure',config.measure);
      if(config.overlay||config.baseSite)target.searchParams.set('site',config.overlay||config.baseSite);
      if(quick && one('[data-domain]').value.trim()){
        const join=new URLSearchParams(new FormData(siteForm));
        join.set('attach','1');join.set('supplement',target.searchParams.get('catalog'));join.set('seed','');
        const joined=await fetch(siteForm.action,{method:'POST',body:join});
        const scope=new URL(joined.url).searchParams.get('site');
        if(joined.ok && scope)target.searchParams.set('site',scope);
        else{
          const link=el('a','Open results without site data');
          link.href=target.href;
          start.querySelector('output').replaceChildren('Site comparison unavailable. ',link);
          saveIdeas.disabled=false;
          return;
        }
      }
      location.assign(target.href);
    }catch(err){
      providerBox.open=true;
      if(quick)start.querySelector('output').textContent=err.message;
      message.textContent=err.message;saveIdeas.disabled=false;
    }
  }
  saveIdeas.onclick=()=>openIdeas(selectedItems(),keepParents.checked && ideaHistory.length?ideaHistory[0].seed:displayed.seed,displayed.language,displayed.market);
  const openSeed=seed=>{
    if(!seed.trim()||!sourceMarket.checkValidity()){
      providerBox.open=true;message.textContent='Enter a seed and a two-letter market.';return;
    }
    openIdeas([seedItem(seed)],seed,sourceLanguage.value,sourceMarket.value);
  };
  byId('km-seed').onclick=()=>openSeed(ideaSeed.value);
  function googleIdeas(seed,record){
    previewScope();
    providerBox.open=true;
    showIdeas([...record.questions.map(term=>({term,sources:['Google'],surfaces:['Google questions']})),
      ...record.related.map(term=>({term,sources:['Google'],surfaces:['Google related searches']}))],
      'From your Google preview on '+record.date.slice(0,10)+'.',seed);
    expand.scrollIntoView({block:'center'});
  }
  all('[data-example]').forEach(b=>b.onclick=()=>{start.elements.seed.value=b.textContent;start.elements.seed.focus();});
  function explainSearch(){
    if(!start)return;
    const info=byId('km-disclosure');
    const names=[...expand.querySelectorAll('[name=provider]:checked')].map(input=>input.value);
    info.hidden=start.elements.catalog.value!=='discover';
    info.textContent=names.length?'Search sends only your seed and locale hints to '+names.join(', ')+'.':'Choose a source before searching.';
    start.querySelector('output').textContent='';
  }
  if(start){
    start.elements.catalog.onchange=explainSearch;
    expand.addEventListener('change',explainSearch);
    explainSearch();
  }
  if(start)byId('km-live').onclick=()=>{
    providerBox.open=true;
    ideaSeed.value=start.elements.seed.value;
    expand.scrollIntoView({block:'center'});
    ideaSeed.focus({preventScroll:true});
  };
  function validDomain(domain){
    const normalize=s=>s.toLowerCase().trim().replace(/^https?:\/\/(www\.)?|^www\./,'').split('/')[0];
    if(!siteForm || (domain && normalize(domain)!==normalize(config.site))) {
      one('[data-domain]').setCustomValidity('Use the connected project domain with saved Search Console data, or leave this field blank.');
      one('[data-domain]').reportValidity();
      return false;
    }
    return true;
  }
  function useSite(domain,seed,rid,supplement) {
    if(!validDomain(domain))return;
    if(rid)siteForm.elements.source.value=rid;
    if(siteForm.elements.supplement)siteForm.elements.supplement.value=supplement||'';
    siteForm.elements.seed.value=seed;
    siteForm.requestSubmit();
  }
  if(siteForm)siteForm.addEventListener('submit',async e=>{
    if(!siteForm.elements.supplement?.value || config.catalog!==siteForm.elements.supplement.value)return;
    e.preventDefault();
    const button=siteForm.querySelector('button');
    button.disabled=true;
    try{
      const response=await fetch(siteForm.action,{method:'POST',body:new URLSearchParams(new FormData(siteForm))});
      if(!response.ok)throw Error((await response.json()).detail);
      const current=new URL(location.href), joined=new URL(response.url);
      if(!joined.searchParams.has('site'))throw Error('Could not attach this report.');
      current.searchParams.set('catalog',config.catalog);
      current.searchParams.set('site',joined.searchParams.get('site'));
      current.searchParams.set('seed',siteForm.elements.seed.value);
      current.searchParams.delete('evidence');
      location.assign(current.href);
    }catch(err){
      providerBox.open=true;message.textContent=err.message;button.disabled=false;
    }
  });
  if(one('[data-domain]')) one('[data-domain]').oninput=e=>e.target.setCustomValidity('');
  if(start) start.onsubmit=e=>{
    const source=start.elements.catalog.value;
    const domain=one('[data-domain]').value.trim();
    if(source==='discover'){
      e.preventDefault();
      if(domain && !validDomain(domain))return;
      const seed=start.elements.seed.value.trim();
      if(!seed || seed.length>150){start.querySelector('output').textContent='Enter a keyword of up to 150 characters.';return;}
      ideaSeed.value=seed;
      if(!expand.checkValidity()){providerBox.open=true;expand.reportValidity();return;}
      lookup(seed,false,true);
    }else if(source==='setup'){
      e.preventDefault();
      if(domain){start.querySelector('output').textContent='Open the seed first, then choose Add site performance.';return;}
      openSeed(start.elements.seed.value);
    }else if(domain || source.startsWith('site:')){
      e.preventDefault();
      const siteOnly=source.startsWith('site:')||start.elements.catalog.selectedOptions[0].dataset.siteOnly==='1';
      useSite(domain,start.elements.seed.value,source.startsWith('site:')?source.slice(5):'',siteOnly?'':source);
    }
  };
  if(one('[data-site-go]')) one('[data-site-go]').onclick=()=>useSite(one('[data-domain]').value,config.seed,'',config.catalog);
  const filterSource=one('.magic-filters [name=catalog]');
  if(filterSource)filterSource.onchange=()=>{
    for(const input of all('.magic-filters input[name=site],.magic-filters input[name=measure],.magic-filters input[name=evidence]'))input.disabled=true;
  };
  if(byId('km-measure'))byId('km-measure').onchange=e=>location.assign(e.target.value);
  if(byId('km-import'))byId('km-import').onclick=()=>{
    const panel=one('.source-import');
    byId('km-data').open=panel.open=true;
    panel.scrollIntoView({block:'center'});
    panel.querySelector('input[type=file]').focus({preventScroll:true});
  };
  if(one('[data-dismiss]')) one('[data-dismiss]').onclick=e=>e.currentTarget.parentElement.remove();
  for(const button of all('[data-range]')) button.onclick=()=>{
    const f=button.form;
    [f.elements.min_difficulty.value,f.elements.max_difficulty.value]=button.dataset.range.split(',');
    f.requestSubmit();
  };
  all('.magic-menu').forEach(menu=>menu.addEventListener('toggle',()=>{
    if(!menu.open)return;
    const box=menu.querySelector('div');
    box.style.left='0px';
    const rect=box.getBoundingClientRect();
    box.style.left=Math.min(0,innerWidth-rect.right-12)+'px';
  }));
  document.addEventListener('click',e=>{
    for(const menu of all('.magic-menu[open]')) if(!menu.contains(e.target) && !e.target.closest('[data-language-menu]'))menu.open=false;
  });
  if(one('[data-language-menu]')) one('[data-language-menu]').onclick=()=>{
    one('.magic-menu.source').open=true;
    one('.magic-menu [name=language]').focus();
  };
  if(basket) {
    const mini=byId('km-mini');
    const status=byId('km-status');
    const popup=byId('km-list');
    const quick=byId('km-quick');
    const change=one('[data-change-list]');
    const listKey='km-list:'+JSON.stringify([config.project,config.market]);
    let active=localStorage.getItem(listKey);
    let rowButton;
    if(![...(quick.elements.list?.options||[])].some(o=>o.value===active)) active='';
    function showList(){
      change.hidden=!active;
      if(active) status.textContent='Adding to '+active;
    }
    showList();
    for(const b of all('[data-jump]')) b.onclick=()=>{
      const block=byId(b.dataset.jump);
      block.scrollIntoView({block:'center'});
      block.querySelector('input:not([type=hidden]),select,button').focus({preventScroll:true});
    };
    one('[data-settings]').onclick=()=>{
      const menu=one('.magic-filters .column-menu');
      menu.open=true;
      menu.querySelector('summary').focus();
    };
    one('[data-update]').onclick=()=>{
      byId('km-data').open=true;
      byId('km-data').scrollIntoView({block:'center'});
      status.textContent='Choose a newer saved report or import updated measurements.';
    };
    function choose(b){
      rowButton=b;
      quick.querySelector('output').textContent='';
      popup.querySelector('strong').textContent=quick.elements.list?'Choose or create a list':'Create a first list';
      popup.showModal();
      quick.elements.new_list.focus();
    }
    change.onclick=()=>choose(null);
    async function save(b,name,fresh){
      if(!name){quick.querySelector('output').textContent='Enter a list name.';return;}
      if(!b && !fresh){active=name;localStorage.setItem(listKey,name);showList();popup.close();return;}
      if(!b){quick.querySelector('output').textContent='Choose a saved list here. Use Send keywords to create another.';return;}
      b.disabled=true;
      quick.querySelector('button').disabled=true;
      const form=new URLSearchParams();
      for(const field of ['token','project','catalog']) form.set(field,basket.elements[field].value);
      form.set('row',b.dataset.plus);
      form.set(fresh?'new_list':'list',name);
      if(quick.elements.list_market)form.set('list_market',quick.elements.list_market.value);
      try{
        const reply=await fetch(basket.action,{method:'POST',body:form});
        if(!reply.ok) throw Error((await reply.json().catch(()=>({}))).detail||'Check the list name and market.');
        const url=new URL(reply.url);
        if(url.pathname!=='/seo/saved-keywords')throw Error('Cannot verify save.');
        active=url.searchParams.get('list')||name;
        localStorage.setItem(listKey,active);
        if(fresh){
          let existing=quick.elements.list;
          if(!existing){existing=el('select','');existing.name='list';existing.setAttribute('aria-label','Existing list');quick.prepend(existing);}
          existing.add(new Option(active,active,true,true));
          quick.elements.new_list.value='';
        }
        popup.close();showList();
        b.textContent='✓';
        status.textContent=active+' · '+url.searchParams.get('notice');
      }catch(err){
        active='';localStorage.removeItem(listKey);
        if(!popup.open)choose(b);
        quick.querySelector('output').textContent=err.message;
      }finally{b.disabled=false;quick.querySelector('button').disabled=false;}
    }
    for(const b of all('[data-plus]')) b.onclick=()=>active?save(b,active,false):choose(b);
    quick.onsubmit=e=>{
      e.preventDefault();
      const fresh=quick.elements.new_list.value.trim();
      save(rowButton,fresh||quick.elements.list?.value,Boolean(fresh));
    };
    const number=n=>typeof n==='number'?n.toLocaleString('en-US'):'—';
    function pair(parent,label,value,href){
      const item=el('div','');item.className='km-pair';
      const text=el(href?'a':'bdi',label);
      if(href && /^https?:\/\//i.test(href)){text.href=href;text.rel='noopener noreferrer';text.target='_blank';}
      item.append(text,el('span',value));parent.append(item);
    }
    let currentTerm,currentButton,currentData,requestId=0;
    const result=one('[data-results]');
    const notice=one('[data-google-status]');
    const key=()=> 'km-observation:'+JSON.stringify([config.project,basket.elements.catalog.value,currentTerm]);
    const panels=['questions','related'];
    let allItems=[];
    function renderLists(data,record){
      const reported=new Map(panels.flatMap(name=>data[name]).map(r=>[r.term,r]));
      const seen=new Set([suggestionKey(currentTerm),'']);
      const groups={questions:[],related:[]};
      function add(name,row){
        const normalized=suggestionKey(row.term);
        if(seen.has(normalized))return;
        seen.add(normalized);
        groups[name].push(row);
      }
      for(const name of panels)for(const term of record?.[name]||[]){
        add(name,{...reported.get(term),term,source:'Google'});
      }
      for(const name of panels)for(const row of data[name])add(name,row);
      allItems=[];
      for(const name of panels){
        const panel=one('[data-'+name+']');
        panel.replaceChildren();
        one('[data-count="'+name+'"]').textContent='('+groups[name].length+')';
        const fragment=document.createDocumentFragment();
        for(const r of groups[name]){
          const line=el('div','');line.className='km-pair';
          const label=el('div','');
          const link=el(r.row==null?'button':'a',r.term);
          if(r.row!=null){
            const next=new URL(location.pathname,location.origin);
            next.search=new URLSearchParams({project:config.project,catalog:config.catalog,seed:r.term,mode:'broad'});
            if(config.overlay)next.searchParams.set('site',config.overlay);
            if(config.measure)next.searchParams.set('measure',config.measure);
            link.href=next.href;
          }else{
            link.type='button';
            link.title='Open this suggestion as a new research keyword';
            link.onclick=()=>{mini.close();openIdeas([{term:r.term,sources:[r.source],surfaces:[name==='questions'?'Question':'Related']}],r.term,initialLanguage,initialMarket);};
          }
          link.dir='auto';
          label.append(link,el('small',r.source));
          line.append(label,el('span',number(r.volume)));
          fragment.append(line);
          allItems.push({term:r.term,sources:[r.source],surfaces:[name==='questions'?'Question':'Related']});
        }
        panel.append(fragment);
        if(!groups[name].length)panel.textContent='No suggestions yet';
      }
      byId('km-all-ideas').hidden=!allItems.length;
    }
    byId('km-all-ideas').onclick=()=>{
      mini.close();previewScope();providerBox.open=true;showIdeas(allItems,'From the keyword preview.',currentTerm);
      expand.scrollIntoView({block:'center'});
    };
    function observation(record){
      result.replaceChildren();
      result.append(el('small','Google · browser observation · '+record.date.slice(0,10)+' · location unverified'));
      const ownDomain=config.site?new URL(config.site).hostname.replace(/^www\./,''):'';
      const belongs=url=>ownDomain && (new URL(url).hostname===ownDomain || new URL(url).hostname.endsWith('.'+ownDomain));
      const position=record.organic.findIndex(r=>belongs(r.url));
      if(ownDomain)result.append(el('p',ownDomain+' · '+(position<0?'Not in captured organic links':'Organic link '+(position+1))+' · '+(record.answer?(record.links.some(belongs)?'Cited in AI Overview':'No matching visible AI citation'):'AI citations unknown')));
      if(record.questions.length||record.related.length){
        const open=el('button','Review questions and related searches');
        open.type='button';
        open.onclick=()=>{mini.close();googleIdeas(currentTerm,record);};
        result.append(open);
      }
      if(record.answer){
        const answer=el('details','');
        answer.append(el('summary','AI Overview · '+record.links.length+' links'),el('p',record.answer));
        for(const url of record.links)pair(answer,new URL(url).hostname,'↗',url);
        result.append(answer);
      }else result.append(el('small','No readable AI Overview detected.'));
      for(const [i,r] of record.organic.entries())pair(result,(i+1)+' · '+(r.title||new URL(r.url).hostname),'↗',r.url);
      const features=[record.answer?'AI Overview':'',record.questions.length?'People also ask':'',record.related.length?'Related searches':''].filter(Boolean);
      one('[data-live-sf]').textContent=features.join(', ')||'—';
      const sf=currentButton?.closest('tr')?.querySelector('td:nth-last-child(2) [data-peek]');
      if(sf){sf.textContent=features.length||'—';sf.title='Observed in your browser · '+record.date.slice(0,10);}
    }
    function insights(data){
      const info=one('[data-insight]');
      info.replaceChildren();
      const row=data.row;
      if(row.intent_clue)info.append(el('small','Inferred from the wording · '+row.intent_clue));
      if(row.site_days){
        info.append(el('strong','Search Console · all countries and devices'));
        info.append(el('div',number(row.site_clicks)+' clicks · '+number(row.site_impressions)+' impressions · '+number(row.site_ctr)+'% CTR · position '+number(row.site_position)));
        if(row.benchmark)info.append(el('small','Other '+row.benchmark.peers+' queries in this rank band averaged '+row.benchmark.ctr+'% CTR. Gap at that rate: '+number(row.site_gap)+' clicks. Compare intent before acting.'));
      }
      const dataSet=data.analysis;
      if(dataSet?.pages){
        info.append(el('strong','Observed competition'));
        info.append(el('div',dataSet.domains+(dataSet.domains===1?' domain in ':' domains in ')+dataSet.pages+(dataSet.pages===1?' organic link':' organic links')+' · '+dataSet.title_matches+' of '+dataSet.titled+' titles with this phrase'));
        if(dataSet.peers.length){
          const peers=el('details','');
          peers.append(el('summary','Other domains in these results'));
          for(const p of dataSet.peers)pair(peers,p.domain,p.pages);
          info.append(peers);
        }
        if(dataSet.also_organic.length)info.append(el('small','Both cited and ranking · '+dataSet.also_organic.join(', ')));
      }
      info.hidden=!info.childElementCount;
    }
    function showReport(data){
      currentData=data;
      const row=data.row;currentTerm=row.term;
      one('#km-mini header bdi').textContent=currentTerm;
      one('#km-mini header a').href=currentButton.closest('tr').querySelector('td:nth-child(2) a').href;
      const countries=one('[data-countries]');
      countries.replaceChildren();
      one('[data-global]').textContent=number(data.reported_global);
      one('[data-global]').title=data.reported_global==null?'No worldwide estimate':'Reported global volume';
      for(const [country,volume] of Object.entries(data.countries))pair(countries,country,number(volume));
      if(!countries.childElementCount)pair(countries,'Catalog volume',number(row.volume));
      if(row.sources?.length) countries.append(el('small',row.sources.join(' · ')));
      if(data.measurements)countries.append(el('small','Added by '+data.measurements.provider+' · '+data.measurements.observed+' · '+row.filled_fields.join(', ')));
      if(row.measured_provider)countries.append(el('small','Measured by '+row.measured_provider+' · '+row.measured_date));
      const metrics=one('[data-metrics]');
      metrics.replaceChildren();
      const kd=row.difficulty;
      pair(metrics,'KD',kd==null?'—':(kd>=85?'Very hard':kd>=70?'Hard':kd>=50?'Difficult':kd>=30?'Possible':kd>=15?'Easy':'Very easy')+' ('+kd+'%)');
      const capture=data.capture;
      pair(metrics,'SF',capture?.results.filter(r=>r.kind==='feature').map(r=>r.title).join(', ')||'—');
      metrics.lastChild.lastChild.dataset.liveSf='';
      pair(metrics,'Intent',row.intent||'—');
      pair(metrics,'CPC',row.cpc_usd==null?'—':'$'+row.cpc_usd);
      const trend=data.reported_trend.length?data.reported_trend:data.trend;
      if(trend.length>1){
        const chart=el('div','');chart.className='km-trend';
        const peak=Math.max(1,...trend.map(p=>p.volume||0));
        for(const p of trend){
          const block=el('span','');
          block.title=p.date+' · '+number(p.volume);
          block.setAttribute('aria-label',block.title);
          block.style.height=p.volume==null?'0%':Math.max(3,100*p.volume/peak)+'%';
          chart.append(block);
        }
        metrics.append(el('small',data.reported_trend.length?'Monthly volume':'Volume by snapshot'),chart);
      }else pair(metrics,'Trend',row.trend_signal||'—');
      if(row.trend_signal)metrics.append(el('small','Relative interest from Trends, not searches.'));
      renderLists(data,data.google);
      insights(data);
      result.replaceChildren();
      if(data.google)observation(data.google);
      else if(capture){
        result.append(el('small',[capture.observed_at,capture.requested_market,capture.device,capture.status].join(' · ')));
        for(const r of capture.results)pair(result,(r.kind==='organic'?r.rank:r.kind)+' · '+(r.title||r.url),'↗',r.url);
      }else result.textContent='No saved Google results in this scope.';
      result.append(el('small','Page AS · Ref. Domains · Keywords — no comparable source'));
    }
    async function readOverview(button){
      const url=new URL(location.href);
      url.searchParams.set('peek',button.dataset.peek);
      const response=await fetch(url);
      if(!response.ok)throw Error();
      return await response.json();
    }
    async function peek(button){
      const id=++requestId;
      status.textContent='Loading overview…';
      try{
        const data=await readOverview(button);
        if(id!==requestId)return;
        status.textContent='';showList();notice.textContent='';
        currentButton=button;
        showReport(data);
        mini.showModal();
        mini.scrollTop=0;
        const last=localStorage.getItem(key());
        if(last && !data.google){
          try{await receive(JSON.parse(last));}catch{notice.textContent='Open Google to refresh the saved preview.';}
        }
      }catch{status.textContent='Could not load this overview. Reload the catalog and try again.';}
    }
    for(const b of all('[data-peek]'))b.onclick=()=>peek(b);
    const google=one('[data-google]');
    google.onclick=()=>{
      const url=new URL('https://www.google.com/search');
      url.searchParams.set('q',currentTerm);
      if(config.market)url.searchParams.set('gl',config.market.toLowerCase());
      if(config.language)url.searchParams.set('hl',config.language);
      window.open(url.href,'_blank','noopener,noreferrer');
      notice.textContent='Click the Sherlock extension on the Google tab to add visible questions and related searches.';
    };
    async function receive(record){
      if(record.query!==currentTerm)throw Error('Wrong keyword');
      const id=++requestId;
      const cacheKey=key();
      const button=currentButton;
      renderLists(currentData,record);
      observation(record);
      notice.textContent='Saving to this project…';
      try{
        await postJson('google-preview',params({row:button.dataset.peek,record:JSON.stringify(record)}));
        localStorage.removeItem(cacheKey);
        if(id!==requestId || !mini.open)return;
        const fresh=await readOverview(button);
        if(id!==requestId || !mini.open)return;
        showReport(fresh);
        notice.textContent='Saved in this project · location unverified';
      }catch{
        if(id===requestId)notice.textContent='Preview only. Saving or refreshing failed. Check the query and date.';
      }
    }
    document.addEventListener('sherlock-google',async e=>{
      if(!mini.open)return;
      try{await receive(JSON.parse(e.detail));}
      catch{notice.textContent='Check that the Google search matches the open keyword.';}
    });
  }
}
