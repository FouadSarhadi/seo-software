(()=>{
  if(!/^https?:$/.test(location.protocol)||document.readyState!=="complete"){
    alert("Open the web page and wait for it to finish loading.");
    return;
  }
  const url=new URL(location.href);
  if(url.username||url.password||url.hash){
    alert("Use a page without credentials or a fragment.");
    return;
  }
  const clean=s=>(s||"").replace(/\s+/g," ").trim();
  const headings=document.querySelectorAll("h1");
  const data={version:1,url:url.href,observed:new Date().toISOString(),
    title:clean(document.title),description:clean(document.querySelector('meta[name="description" i]')?.content),
    heading:clean(headings[0]?.textContent),headings:headings.length,
    canonical:[...document.querySelectorAll('link[rel~="canonical" i][href]')].filter(el=>el.getAttribute("href").trim()).map(el=>el.href)};
  prompt("Review and copy the page details into SEO Studio. Do not share private URLs.",JSON.stringify(data));
})()
