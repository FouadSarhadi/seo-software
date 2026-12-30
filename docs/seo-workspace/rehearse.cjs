
const {chromium}=require(process.argv[2]);
(async()=>{
const browser=await chromium.launch({channel:'msedge',headless:true});
try {
const context=await browser.newContext(); const p=await context.newPage(); p.setDefaultTimeout(4000);
p.on('pageerror',e=>failures.push(e.message));
const origin='http://127.0.0.1:'+process.argv[3]+'/'; const root=origin+'seo/';
let failures=[],external=[];
await context.route('**/*',route=>{
const url=route.request().url();
if(url.startsWith(origin))return route.continue();
external.push(url);return route.abort();
});
if(process.argv.includes('--practice')){
  const assert=require('node:assert/strict');
  for(const width of [1340,390]){
    await p.setViewportSize({width,height:810});
    const snap=async name=>{if(process.env.SHERLOCK_VIEW)await p.screenshot({path:'.pytest_cache/'+name+width+'.png'});};
    await p.goto(origin);
    await p.getByRole('status').getByText('Olive oil demo',{exact:true}).click();
    const search=p.locator('#km-search');
    const example=search.locator('option').filter({hasText:'Illustrative demo'});
    await search.locator('[name=catalog]').selectOption(await example.first().getAttribute('value'));
    await search.locator('[name=seed]').fill('olive oil');
    await snap('start');
    await search.getByRole('button',{name:'Search',exact:true}).click();
    await p.locator('[data-basket]').waitFor();
    await snap('all');
    const menu=(name)=>p.locator('.magic-menu').filter({has:p.locator('[name=min_'+name+']')});
    await menu('difficulty').locator('summary').click();
    assert.equal(await p.locator('.km-band').count(),6);
    await menu('difficulty').locator('[name=max_difficulty]').fill('49');
    await snap('kd');
    await menu('difficulty').getByRole('button',{name:'Apply range'}).click();
    await menu('volume').locator('summary').click();
    await menu('volume').locator('[name=min_volume]').fill('5000');
    await menu('volume').getByRole('button',{name:'Apply range'}).click();
    await p.waitForURL(/min_volume=5000/);
    assert.equal(await p.locator('[data-plus]').count(),5);
    assert((await p.locator('.km-tools').innerText()).includes('116,400'));
    await p.getByRole('button',{name:'Preview extra virgin olive oil',exact:true}).click();
    await p.locator('#km-mini[open]').waitFor();
    assert((await p.locator('#km-mini').innerText()).includes('Possible (48%)'));
    assert((await p.locator('[data-questions]').innerText()).includes('6,600'));
    await snap('mini');
    await p.getByRole('button',{name:'Close overview'}).click();
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Page overflow');
    await p.locator('[data-plus]').first().click();
    const popup=p.locator('#km-quick');
    if(width>400){
      await popup.locator('[name=new_list]').fill('Month 1 Focus');
      await snap('save');
      await popup.getByRole('button',{name:'Confirm list'}).click();
      await p.locator('#km-status').filter({hasText:'1 added'}).waitFor();
      await p.locator('[data-plus]').nth(1).click();
      await p.locator('[data-plus]').nth(1).filter({hasText:'✓'}).waitFor();
    }else{
      await p.locator('[data-plus]').first().filter({hasText:'✓'}).waitFor();
    }
    await p.locator('[data-jump="km-export"]').click();
    const file=p.waitForEvent('download');
    await p.locator('#km-export button[value=xlsx]').click();
    assert((await file).suggestedFilename().endsWith('.xlsx'));
    await p.locator('#km-status + button + a').click();
    assert((await p.locator('main').innerText()).includes('Month 1 Focus'));
    await p.goBack();
    await p.getByRole('button',{name:'Preview extra virgin olive oil',exact:true}).click();
    await p.locator('#km-mini[open]').waitFor();
    const trial={
      query:'extra virgin olive oil',date:'2026-03-01T10:00:00Z',answer:'Example',links:['https://olive.example.test/'],
      organic:[{title:'Extra virgin olive oil',url:'https://olive.example.test/guide'}],
      questions:['Is it healthy?','what is extra virgin olive oil','What is the shelf life?',
        'How is it made?','Is it expensive?','Can I bake with this?','Is it healthy?'],
      related:['extra virgin olive oil','best olive oils','best olive oils','olive oil cake',
        'oil shop','olive press','olive tasting','graza olive oil']
    };
    await p.evaluate(obs=>document.dispatchEvent(new CustomEvent('sherlock-google',{detail:JSON.stringify(obs)})),trial);
    await p.locator('[data-google-status]').filter({hasText:'Saved in this project'}).waitFor();
    assert((await p.locator('[data-results]').innerText()).includes('Cited in AI Overview'));
    assert((await p.locator('[data-insight]').innerText()).includes('1 of 1 titles'));
    await snap('observed');
    await p.reload();
    await p.getByRole('button',{name:'Preview extra virgin olive oil',exact:true}).click();
    await p.locator('#km-mini[open]').waitFor();
    for(const panel of ['questions','related']){
      const list=p.locator('[data-'+panel+']');
      const count=await list.locator('.km-pair').count();
      assert(count>=6);
      assert.equal(await p.locator('[data-count="'+panel+'"]').innerText(),'('+count+')');
      assert.equal(await list.locator('small').filter({hasText:'Google'}).count(),6);
      assert(await list.evaluate(el=>el.scrollHeight>el.clientHeight));
    }
    assert((await p.locator('[data-questions] .km-pair').filter({hasText:'what is extra virgin olive oil'}).innerText()).includes('6,600'));
    assert((await p.locator('[data-related] .km-pair').filter({hasText:'graza olive oil'}).innerText()).includes('40,500'));
    await p.getByText('Review questions and related searches').click();
    assert.equal(await p.locator('#km-ideas input').count(),12);
    await p.locator('#km-save-ideas').click();
    await p.locator('[data-basket]').getByText('best olive oils',{exact:true}).waitFor();
    assert.equal(await p.locator('[data-plus]').count(),12);
    assert((await p.locator('[data-basket] tr').filter({hasText:'graza olive oil'}).innerText()).includes('40,500'));
    const requestFeed=root+'discovery/suggest';
    let calls=0;
    const synthetic=async route=>{
      const request=new URLSearchParams(route.request().postData());
      assert.deepEqual(request.getAll('provider'),['Bing','DuckDuckGo','Yahoo','Qwant']);
      const seed=request.get('seed');
      calls++;
      assert(['olive oil','olive oil cake'].includes(seed));
      const phrases=seed==='olive oil'?['olive oil cake','olive oil benefits','motor oil']:['olive oil','olive oil benefits','olive oil cake recipe'];
      return route.fulfill({json:{counts:{Bing:3},items:phrases.map(term=>({term,sources:['Bing'],
        surfaces:['Autocomplete'],overlap:term==='motor oil'?.5:1,checked:term!=='motor oil'}))}});
    };
    await context.route(requestFeed,synthetic);
    await p.goto(origin);
    await p.getByRole('status').getByText('Olive oil demo',{exact:true}).click();
    await search.locator('[name=catalog]').selectOption('discover');
    await search.locator('[name=seed]').fill('olive oil');
    assert((await p.locator('#km-disclosure').innerText()).includes('DuckDuckGo'));
    await search.getByRole('button',{name:'Search',exact:true}).click();
    await p.locator('[data-basket]').getByText('olive oil cake',{exact:true}).waitFor();
    assert.equal(await p.locator('[data-plus]').count(),3);
    assert.equal(await p.locator('[data-basket]').getByText('motor oil',{exact:true}).count(),0);
    await p.locator('#km-sources summary').click();
    await p.locator('#km-expand [name=seed]').fill('olive oil');
    await p.locator('#km-find').click();
    await p.getByRole('button',{name:'Explore olive oil cake',exact:true}).click();
    await p.getByRole('button',{name:'Explore olive oil cake recipe',exact:true}).waitFor();
    assert.equal(await p.locator('#km-ideas input').count(),1,'No loops or duplicated siblings');
    assert.equal(await p.locator('#km-selection').innerText(),'4 selected');
    await p.locator('#km-undo-ideas').click();
    assert.equal(await p.locator('#km-ideas input:checked').count(),2);
    assert.equal(await p.locator('#km-selection').innerText(),'3 selected');
    assert.equal(calls,3);
    await context.unroute(requestFeed,synthetic);
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Source list overflow');
    await snap('ideas');
    console.log('SR2 filters, overview, list, Excel, persisted Google suggestions and discovery OK',width);
  }
}
if(process.argv.includes('--practice')){
  const assert=require('node:assert/strict');
  const button=name=>p.getByRole('button',{name,exact:true});
  for(const width of [1440,390]){
    await p.setViewportSize({width,height:855});
    await p.goto(origin);
    await p.getByText('Research keywords',{exact:true}).click();
    const search=p.locator('form[action="/seo/discovery/catalog"]');
    if(!await search.isVisible())await p.locator('#km-data>summary').click();
    await search.locator('[name=seed]').fill('\u062e\u0648\u062f\u0631\u0648');
    await button('Find related keywords').click();
    await p.waitForURL(/catalog=.*device=mobile|device=mobile.*catalog=/);
    const table=p.locator('[data-basket]');
    assert.equal(await table.locator('input[name=row]').count(),3);
    await p.getByRole('link',{name:'Questions',exact:true}).click();
    await p.waitForURL(/questions=yes/);
    const term=await table.locator('tbody bdi').first().innerText();
    assert(term.includes('\u061f'));
    await table.locator('input[name=row]').check();
    await table.locator('[name=new_list]').fill('Suggestions '+width);
    await button('Save selected rows').click();
    await p.waitForURL(/saved-keywords/);
    await p.reload();
    await p.locator('input[name=term]').first().check();
    await button('Add selected to brief').click();
    await p.waitForURL(/topic-research/);
    assert((await p.locator('#project-brief').innerText()).includes(term));
    await p.goBack();
    await p.getByText('Plan entire list',{exact:true}).click();
    await p.waitForURL(/keyword-strategy-builder/);
    assert((await p.locator('main').innerText()).includes(term));
    await p.getByText('Audit a sample site',{exact:true}).click();
    await button('Audit sample site').click();
    const issue=p.locator('main a[href*="seo.missing-title"]').first();
    await issue.waitFor({timeout:30000});
    const auditView=async name=>{
      if(process.env.SHERLOCK_VIEW)await p.screenshot({path:'.pytest_cache/sa-'+name+width+'.png'});
      assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Site audit overflow on '+name);
    };
    await p.locator('.sa-board').first().waitFor();
    await auditView('overview');
    await p.locator('[data-share="sa-method"]').first().click();
    assert(await p.locator('#sa-method').isVisible());
    await p.keyboard.press('Escape');
    await p.locator('[data-share="sa-unblock"]').click();
    await p.locator('#sa-unblock a').click();
    assert((await p.locator('.sa-table tr').filter({hasText:'OAI-SearchBot'}).innerText()).includes('1'));
    await p.locator('.sa-table tr').filter({hasText:'OAI-SearchBot'}).getByRole('link').click();
    assert((await p.locator('.sa-table tbody').innerText()).includes('/practice-site/cars'));
    await p.locator('.sa-tabs a').first().click();
    await p.locator('.sa-plot.error a.sa-num').click();
    await auditView('issues');
    const broken=p.locator('.sa-issue-row').filter({hasText:'4XX status code'});
    assert((await broken.innerText()).includes('2 pages'));
    await broken.getByRole('link',{name:'2 pages',exact:true}).click();
    const rows=p.locator('.sa-detail tbody tr');
    assert.equal(await rows.count(),2);
    assert.equal(await rows.locator('.sa-code.sa-bad').filter({hasText:'404'}).count(),2);
    assert.equal(await rows.locator('a.sa-out[target="_blank"]').count(),2);
    await auditView('detail');
    await p.locator('.sa-detail [data-share^="sa-help-"]').click();
    const how=p.locator('.sa-repair[open]');
    assert((await how.innerText()).includes('About the issue'));
    await auditView('repair');
    await how.getByRole('button',{name:'Close'}).click();
    await p.locator('.sa-detail [data-share="sa-share"]').click();
    assert((await p.locator('#sa-share textarea').inputValue()).includes('4XX status code'));
    await p.keyboard.press('Escape');
    await rows.first().locator('[name=pick]').check();
    assert(await p.locator('[data-sa-all]').evaluate(el=>el.indeterminate));
    const partial=p.waitForEvent('download');
    await p.locator('#sa-selected button').click();
    assert((await partial).suggestedFilename().endsWith('.csv'));
    await rows.first().getByRole('link',{name:/View broken links/}).click();
    assert.equal(await rows.count(),1);
    assert((await rows.innerText()).includes('Old price list'));
    await p.locator('.sa-tabs a').first().click();
    await issue.click();
    await p.locator('main table a').first().click();
    await p.locator('main input[name=url][type=hidden]').first().waitFor({state:'attached'});
    await button('Fix the missing title and recrawl').click();
    const evidence=p.locator('[aria-label="Repair verification"]');
    await evidence.waitFor({timeout:30000});
    await p.reload();
    assert((await evidence.innerText()).includes('Fixed'));
    await evidence.getByText('Return to Dashboard').click();
    await p.waitForURL(/dashboard/);
    assert(await p.locator('.dash-grid a[href*="audit="]').count());
    console.log('Practice keyword to brief and plan, issue to repair and Dashboard OK',width);
  }
  assert.deepEqual([failures,external],[[],[]]);
  return;
}
if(process.argv.includes('--pilot')){
  const assert=require('node:assert/strict');
  for(const width of [1440,390]){
    await p.setViewportSize({width,height:900});
    for(const [slug,selector] of [
      ['projects','[data-chart="Compare projects"]'],
      ['dashboard','.dash-metrics'],
      ['site-audit','[data-chart="Audit comparison"]'],
      ['domain-overview','[data-chart="Ranking history"]'],
      ['keyword-magic-tool','.group-layout']
    ]){
      const suffix=slug==='domain-overview'?'&target=a.test&rivals=b.test':slug==='keyword-magic-tool'?'&mode=all':'';
      const response=await p.goto(root+slug+'?project=Demo'+suffix);
      assert(response.ok(),slug);
      await p.locator(selector).waitFor();
      assert.equal(await p.locator('aside [aria-current]').count(),1);
      assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),slug+' overflow');
      if(process.argv.includes('--screenshots')){
        await p.screenshot({path:'.pytest_cache/'+slug+'-'+width+'.png'});
      }
      if(slug==='projects'){
        const toggle=p.locator('#toggle-create');
        await toggle.click();
        assert(await p.locator('#create-project input[name=name]').evaluate(el=>document.activeElement===el));
        await toggle.click();
        await p.goto(root+'projects#create-project');
        assert(await p.locator('#create-project').isVisible());
      }
      if(slug==='dashboard'){
        assert.equal(await p.locator('[data-gsc-trend]').count(),4);
        await p.locator('[data-gsc-trend=position]').click();
        await p.locator('[data-metric="position"][aria-current=true]').waitFor();
        await p.goBack();
        await p.getByRole('link',{name:'Last 7 days',exact:true}).click();
        assert.equal(new URL(p.url()).searchParams.get('start'),'2026-01-14');
        await p.getByRole('link',{name:'Earlier period'}).click();
        assert.equal(new URL(p.url()).searchParams.get('end'),'2026-01-13');
        await p.getByRole('link',{name:'Later period'}).click();
        assert.equal(new URL(p.url()).searchParams.get('start'),'2026-01-14');
        const toggle=p.locator('#navigation-toggle');
        if(width<=940){
          assert(await p.locator('aside').isHidden());
          await toggle.press('Enter');
          assert(await p.locator('aside').isVisible());
        }
        await toggle.press('Enter');
        await p.reload();
        assert(await p.locator('aside').isHidden());
        await toggle.press('Space');
        assert(await p.locator('aside').isVisible());
        if(width<=940) await p.keyboard.press('Escape');
      }
      const buttons=p.locator(selector+' button[aria-pressed]');
      if(await buttons.count()){
        await buttons.last().press('Enter');
        assert.equal(await buttons.last().getAttribute('aria-pressed'),'true');
        assert.equal(await p.locator(selector+' [data-measure]:visible').count(),1);
        if(slug==='domain-overview'){
          const tabs=p.locator('nav[aria-label="Domain Overview"]');
          await tabs.getByText('Growth Report').click();
          await p.locator('.domain-block .tiles').first().waitFor();
          await tabs.getByText('Compare by Countries').click();
          await p.locator('table[aria-label="Market comparison"]').waitFor();
          await p.goBack(); await p.goBack();
          await p.locator(selector).waitFor();
          const originURL=p.url();
          await p.locator(selector+' [data-measure]:visible a').first().click();
          await p.goBack();
          assert.equal(p.url(),originURL);
          assert.equal(await buttons.last().getAttribute('aria-pressed'),'true');
          await p.getByRole('link',{name:'1M',exact:true}).click();
          await p.getByRole('link',{name:'Months',exact:true}).click();
          assert.equal(new URL(p.url()).searchParams.get('period'),'1M');
          assert.equal(new URL(p.url()).searchParams.get('granularity'),'months');
        }
      }
      if(slug==='keyword-magic-tool'){
        const rail=await p.locator('.group-layout>details').boundingBox();
        const table=await p.locator('[data-basket]').boundingBox();
        if(width<700){
          assert.equal(await p.locator('.group-layout>details').evaluate(d=>d.open),false);
          await p.locator('.group-layout>details>summary').click();
          assert(await p.locator('.group-layout>details h2').isVisible());
          await p.locator('.group-layout>details>summary').click();
        }
        if(width>1200)assert((await p.locator('[data-basket] tbody tr').nth(2).boundingBox()).y<900);
        assert(width>1200 ? rail.x+rail.width<=table.x : rail.y+rail.height<=table.y);
        await p.locator('.magic-menu summary').filter({hasText:'Volume'}).first().click();
        await p.locator('.magic-menu [name=min_volume]').fill('98');
        await p.getByRole('button',{name:'Apply range'}).click();
        await p.waitForURL(/min_volume=98/);
        assert.equal(await p.locator('[data-basket] tbody tr').count(),3);
        await p.locator('[data-basket] th a').filter({hasText:'Reported volume'}).click();
        await p.waitForURL(/direction=asc/);
        assert.equal(await p.locator('[data-basket] tbody tr').count(),3);
        for (const mode of ['broad','exact']){
          await p.goto(root+slug+'?project=Demo&seed=car&mode='+mode);
          assert.equal(await p.locator('.match-strip[aria-label="Match type"] [aria-current]').innerText(),mode==='exact'?'Exact Match':'Broad Match');
          assert(await p.locator('.group-layout [data-basket] tbody tr').count()>0);
        }
      }
    }
    await p.keyboard.press('Control+k');
    assert(await p.locator('#quick-search:focus').count());
    await p.locator('#quick-search').fill('car');
    await p.keyboard.press('Enter');
    await p.waitForURL(/keyword-magic-tool.*seed=car/);
    await p.locator('#quick-search').fill('a.test');
    await p.locator('.quick-search button').click();
    await p.waitForURL(/domain-overview.*target=a.test/);
    await p.locator('[data-chart="Ranking history"]').waitFor();
    await p.goto(root+'site-audit?project=Demo');
    await p.locator('.audit-tools [type=search]').fill('no-such-project');
    await p.keyboard.press('Enter');
    await p.getByText('No project matches', {exact:false}).waitFor();
    await p.getByRole('link',{name:'Clear search'}).click();
    await p.locator('[data-chart="Audit comparison"]').waitFor();
    await p.goto(root+'dashboard?project=Refresh&google=connect');
    const sync=p.locator('#gsc-setup form').filter({hasText:'Sync GSC'});
    await sync.locator('[name=start]').fill('2026-03-01');
    await sync.locator('[name=end]').fill('2026-03-02');
    await sync.getByText('Sync GSC',{exact:true}).click();
    await p.getByText('Sync complete.',{exact:false}).first().waitFor({timeout:30000});
    assert.equal(await p.locator('[data-gsc-trend=clicks] strong').innerText(),'16');
    const updates=p.locator('#refresh-gsc');
    for (const [cadence,label] of [['1','Daily'],['0','Manual']]){
      await updates.locator('summary').click();
      assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Refresh overflow');
      await updates.locator('select').selectOption(cadence);
      await updates.getByRole('button',{name:'Save refresh settings'}).click();
      await updates.locator('summary').filter({hasText:label}).waitFor();
    }
    await p.goto(root+'keyword-magic-tool?project=Refresh');
    await p.locator('.owned-source summary').click();
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Owned selector overflow');
    await p.getByRole('button',{name:'Explore site queries'}).click();
    await p.getByRole('link',{name:'Open source report'}).waitFor();
    await p.getByRole('link',{name:'Site performance',exact:true}).click();
    const siteRow=p.locator('form[data-basket] tbody tr').first();
    assert.equal(await siteRow.locator('td').nth(2).innerText(),'16');
    assert.equal(await siteRow.locator('td').nth(3).innerText(),'80');
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Owned report overflow');
    await siteRow.locator('input[name=row]').check();
    const basket=p.locator('form[data-basket]');
    await basket.locator('[name=new_list]').fill('Page review '+width);
    await basket.locator('[name=list_market]').fill('IR');
    await p.getByRole('button',{name:'Save selected rows'}).click();
    await p.getByText('Plan entire list',{exact:true}).click();
    await p.locator('select[name=gsc]').selectOption({index:1});
    await p.getByRole('button',{name:'Review pages'}).click();
    assert.equal(await p.locator('select[name=url0]').inputValue(),'0');
    await p.getByRole('button',{name:'Create plan from list'}).click();
    await p.locator('.topic-cloud .hub').waitFor();
    await p.getByRole('link',{name:'Assigned URLs 1'}).click();
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Topic map overflow');
    await p.locator('.topic-cloud .hub').focus();
    await p.keyboard.press('Enter');
    assert((await p.locator('[data-plan-page]:target').innerText()).includes('https://example.test/guide'));
    await p.getByRole('link',{name:'Table',exact:true}).click();
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Strategy table overflow');
    await p.locator('table[aria-label="Strategy keywords"] a').first().click();
    await p.locator('[data-plan-page]:target').waitFor();
    await p.getByText('Build template',{exact:true}).click();
    assert.equal(await p.locator('input[name=target]').first().inputValue(),'https://example.test/guide');
  }
  assert.deepEqual([failures,external],[[],[]]);
  console.log('Five pilot reports at 1440 and 390 OK');
  return;
}
if(process.argv.includes('--review')) await require('./review.cjs')(browser,p,root);
await p.goto(root+'search-discovery?project=Demo');
await p.getByText('Collect from saved Google pages',{exact:false}).click();
await p.locator('input[name=pages]').setInputFiles('docs/seo-workspace/sample-google.html');
await p.getByRole('button',{name:'Review captures'}).click();
await p.locator('input[name=ticket]').waitFor({state:'attached'});
for(const width of [1440,390]){
  await p.setViewportSize({width,height:820});
  if(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth)) failures.push(['preview',width]);
}
for(const [name,value] of Object.entries({target:'a.test',observed:'2026-01-02T10:00:00+03:30',
  effective:'IR',location:'Test city',language:'fa',depth:'2'})){
  await p.locator('input[name='+name+']').fill(value);
}
await p.locator('select[name=device]').selectOption('mobile');
for(const name of ['historical','confirm']) await p.locator('input[name='+name+']').check();
await p.getByRole('button',{name:'Save reviewed observations'}).click();
await p.getByText('Reviewed local Google session').waitFor();
await p.getByRole('link',{name:'Open in Sensor'}).click();
await p.getByText('Organic result turnover').waitFor();
await p.goBack();
await p.getByRole('button',{name:'Review follow-up'}).click();
await p.locator('input[name=ticket]').waitFor({state:'attached'});
if(await p.locator('input[name=query0]').inputValue()!=='red car price') throw Error('Wrong follow-up');
for(const [name,value] of Object.entries({observed:'2026-01-03T10:00:00+03:30',effective:'IR'})){
  await p.locator('input[name='+name+']').fill(value);
}
await p.locator('textarea[name=urls0]').fill('https://a.test/item\nhttps://b.test/item');
await p.locator('textarea[name=related0]').fill('red car\nred car guide\nred car price comparison');
await p.locator('select[name=state0]').selectOption('observed');
for(const name of ['historical','confirm']) await p.locator('input[name='+name+']').check();
await p.getByRole('button',{name:'Save reviewed observations'}).click();
await p.getByText('1 earlier query reused',{exact:false}).waitFor();
for(const width of [1440,390]){
  await p.setViewportSize({width,height:820});
  await p.locator('.regional-history summary').click();
  if(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth)) failures.push(['follow-up',width]);
  await p.locator('.regional-history summary').click();
}
await p.getByRole('button',{name:'Research related terms in Keyword Magic'}).click();
await p.getByText('Mixed dates from',{exact:false}).waitFor();
if(await p.locator('input[name=row]').count()!==3) throw Error('Unexpected unique term count');
console.log('Regional follow-up, dated reuse and Keyword Magic OK');
await p.goto(root+'sources-overview?project=Demo');
await p.locator('input[type=file]').setInputFiles('docs/seo-workspace/example-answers.json');
await p.getByRole('button',{name:'Import',exact:true}).click();
await p.getByText('atlas.test',{exact:true}).waitFor();
const urls=await p.locator('aside nav a').evaluateAll(nodes=>nodes.map(a=>a.href));
for(const width of [1440,1280,390,640]){
await p.setViewportSize({width,height:820});
for(const url of urls){
const response=await p.goto(url);
const result=await p.evaluate(()=>[document.documentElement.scrollWidth,document.querySelectorAll('main a[href^="/workbench"],main a[href^="/tools/"],main a[href^="/runs/"]').length,document.querySelector('main h1')?.innerText]);
if(response.status()!=200||result[0]>width||result[1]||!result[2])failures.push([url,width,...result]);
await p.keyboard.press('Tab');
if(!await p.evaluate(()=>document.activeElement!==document.body)) failures.push([url,'Tab focus']);
}
console.log(width,urls.length,failures.length);
}
console.log('failures',failures.slice(0,15),'external',external.length);
if(failures.length||external.length||urls.length!==30) process.exitCode=1;
} finally {await browser.close()}
})()
