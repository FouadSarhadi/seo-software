const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {pathToFileURL,fileURLToPath}=require('node:url');
module.exports=async function review(browser,p,root){
  // Begin without a project, as on first launch with a multi-project portfolio.
  await p.goto(root+'projects');
  const sidebar=p.locator('aside nav');
  for(const width of [1440,390]){
    await p.setViewportSize({width,height:820});
    const help=sidebar.getByRole('button',{name:'Help for Dashboard',exact:true});
    await help.hover();
    const tip=p.getByRole('tooltip');
    await tip.waitFor();
    assert.match(await tip.innerText(),/one project/);
    const rect=await tip.boundingBox();
    assert(rect.x>=0 && rect.x+rect.width<=width && rect.y>=0 && rect.y+rect.height<=820);
    await help.click();
    await p.keyboard.press('Escape');
    assert.equal(await tip.count(),0);
    await help.press('Enter');
    assert.equal(await tip.count(),1);
    await p.keyboard.press('Escape');
  }
  await p.setViewportSize({width:1440,height:820});
  await sidebar.getByRole('link',{name:'Dashboard',exact:true}).click();
  await p.waitForURL(url=>url.pathname==='/seo/dashboard' && url.searchParams.has('project'));
  assert.equal(await sidebar.locator('[aria-current]').innerText(),'Dashboard');
  await p.selectOption('#project','Other');
  await p.getByRole('button',{name:'Switch',exact:true}).click();
  await p.waitForURL(url=>url.searchParams.get('project')==='Other');
  await sidebar.getByRole('link',{name:'Projects',exact:true}).click();
  await sidebar.getByRole('link',{name:'Dashboard',exact:true}).click();
  await p.reload();
  assert.equal(await p.locator('#project').inputValue(),'Other');
  assert.equal(await sidebar.locator('[aria-current]').innerText(),'Dashboard');
  console.log('Unscoped Dashboard, switch, return and reload OK');
  const folder='.pytest_cache/sr-review';
  fs.mkdirSync(folder,{recursive:true});
  const archive=process.argv.indexOf('--archive');
  const pictures=!process.argv.includes('--no-screenshots');
  const screens=archive<0?[]:JSON.parse(fs.readFileSync('docs/seo-workspace/inventory.js','utf8').split(/=(.*)/s)[1].trim().replace(/;$/,'')).screens;
  await p.goto(root+'seo-writing-assistant?project=Writing');
  const entry=p.locator('#writer-entry');
  await entry.locator('[name=target]').fill('https://example.test/new');
  await entry.locator('[name=terms]').fill('example');
  const sentence='example '.repeat(31).trim();
  const article='\nTitle \u{1f4d6}\n'+sentence+'. '+sentence+'.';
  await entry.locator('#draft-file').setInputFiles({name:'article.txt',mimeType:'text/plain',buffer:Buffer.from(article)});
  await entry.getByText('Text added below.',{exact:false}).waitFor();
  await entry.getByRole('button',{name:'Analyze my text'}).click();
  const imported=p.locator('#draft-form textarea');
  const match=p.getByRole('button',{name:'Select match for example',exact:true});
  await match.click();
  assert.equal(await imported.evaluate(el=>el.selectionStart),article.indexOf('example'));
  await match.click();
  assert.equal(await imported.evaluate(el=>el.selectionStart),article.indexOf('example')+8);
  await p.locator('#export-language').selectOption('en');
  await p.getByRole('button',{name:'Select sentence'}).nth(1).click();
  assert.equal(await imported.evaluate(el=>el.selectionStart), article.lastIndexOf(sentence));
  await p.keyboard.insertText('Short replacement');
  await p.getByText('Saved \u00b7 v2',{exact:true}).waitFor({timeout:10000});
  await p.reload();
  assert.equal(await imported.inputValue(),article.slice(0,article.lastIndexOf(sentence))+'Short replacement.');
  assert.equal(await p.locator('#passage-review mark').count(),1);
  await p.goto(root+'search-discovery?project=Writing');
  const topicForm=p.locator('form[action="/seo/discovery/import"]');
  await topicForm.evaluate(el=>el.closest('details').open=true);
  await topicForm.locator('[name=file]').setInputFiles(path.join(__dirname,'example-discovery.csv'));
  await topicForm.locator('[name=language]').fill('en');
  await topicForm.locator('[name=observed]').fill('2026-01-02');
  await topicForm.locator('button').click();
  await p.waitForURL(/source=/);
  await p.goto(root+'saved-keywords?project=Writing');
  const starter=p.locator('form[action="/seo/keywords/create-list"]');
  await starter.locator('[name=name]').fill('Starter');
  await starter.locator('[name=market]').fill('IR');
  await starter.locator('textarea').fill('car,guide\ncar\nblue');
  await starter.locator('button').click();
  await p.getByText(/2 added. 1 duplicate/).waitFor();
  await p.goto(root+'topic-research?project=Writing&seed=car');
  const intake=p.locator('form[aria-label="Find topic ideas"]');
  await intake.locator('[name=market]').fill('US');
  await intake.locator('button').click();
  await p.getByText(/No matching topic/).waitFor();
  await p.getByText('Import related searches or questions',{exact:true}).click();
  assert.equal(await topicForm.locator('[name=market]').inputValue(),'US');
  await p.goBack();
  await intake.locator('[name=market]').fill('IR');
  await intake.locator('button').click();
  const topicTabs=p.locator('[aria-label="Topic views"]');
  await topicTabs.getByText('Explorer',{exact:true}).click();
  const ideaFilter=p.locator('form[aria-label="Filter ideas"]');
  await ideaFilter.locator('[name=phrase]').fill('price');
  await ideaFilter.locator('button').click();
  await p.getByText(/2 distinct ideas/).waitFor();
  await topicTabs.getByText('Mind Map',{exact:true}).click();
  await p.locator('.topic-map').getByText('car price today',{exact:true}).waitFor();
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Mind Map overflow');
  await topicTabs.getByText('Overview',{exact:true}).click();
  await p.getByText('Distance from the topic',{exact:true}).waitFor();
  await topicTabs.getByText('Cards',{exact:true}).click();
  await p.getByText('Clear idea filters',{exact:true}).click();
  await p.getByRole('button',{name:'Save favorite'}).first().click();
  await p.locator('section').filter({hasText:'Favorite ideas'}).locator('[name=pick]').first().check();
  await p.getByRole('button',{name:'Add favorites to brief'}).click();
  await p.locator('main [name=name]').fill('Topic plan');
  await p.getByRole('button',{name:'Plan latest 50 brief items'}).click();
  await p.getByText('Build template',{exact:true}).first().click();
  await p.locator('main [name=target]').fill('https://example.test/red');
  await p.getByText('Preview recommendations',{exact:true}).click();
  const templateURL=p.url();
  await p.getByRole('button',{name:'Create local draft'}).click();
  const editorURL=p.url();
  await p.getByText('Open latest plan',{exact:true}).waitFor();
  const draft=p.locator('#draft-form textarea');
  await p.locator('#draft-file').setInputFiles({name:'sample.txt',mimeType:'text/plain',
    buffer:Buffer.from('خرید کتاب؟ '+'واژه '.repeat(31))});
  await p.getByText('Saved · v2',{exact:true}).waitFor({timeout:10000});
  assert.equal(await draft.evaluate(el=>getComputedStyle(el).direction),'rtl');
  assert.equal(await p.locator('#passage-review mark').count(),1);
  await p.getByRole('button',{name:'Heading',exact:true}).click();
  await p.getByText('Saved · v3',{exact:true}).waitFor({timeout:10000});
  assert.equal(await p.locator('#formatted-preview h2').count(),1);
  await p.goto(root+'keyword-strategy-builder?project=Writing');
  await p.locator('main [name=name]').fill('Vehicles');
  await p.getByRole('button',{name:'Save as plan'}).click();
  const planURL=p.url();
  assert.equal(await p.locator('[data-plan-page]').count(),2);
  await p.locator('summary').filter({hasText:'Move phrases'}).first().click();
  await p.getByRole('button',{name:'Merge entire page'}).first().click();
  assert.equal(await p.locator('[data-plan-page]').count(),1);
  await p.getByRole('button',{name:'Restore as new version'}).click();
  assert.equal(await p.locator('[data-plan-page]').count(),2);
  console.log('W6 topic, saved plan, draft, Persian RTL, autosave, merge and restore OK');
  await p.goto(root+'on-page-seo-checker?project=Writing');
  const setupForm=p.locator('form:has(input[name=op][value=campaign])');
  await setupForm.locator('[name=name]').fill('Vehicle pages');
  await setupForm.locator('[name=domain]').fill('example.test');
  await setupForm.locator('textarea[name=assignments]').fill('red car | https://example.test/red\nblue bike');
  await setupForm.getByRole('button',{name:'Get ideas'}).click();
  await p.waitForURL(/campaign=/);
  const pageRows=p.locator('table[aria-label="Page priorities"] tbody tr');
  assert.equal(await pageRows.count(),2);
  assert.match(await pageRows.last().innerText(),/Needs URL/);
  await p.locator('select[name=priority]').selectOption('Unassessed');
  await p.getByRole('button',{name:'Recheck pages'}).click();
  assert.equal(await pageRows.count(),1);
  const beforeCampaign=p.viewportSize();
  for(const width of [390,1440]){
    await p.setViewportSize({width,height:900});
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Campaign overflow '+width);
  }
  await p.setViewportSize(beforeCampaign);
  await pageRows.getByText('Prepare brief').click();
  await p.getByText(/^Confirm assignment of/).first().waitFor();
  console.log('Page campaigns, review, responsive layout and brief handoff OK');
  const editorial={9:templateURL,10:editorURL,11:root+'seo-writing-assistant?project=Writing',
    12:root+'topic-research?project=Writing&seed=car',13:root+'topic-research?project=Links',
    14:editorURL.replace('seo-writing-assistant','on-page-seo-checker'),
    24:planURL.replace('layout=map','layout=table'),25:planURL};
  await p.goto(root+'sources-overview?project=Writing');
  const answerImport=p.locator('form[action="/seo/panels/answers"]');
  await answerImport.locator('[name=file]').setInputFiles(path.join(__dirname,'w7-answers.json'));
  await answerImport.locator('button').click();
  await p.locator('textarea[name=brands]').fill('Atlas Bikes | Atlas Cycles\nRiver Cycles');
  await p.getByRole('button',{name:'Get insights'}).click();
  await p.getByText('3 / 4',{exact:true}).first().waitFor();
  editorial[39]=p.url();
  await p.getByText('Without citations 2',{exact:true}).click();
  await p.getByText('Answer evidence · 2',{exact:true}).waitFor();
  await p.goto(root+'sensor?project=Demo');
  await p.getByText('Dates, custom category and alerts',{exact:true}).click();
  await p.locator('[data-panel] [name=category]').fill('Cars');
  await p.locator('[data-panel] [name=terms]').fill('red car\nblue car');
  await p.locator('[data-panel] [name=threshold]').fill('65');
  await p.getByRole('button',{name:'Compare dates'}).click();
  await p.getByText('Coverage changed',{exact:false}).first().waitFor();
  assert.match(await p.locator('main').innerText(),/66.67%/);
  editorial[16]=p.url();
  await p.getByRole('link',{name:'Open domain movers'}).click();
  editorial[15]=p.url();
  await p.getByRole('link',{name:'a.test',exact:true}).first().click();
  assert.match(await p.locator('main').innerText(),/Previous points/);
  await p.goto(root+'seoquake?project=Demo');
  assert.equal(await p.getByText('Open the official SEOquake guide',{exact:false}).getAttribute('href'),
    'https://www.seoquake.com/guide/configuration/fast.html');
  console.log('W7 aliases, uncited evidence, turnover, domain drill and SEOquake destination OK');
  const bulkQuery='?project=Other&tab=bulk&terms='+encodeURIComponent('خرید خودرو\nred car\nmissing');
  editorial[20]=root+'keyword-magic-tool-2-0'+bulkQuery;
  editorial[21]=root+'keyword-magic-tool-2-0?project=Other';
  editorial[23]=root+'keyword-overview'+bulkQuery;
  editorial[26]=root+'saved-keywords?project=Links';
  await p.goto(root+'data-providers?project=Writing');
  await p.locator('#validation [name=validation_file]').setInputFiles(path.join(__dirname,'w8d-check.csv'));
  await p.getByRole('button',{name:'Check predictions'}).click();
  await p.getByText('Insufficient evidence',{exact:true}).waitFor();
  assert.deepEqual(await p.locator('#validation table').first().locator('tr').last().locator('td').allTextContents(),
    ['test','2 / 3','2','4.0','20.0','-2.0','1 / 2']);
  await p.reload();
  await p.getByText('Insufficient evidence',{exact:true}).waitFor();
  for(const width of [390,1440]){
    await p.setViewportSize({width,height:900});
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Validation overflow '+width);
  }
  await p.locator('#windows [name=forecast]').setInputFiles(path.join(__dirname,'w8d-forecasts.csv'));
  await p.locator('#windows [name=labels]').setInputFiles(path.join(__dirname,'w8d-outcomes.csv'));
  await p.getByRole('button',{name:'Match windows'}).click();
  await p.getByText('Above (1)',{exact:true}).click();
  await p.waitForURL(/outcome=Above/);
  assert.equal(await p.locator('#windows tbody tr').count(),1);
  assert.equal(await p.locator('#windows tbody td').last().innerText(),'20.0');
  await p.setViewportSize({width:390,height:900});
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Window check overflow');
  console.log('W8D offline validation and independent window matching OK');
  const routes={...editorial,1:'backlink-gap',27:'backlink-audit',28:'backlink-audit',29:'backlink-audit',30:'backlinks',31:'backlinks',32:'backlinks',33:'backlinks',34:'backlinks',35:'backlinks',36:'backlinks',37:'backlinks',38:'referring-domains',2:'compare-domains',3:'domain-overview',4:'keyword-gap',5:'organic-rankings',6:'organic-rankings',7:'organic-rankings',8:'top-pages',43:'projects',40:'dashboard',42:'site-audit',22:'keyword-overview',41:'position-tracking',17:'keyword-magic-tool',18:'keyword-magic-tool',19:'keyword-magic-tool'};
  const ref=await browser.newContext({javaScriptEnabled:false,serviceWorkers:'block'});
  if(archive>0){
    const base=fs.realpathSync(process.argv[archive+1]);
    await ref.route('**/*',route=>{
      try{
        const file=fs.realpathSync(fileURLToPath(route.request().url()));
        if(file.startsWith(base+path.sep))return route.continue();
      }catch{}
      return route.abort();
    });
  }
  for(const [id,slug] of Object.entries(routes)){
    const mode=id==='18'?'broad':id==='19'?'exact':'';
    const scope=Number(id)<=8?'&target=a.test&rivals=b.test&section='+({5:'positions',6:'competitors'}[id]||'overview'):'';
    const links=id=='1'||(Number(id)>=27&&Number(id)<=38);
    const panel=({30:'Anchors',33:'Best',34:'Bulk',35:'Network',36:'Outbound',37:'Overview'})[id]||'All';
    const project=links?(id=='31'?'Other':id=='34'?'Links&target=example.test&panel=Bulk':'Links&target=example.test&rivals=rival.test&panel='+panel+'&audit_tab='+({28:'Overview',29:'About'}[id]||'Audit')):'Demo';
    await p.goto(editorial[id]||root+slug+'?project='+project+scope+(mode?'&seed=car&mode='+mode:''));
    if(id==='20'||id==='23')await p.getByText('Bulk reconciliation',{exact:true}).waitFor();
    if(id==='26')await p.getByText('Create a keyword list',{exact:true}).waitFor();
    if(id==='21')assert((await p.locator('[data-basket] tbody tr').count())>0);
    if(mode){
      assert.equal(await p.locator('[aria-label="Match type"] [aria-current]').innerText(),mode[0].toUpperCase()+mode.slice(1));
      assert.equal(await p.locator('[data-basket] tbody tr').count(),25);
    }
    const page=archive>0?await ref.newPage():null;
    if(archive>0){
      const capture=path.resolve(process.argv[archive+1],screens[id-1].capture);
      assert.equal(require('crypto').createHash('sha256').update(fs.readFileSync(capture)).digest('hex'),screens[id-1].sha256);
      await page.goto(pathToFileURL(capture).href,{waitUntil:'domcontentloaded'});
    }
    for(const width of [1440,390]){
      for(const [name,tab] of archive>0?[['studio',p],['reference',page]]:[['studio',p]]){
        await tab.setViewportSize({width,height:900});
        if(pictures)await tab.screenshot({path:folder+'/'+id+'-'+width+'-'+name+'.png'});
      }
      assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width,slug);
    }
    if(page)await page.close();
  }
  await ref.close();
  await p.setViewportSize({width:1280,height:840});
  for(const slug of ['dashboard','keyword-magic-tool']){
    const dashboard=slug==='dashboard';
    await p.goto(root+slug+'?project=Demo');
    if(dashboard){
      await p.locator('#day-index').press('Home');
      assert.match(await p.locator('.plot-head output').innerText(),/2026-01-01/);
      await p.locator('#day-index').press('ArrowRight');
      assert.match(await p.locator('.plot-head output').innerText(),/2026-01-02/);
    }
    if(!dashboard){
      const groups=p.locator('.group-layout>details');
      const table=p.locator('.group-layout [data-basket]');
      assert((await groups.boundingBox()).x < (await table.boundingBox()).x);
    }
    const filter=p.locator('[data-filter]');
    await filter.locator(dashboard?'input[name=q]':'input[name=include]').fill(dashboard?'guide':'car');
    await filter.locator('.column-menu summary').click();
    await filter.locator('[data-up]').nth(1).click();
    await filter.locator('.column-menu input').last().uncheck();
    await filter.locator('.column-menu button:not([type])').click();
    await p.waitForURL(/col=/);
    await p.locator('[data-pin]').click();
    const before=p.url();
    await p.getByText('Reset filters',{exact:true}).click();
    await p.locator('[data-restore]').click();
    assert.equal(p.url(),before);
    const check=p.locator('tbody input[type=checkbox]');
    await check.first().check();
    await p.getByText('Next',{exact:true}).click();
    await p.waitForURL(/page=2/);
    await check.first().check();
    await p.locator(dashboard?'#pages tbody summary':'tbody a').first().click();
    if(!dashboard)await p.goBack();
    await p.reload();
    assert.match(await p.locator(dashboard?'#selected-count':'#basket-size').innerText(),/^2 selected/);
    const form=p.locator(dashboard?'[data-page-selection]':'[data-catalog-export]');
    await form.locator('select[name=subset]').selectOption('selected');
    for(const format of ['csv','xlsx']){
      const [download]=await Promise.all([p.waitForEvent('download'),form.locator('[value='+format+'][name=export]').click()]);
      await download.saveAs(folder+'/'+slug+'.'+format);
    }
    await form.locator('select[name=subset]').selectOption('all');
    const [full]=await Promise.all([p.waitForEvent('download'),form.locator('[name=export][value=csv]').click()]);
    await full.saveAs(folder+'/'+slug+'-all.csv');
    await p.goto(root+slug+'?project=Other');
    assert.equal(await p.locator('[data-restore]:visible').count(),0);
    assert.equal(await p.locator('[data-restore][href]').count(),0);
    console.log(slug,'selection, drill, reload, preset and both downloads OK');
  }
  await p.goto(root+'dashboard?project=Demo');
  await p.getByRole('link',{name:'Data providers',exact:true}).click();
  for(const width of [390,1440]){
    await p.setViewportSize({width,height:820});
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  }
  for(const [name,value] of Object.entries({target:'example.test',language:'fa',market:'IR'})){
    await p.locator('main [name='+name+']').fill(value);
  }
  await p.locator('main [name=device]').selectOption('mobile');
  await p.locator('main [name=file]').setInputFiles(path.join(__dirname,'example-serpapi.json'));
  await p.locator('[name=verified]').check();
  await p.getByRole('button',{name:'Import results'}).click();
  await p.getByRole('link',{name:'Position Changes'}).click();
  await p.locator('tbody').getByText('Improved +1').waitFor();
  await p.setViewportSize({width:390,height:820});
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await p.locator('.match-strip').getByText('Lost 0').click();
  await p.getByText('No matching rankings',{exact:false}).waitFor();
  console.log('Offline provider import, movement drill and mobile layout OK');
  await p.goto(root+'dashboard?project=Other');
  const upload=p.locator('form[action="/seo/dashboard/import"]');
  await upload.locator('[name=property]').fill('sc-domain:example.test');
  await upload.locator('[name=start]').fill('2026-01-01');
  await upload.locator('[name=end]').fill('2026-01-04');
  await upload.locator('[type=file]').setInputFiles(['chart','pages','page-queries'].map(k=>path.join(__dirname,'w2-'+k+'.csv')));
  await upload.getByRole('button',{name:'Import snapshot'}).click();
  await p.locator('.recovery').getByText('-30 clicks').waitFor();
  for(const width of [1440,390]){
    await p.setViewportSize({width,height:900});
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    if(pictures)await p.screenshot({path:folder+'/w2-dashboard-'+width+'.png'});
  }
  await p.locator('.recovery a.metric-point').click();
  await p.locator('tbody').getByText('خرید خودرو',{exact:true}).waitFor();
  assert.equal(await p.locator('tbody tr').first().locator('td').nth(2).innerText(),'-24');
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  const diagnostics=p.locator('[aria-label="Search diagnostics"]');
  await diagnostics.getByRole('link',{name:/Lower CTR/}).click();
  assert.equal(await p.locator('tbody tr').count(),1);
  await p.locator('details.search-signals summary').first().click();
  assert.match(await p.locator('details.search-signals').first().innerText(),/percentage points/);
  await diagnostics.getByRole('link',{name:/All rows/}).click();
  await p.getByRole('link',{name:'Investigate',exact:true}).first().click();
  const casePanel=p.locator('#investigation');
  await casePanel.locator('textarea').fill('Review the landing page title');
  await casePanel.getByRole('button',{name:'Save action'}).click();
  await casePanel.getByText(/Saved action/).waitFor();
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await p.locator('#saved-actions summary').click();
  await p.locator('#saved-actions a').first().click();
  assert.equal(await casePanel.locator('textarea').inputValue(),'Review the landing page title');
  const sameSource=new URL(p.url()).searchParams.get('source');
  await p.locator('#search-check select').selectOption(sameSource);
  await p.getByRole('button',{name:'Compare clicks'}).click();
  await p.getByText(/full non-overlapping period/).waitFor();
  await casePanel.getByRole('link',{name:'Close investigation'}).click();
  await p.getByRole('link',{name:'Review action',exact:true}).first().waitFor();
  const [csv]=await Promise.all([p.waitForEvent('download'),p.getByText('Export filtered CSV',{exact:true}).click()]);
  await csv.saveAs(folder+'/w2-decline.csv');
  assert(fs.readFileSync(folder+'/w2-decline.csv','utf8').includes('خرید خودرو'));
  await p.locator('input[name=terms]').first().check();
  await p.locator('[name=new_list]').fill('Recovery');
  await p.locator('input[name=market]').fill('IR');
  await p.getByRole('button',{name:'Save selected',exact:true}).click();
  await p.waitForURL(/saved-keywords/);
  assert((await p.locator('main').innerText()).includes('خرید خودرو'));
  await p.goto(root+'projects?order=change');
  assert((await p.locator('section[data-id]').first().innerText()).includes('Other'));
  const projectChart=p.locator('[data-chart="Compare projects"]');
  await projectChart.getByRole('button',{name:'Campaigns'}).press('Enter');
  assert.equal(await projectChart.locator('[data-measure]:visible').getAttribute('data-measure'),'Campaigns');
  assert((await projectChart.locator('[data-measure]:visible a').first().getAttribute('href')).includes('position-tracking'));
  {
    const fixture=await browser.newPage();
    const address=root+'rendered-fixture';
    await fixture.route(address,r=>r.fulfill({contentType:'text/html',body:`<title>Start</title>
      <link rel="canonical" href="/review"><h1>Before</h1>
      <script>document.title="After";document.querySelector("h1").textContent="Updated";</script>`}));
    await fixture.goto(address);
    const script=fs.readFileSync(path.join(__dirname,'../../src/seo_analysis/ui/render_capture.js'),'utf8');
    await fixture.evaluate(code=>{
      const a=document.createElement('a');
      a.href='javascript:'+encodeURIComponent(code);
      a.textContent='Capture';
      document.body.append(a);
    },script);
    const [capture]=await Promise.all([
      fixture.waitForEvent('dialog',{timeout:5000}).then(async dialog=>{
        const text=dialog.defaultValue();
        await dialog.dismiss();
        return JSON.parse(text);
      }),
      fixture.getByRole('link',{name:'Capture'}).click()
    ]);
    assert.equal(capture.url,address);
    assert.equal(capture.title,'After');
    assert.equal(capture.heading,'Updated');
    assert.equal(capture.headings,1);
    assert.equal(capture.canonical[0],new URL('/review',address).href);
    assert(Number.isFinite(Date.parse(capture.observed)));
    await fixture.close();
    console.log('Rendered DOM capture on local JavaScript fixture OK');
  }
  await p.goto(root+'site-audit?order=health');
  const auditChart=p.locator('[data-chart="Audit comparison"]');
  await auditChart.getByRole('button',{name:'Errors'}).click();
  assert(await auditChart.locator('[data-measure="Errors"] .missing').count()>0);
  await p.getByText('Warnings',{exact:true}).first().waitFor();
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  console.log('W2 mobile import, losing page, Persian query, export, list and portfolios OK');
  await p.goto(root+'saved-keywords?project=Other&list=Recovery');
  await p.locator('input[name=term]').first().check();
  await p.locator('[formaction="/seo/keywords/track"]').click();
  await p.waitForURL(/position-tracking/);
  const campaign=root+'position-tracking?project=Other&campaign=Monitor&through=2026-01-0';
  await p.goto(campaign+'2&competitor=rival.test');
  await p.getByRole('link',{name:'28 days',exact:true}).click();
  assert.equal(new URL(p.url()).searchParams.get('competitor'),'rival.test');
  const tracked=p.locator('[data-chart="Ranked terms / completed checks"]');
  await tracked.getByRole('button',{name:'Completed checks'}).click();
  assert.equal(await tracked.locator('[data-measure]:visible a').count(),2);
  assert.match(await p.locator('#alerts').innerText(),/-1 places/);
  await p.locator('#alerts a').first().click();
  await p.getByRole('link',{name:'Compare saved sources',exact:true}).click();
  assert.match(await p.locator('#comparison').innerText(),/2 shared URLs/);
  await p.goto(campaign+'3');
  assert.match(await p.locator('#queue').innerText(),/Partial/);
  for(const width of [1440,390]){
    await p.setViewportSize({width,height:900});
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Tracking overflow '+width);
    if(pictures)await p.screenshot({path:folder+'/w3-'+width+'.png'});
  }
  await p.goto(root+'keyword-magic-tool-2-0?project=Other&tab=bulk');
  await p.locator('[name=terms]').fill('خرید خودرو\nred car\nmissing');

  await p.locator('[data-filter]').getByRole('button',{name:'Apply',exact:true}).click();
  await p.getByText('Bulk reconciliation',{exact:true}).waitFor();
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Bulk overflow');
  await p.getByText('Save a batch of up to 1,000 keywords',{exact:true}).click();
  const batchForm=p.locator('form[action="/seo/keyword-batch"]');
  await batchForm.locator('textarea').fill(['red car',...Array.from({length:260},(_,i)=>'check '+i)].join('\n'));
  await batchForm.locator('button').click();
  await p.waitForURL(/batch=/);
  await p.getByText('Next terms',{exact:true}).click();
  await p.getByText('check 50',{exact:true}).waitFor();
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Batch overflow');
  await p.getByText('Discover keywords',{exact:true}).click();
  await p.getByText('By volume',{exact:true}).click();
  assert.equal(await p.locator('[aria-label="Sort topic groups"] [aria-current=page]').innerText(),'By volume');
  async function checkLayout(id,width) {
    const table=p.locator('table[data-layout="'+id+'"]');
    const menu=table.locator('xpath=../preceding-sibling::details[1]');
    const original=await table.locator('th').allTextContents();
    const count=await table.locator('tr').count()-1;
    assert(count>0 && original.length>=3);
    assert((await menu.locator('summary').textContent()).includes('/ '+count+' rows'));
    await menu.locator('summary').click();
    await menu.locator('input').nth(1).uncheck();
    await menu.getByText('Cancel',{exact:true}).click();
    assert.deepEqual(await table.locator('th:visible').allTextContents(),original);
    await menu.locator('summary').click();
    await menu.locator('input').nth(1).uncheck();
    await menu.getByRole('button',{name:'Move '+original[2]+' up',exact:true}).click();
    assert.equal(await menu.locator('input').nth(2).isChecked(),false);
    await menu.getByText('Apply columns',{exact:true}).click();
    await p.locator('[data-pin]').click();
    const applied=await p.locator('[data-view-key]').getAttribute('data-applied');
    await p.locator('[data-view-key] a').first().click();
    await p.locator('[data-restore]').click();
    assert.equal(p.url(),new URL(applied,p.url()).href);
    await p.reload();
    assert.deepEqual(await table.locator('th:visible').allTextContents(),[original[0],...original.slice(2)]);
    assert.equal(await table.locator('tr').count(),count+1);
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Layout overflow '+id+width);
    await menu.locator('summary').click();
    await menu.getByText('Reset columns',{exact:true}).click();
    assert.deepEqual(await table.locator('th:visible').allTextContents(),original);
    await p.locator('[data-forget]').click();
  }
  await p.goto(root+'domain-overview?project=Demo');
  const corpus=await p.locator('select[name=dataset] option').last().getAttribute('value');
  for(const width of [1440,390]){
    await p.setViewportSize({width,height:900});
    const args='?project=Demo&target=a.test&rivals=b.test&dataset='+corpus;
    await p.goto(root+'domain-overview'+args);
    const rankingChart=p.locator('[data-chart="Ranking history"]');
    await rankingChart.getByRole('button',{name:'Common searches'}).click();
    assert(await rankingChart.locator('[data-measure]:visible a').count()>0);
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await p.goto(root+'compare-domains'+args+'&focus_capture=both&q=red');
    const channels=p.locator('section[aria-label="Channel comparison"]');
    await channels.locator('[name=interval]').selectOption('months');
    await channels.getByRole('button',{name:'Compare period'}).click();
    assert.match(await channels.locator('tbody tr').first().innerText(),/2 \/ 3/);
    await channels.getByRole('link',{name:'Paid',exact:true}).click();
    assert.match(await channels.locator('tbody tr').first().innerText(),/3 \/ 3/);
    await channels.getByText('View details',{exact:true}).first().click();
    await channels.getByText(/a.test\/ad/).first().waitFor();
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await channels.getByRole('link',{name:'Backlinks',exact:true}).click();
    await channels.getByText('Compare links',{exact:true}).waitFor();
    await p.goto(root+'top-pages'+args);
    await p.getByRole('link',{name:'1M',exact:true}).click();
    await p.getByRole('textbox',{name:'URL contains'}).fill('a.test/item');
    await p.getByRole('button',{name:'Analyze',exact:true}).click();
    await p.locator('table[data-layout=pages] a').filter({hasText:'https://a.test/item'}).first().click();
    assert.equal(await p.locator('table[data-layout=url-history] tbody tr').count(),2);
    await p.locator('#back-report').click();
    assert.equal(await p.getByRole('textbox',{name:'URL contains'}).inputValue(),'a.test/item');
    assert.equal(new URL(p.url()).searchParams.get('period'),'1M');
    for(const report of ['domain-overview','compare-domains','keyword-gap','top-pages','organic-rankings']){
      await p.goto(root+report+args);
      assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Competitive overflow '+report+width);
    }
    await p.goto(root+'organic-rankings'+args);
    await p.getByText('Brand, volume and intent filters',{exact:true}).click();
    await p.locator('textarea[name=aliases]').fill('red');
    await p.locator('select[name=branding]').selectOption('matched');
    await p.getByRole('button',{name:'Apply brand rules'}).click();
    assert.equal(await p.locator('table[data-layout=positions] tr').count(),4);
    await p.getByRole('link',{name:'SERP Features',exact:true}).click();
    await p.getByText('No target features recorded in these captures.',{exact:true}).waitFor();
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Brand filter overflow');
    await p.goto(root+'keyword-gap'+args);
    await p.locator('[name=rival1]').fill('a.test');
    await p.locator('[name=match1]').selectOption('host');
    await p.locator('[name=rival2]').fill('https://b.test/item');
    await p.locator('[name=match2]').selectOption('url');
    await p.getByRole('button',{name:'Analyze',exact:true}).click();
    await p.getByText('Shared 2 of 3 distinct ranked searches',{exact:false}).first().waitFor();
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Mixed scope overflow');
    await p.getByRole('link',{name:'Unique (1)',exact:true}).click();
    assert.equal(await p.locator('[data-layout=gap] tbody tr').count(),1);
    assert.equal(await p.locator('select[name=match2]').inputValue(),'url');
    await p.goto(root+'organic-rankings'+args);
    await p.getByRole('link',{name:'Competitors',exact:true}).click();
    const competitors=p.locator('form[aria-label="Competitor filters"]');
    await competitors.locator('[name=grouping]').selectOption('domain');
    await competitors.locator('[name=min_overlap]').fill('50');
    await competitors.getByRole('button',{name:'Filter competitors'}).click();
    assert.equal(await p.locator('table[data-layout=competitors] tr').count(),2);
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Domain grouping overflow');
    await p.getByRole('link',{name:'2 shared',exact:true}).first().click();
    await p.getByText('Shared · 2 keywords',{exact:true}).waitFor();
    await checkLayout('gap',width);
    await p.locator('tbody a').filter({hasText:'https://b.test/item'}).first().click();
    await p.locator('#back-report').click();
    await p.getByText('Shared · 2 keywords',{exact:true}).waitFor();
  }
  for(const width of [1440,390]){
    await p.setViewportSize({width,height:900});
    await p.goto(root+'backlinks?project=Links&target=example.test');
    await p.getByText('Find backlink evidence in this project',{exact:true}).click();
    const lookup=p.locator('form:has(input[name=lookup])');
    await lookup.locator('input[name=target]').fill('https://example.test/b');
    await lookup.locator('select[name=link_scope]').selectOption('url');
    await lookup.getByRole('button',{name:'Analyze'}).click();
    await p.getByText('Inbound pairs',{exact:true}).waitFor();
    await p.getByText('https://blog.alpha.co.ir/b',{exact:true}).first().waitFor();
    await p.goto(root+'backlinks?project=Links&target=example.test&panel=Overview');
    const historyChart=p.locator('[data-chart="Inbound history by run"]');
    await historyChart.getByRole('button',{name:'Referring domains'}).click();
    assert(await historyChart.locator('[data-measure]:visible a').count()>=2);
    const attrs=p.locator('[data-chart="Backlink types and attributes"]');
    await attrs.getByRole('button',{name:'Follow status'}).click();
    await attrs.locator('[data-measure]:visible a').first().click();
    assert(new URL(p.url()).searchParams.has('follow'));
    await p.goto(root+'backlink-audit?project=Links&target=example.test&audit_tab=About');
    await p.getByText('Outbound pairs',{exact:true}).waitFor();
    await p.getByText('Campaign settings',{exact:true}).click();
    const settings=p.locator('form[action="/seo/links/campaign"]');
    await settings.locator('[name=name]').fill('Monthly links');
    await settings.locator('[name=mode]').selectOption('latest');
    await settings.locator('[name=window]').selectOption('3m');
    await settings.getByRole('button',{name:'Save campaign'}).click();
    await p.locator('nav[aria-label="Saved backlink campaigns"] a').first().click();
    assert.equal(await p.locator('nav[aria-label="History window"] [aria-current]').innerText(),'Last 3 months');
    await p.goto(root+'backlink-audit?project=Links&target=example.test&audit_tab=About');
    await p.getByText('Review campaign history',{exact:true}).click();
    await p.getByRole('link',{name:'All runs',exact:true}).click();
    const historyRows=p.locator('table[aria-label="Inbound history"] tbody tr');
    assert(await historyRows.count()>=2);
    await historyRows.first().locator('a').first().click();
    await p.locator('form[aria-label="Link evidence filters"] select[name=baseline]').waitFor();
    assert(await p.locator('form[aria-label="Link evidence filters"] select[name=baseline]').inputValue());
    await p.goto(root+'backlinks?project=Links&target=example.test');
    const form=p.locator('form[aria-label="Link evidence filters"]');
    await form.locator('[name=baseline]').selectOption({index:1});
    await form.locator('[name=change]').selectOption({label:'Reported lost'});
    await form.getByRole('button',{name:'Filter evidence'}).click();
    await p.getByText('https://beta.test/a',{exact:true}).waitFor();
    await checkLayout('pairs',width);
    await p.getByText('Review pair',{exact:false}).first().click();
    await p.locator('form[action="/seo/links/review"] select').selectOption('Keep');
    await p.getByRole('button',{name:'Save pair'}).click();
    await p.getByText('Review pair · Keep',{exact:true}).waitFor();
    await p.goto(root+'backlinks?project=Links&target=example.test&panel=Bulk');
    const targets=p.locator('form[action="/seo/links/targets"]');
    await targets.locator('textarea').fill('example.test\nhttps://example.test/a\nbad target\nunknown.test');
    await targets.getByRole('button',{name:'Compare targets'}).click();
    await p.getByText('Analyzed targets (4)',{exact:true}).waitFor();
    assert.equal(await p.locator('table[data-layout=targets] tbody tr').count(),4);
    await p.getByText('Invalid domain or URL',{exact:true}).waitFor();
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Bulk target overflow '+width);
    await p.locator('table[data-layout=targets] a').first().click();
    await p.getByRole('link',{name:'Best',exact:true}).click();
    await p.getByText('Why rows were excluded',{exact:true}).click();
    await p.getByRole('link',{name:'Export row decisions CSV'}).waitFor();
    await p.goto(root+'backlinks?project=Links&target=example.test&panel=Network&status=Active');
    assert.equal(await p.locator('main svg[aria-label="Directed referring domain network"] g').count(),5);
    await p.getByRole('link',{name:'1 tier',exact:true}).click();
    await p.getByRole('link',{name:'Inspect new.test',exact:true}).click();
    await p.getByRole('link',{name:'Expand new.test',exact:true}).click();
    await p.getByRole('link',{name:'Inspect second.test',exact:true}).waitFor();
    assert.equal(await p.locator('.network-map svg g').count(),2);
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Network overflow '+width);
    await p.getByRole('link',{name:'Return to example.test',exact:true}).click();
    await p.locator('.network-map svg g').nth(4).waitFor();
    await p.getByRole('link',{name:/third.test → second.test/}).click();
    await p.getByText('https://third.test/page',{exact:true}).waitFor();
  }
  console.log('W5 comparison, pair decision and graph drill OK');
  console.log('W4 competitive reports and shared rival page return OK');
  console.log('W3 saved GSC query, campaign, comparison, queue and mobile bulk OK');
};
