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
    const many=Array.from({length:32},(_,i)=>'<button>پرسش '+i+'؟</button>').join('');
    const related=Array.from({length:31},(_,i)=>'<a href="/search?q=word+'+i+'">word '+i+'</a>').join('');
    await p.setContent('<section><h2>افراد این موارد را هم پرسیده‌اند</h2>'+many+
      '<button hidden>Hidden?</button><button>بیشتر</button><button>پرسش 8؟</button></section>'+
      '<section><div><h2>جستجوهای مرتبط</h2></div>'+related+
      '<a href="/search?q=olive+oil">seed</a><a href="https://outside.test/search?q=wrong">wrong</a></section>'+
      '<div id="search"><div id="tads"><a href="https://ad.test/"><h3>Advert</h3></a></div>'+
      '<a href="/url?q=https%3A%2F%2Foriginal.test%2F"><h3>Organic</h3></a></div>');
    const second=await p.evaluate(script+'\nextractVisible()');
    assert.equal(second.questions.length,32);
    assert.equal(second.related.length,31);
    assert.deepEqual(second.organic,[{url:'https://original.test/',title:'Organic'}]);
    assert(!second.answer && !second.links.length);
    await p.setContent('<div id="search"><h2>People also ask</h2><button>Misleading?</button><a href="/search?q=foo">other</a></div>');
    assert.equal(await p.evaluate(script+'\nextractVisible()'),null);
    await p.setContent('<form id="captcha-form"></form>');
    assert.equal(await p.evaluate(script+'\nextractVisible()'),null);
    console.log('Offline Google parser OK');
  }finally{await browser.close();}
})();