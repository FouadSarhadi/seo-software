const {chromium}=require(process.argv[2]);
const fs=require('node:fs');
const assert=require('node:assert/strict');
(async()=>{
  const browser=await chromium.launch({channel:'msedge'});
  try{
    const p=await browser.newPage();
    await p.route('**/*',r=>r.fulfill({contentType:'text/html',body:
      '<div><h2>AI Overview</h2><p>Olive oil is made by pressing olives. This is a long synthetic description for a test only.</p><a href="https://one.test/">Source</a></div>'+
      '<div id="search"><a href="https://two.test/"><h3>Oil shop</h3></a></div><div data-q="Which oil?">Which oil?</div><div id="bres"><a href="/search?q=olive">related</a></div>'}));
    await p.goto('https://www.google.com/search?q=olive+oil');
    const script=fs.readFileSync('tools/sherlock-google/worker.js','utf8').split('chrome.action.onClicked')[0];
    const record=await p.evaluate(script+'\nextractVisible()');
    assert.equal(record.query,'olive oil');
    assert.deepEqual(record.links,['https://one.test/']);
    assert.equal(record.organic[0].url,'https://two.test/');
    assert.deepEqual(record.questions,['Which oil?']);
    assert.deepEqual(record.related,['olive']);
    await p.setContent('<form id="captcha-form"></form>');
    assert.equal(await p.evaluate(script+'\nextractVisible()'),null);
    console.log('Offline Google parser OK');
  }finally{await browser.close();}
})();