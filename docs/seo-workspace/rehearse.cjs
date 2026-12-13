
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
