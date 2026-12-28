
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
  const button=name=>p.getByRole('button',{name,exact:true});
  for(const width of [1440,390]){
    await p.setViewportSize({width,height:855});
    await p.goto(origin);
    await p.getByText('Research keywords',{exact:true}).click();
    const search=p.locator('form[action="/seo/discovery/catalog"]');
    await search.locator('[name=seed]').fill('\u062e\u0648\u062f\u0631\u0648');
    await button('Find related keywords').click();
    await p.waitForURL(/catalog=.*device=mobile|device=mobile.*catalog=/);
    const table=p.locator('[data-basket]');
    assert.equal(await table.locator('input[name=row]').count(),3);
    await p.locator('form[data-filter] [name=questions]').check();
    await p.locator('form[data-filter]:has([name=questions]) button.secondary').filter({hasText:'Apply'}).click();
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
      const suffix=slug==='domain-overview'?'&target=a.test&rivals=b.test':'';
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
        await p.getByRole('link',{name:'Last 7 days',exact:true}).click();
        assert.equal(new URL(p.url()).searchParams.get('start'),'2026-01-14');
        await p.getByRole('link',{name:'Earlier period'}).click();
        assert.equal(new URL(p.url()).searchParams.get('end'),'2026-01-13');
        await p.getByRole('link',{name:'Later period'}).click();
        assert.equal(new URL(p.url()).searchParams.get('start'),'2026-01-14');
        const toggle=p.locator('#navigation-toggle');
        await toggle.press('Enter');
        await p.reload();
        assert(await p.locator('aside').isHidden());
        await toggle.press('Space');
        assert(await p.locator('aside').isVisible());
      }
      const buttons=p.locator(selector+' button[aria-pressed]');
      if(await buttons.count()){
        await buttons.last().press('Enter');
        assert.equal(await buttons.last().getAttribute('aria-pressed'),'true');
        assert.equal(await p.locator(selector+' [data-measure]:visible').count(),1);
        if(slug==='domain-overview'){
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
        if(width>1200)assert((await p.locator('[data-basket] tbody tr').nth(2).boundingBox()).y<900);
        assert(width>1200 ? rail.x+rail.width<=table.x : rail.y+rail.height<=table.y);
        for (const mode of ['broad','exact']){
          await p.goto(root+slug+'?project=Demo&seed=car&mode='+mode);
          assert.equal(await p.locator('.match-strip[aria-label="Match type"] [aria-current]').innerText(),mode==='exact'?'Exact':'Broad');
          assert(await p.locator('.group-layout [data-basket] tbody tr').count()>0);
        }
      }
    }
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
