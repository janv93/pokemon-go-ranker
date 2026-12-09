const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const src=fs.readFileSync(path.join(__dirname,'../app.html'),'utf8');
const transform=src.match(/\/\/<transform>([\s\S]*?)\/\/<\/transform>/)[1];
const body=src.slice(src.indexOf('async function fetchRaids('),src.indexOf('// refresh live data'));
const make=new Function('fetch','console',transform+body+';return fetchRaids;');
const now=Date.now(),fresh={b:[['Heatran','5-Star Raids'],['Rillaboom','3-Star Raids']],updatedAt:new Date(now).toISOString()};
const fallback=[{name:'Regidrago',tier:'5-Star Raids'}],date='2026-12-09T04:51:29Z';
async function check(feed,expected,failBackup=false){const urls=[],warnings=[];
const fetch=async url=>{urls.push(url);if(url.includes('janv93'))return {ok:true,json:async()=>feed};
if(failBackup)throw new Error('Offline');return {ok:true,json:async()=>url.includes('/commits?')?[{commit:{committer:{date}}}]:fallback};};
const run=make(fetch,{warn:(...args)=>warnings.push(args)});
if(failBackup){await assert.rejects(run(now),/Offline/);return;}
const result=await run(now);assert.equal(result.s,expected);
if(expected==='LeekDuck'){assert.deepEqual(result.d.b,fresh.b);assert.equal(result.c,fresh.updatedAt);assert.equal(urls.length,1);}
else{assert.deepEqual(result.d.b,[['Regidrago','5-Star Raids']]);assert.equal(result.c,date);assert.equal(warnings.length,1);}
}
(async()=>{
await check(fresh,'LeekDuck');
await check({...fresh,updatedAt:new Date(now-4*36e5).toISOString()},'ScrapedDuck');
await check({...fresh,updatedAt:'invalid'},'ScrapedDuck');
await check({...fresh,b:[['Heatran',null]]},'ScrapedDuck');
await check({...fresh,b:[]},'ScrapedDuck');
await check({...fresh,b:[]},null,true);
console.log('Raid feed selection, validation, fallback and failure checks passed');
})().catch(e=>{console.error(e);process.exitCode=1;});
