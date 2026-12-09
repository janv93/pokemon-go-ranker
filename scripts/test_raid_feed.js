const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const src=fs.readFileSync(path.join(__dirname,'../app.html'),'utf8');
const transform=src.match(/\/\/<transform>([\s\S]*?)\/\/<\/transform>/)[1];
const select=src.slice(src.indexOf('function selectRaidEvents('),src.indexOf('async function fetchRaids('));
const body=src.slice(src.indexOf('async function fetchRaids('),src.indexOf('let RAID_REFRESHING='));
const make=new Function('fetch','console',transform+select+body+';return {fetchRaids,selectRaidEvents};');
const now=Date.now(),event=(start,end,b,event=false)=>({start,end,b,event});
const old=[['Regidrago','5-Star Raids']],latest=[['Heatran','5-Star Raids'],['Rillaboom','3-Star Raids']],shadow=[['Shadow Dialga','5-Star Raids']];
const fresh={events:{regular:[event('2026-12-08T10:00:00','2026-12-09T06:00:00',old,true),event('2026-12-09T06:00:00','2026-12-14T20:00:00',latest,true)],shadow:[event('2026-12-01T00:00:00Z','2027-01-01T00:00:00Z',shadow)]},updatedAt:new Date(now).toISOString()};
const fallback=[{name:'Regidrago',tier:'5-Star Raids'}],date='2026-12-09T04:51:29Z';
async function check(feed,expected,failBackup=false){const urls=[],warnings=[];
const fetch=async url=>{urls.push(url);if(url.includes('janv93'))return {ok:true,json:async()=>feed};
if(failBackup)throw new Error('Offline');return {ok:true,json:async()=>url.includes('/commits?')?[{commit:{committer:{date}}}]:fallback};};
const {fetchRaids}=make(fetch,{warn:(...args)=>warnings.push(args)});
if(failBackup){await assert.rejects(fetchRaids(now),/Offline/);return;}
const result=await fetchRaids(now);assert.equal(result.s,expected);
if(expected==='LeekDuck'){assert.deepEqual(result.d.b,[...latest,...shadow]);assert.equal(result.c,fresh.updatedAt);assert.equal(urls.length,1);}
else{assert.deepEqual(result.d.b,old);assert.equal(result.c,date);assert.equal(warnings.length,1);}
}
(async()=>{
const {selectRaidEvents}=make(()=>{},console);
assert.deepEqual(selectRaidEvents(fresh.events,Date.parse('2026-12-09T05:59:59')).b,[...old,...shadow]);
assert.deepEqual(selectRaidEvents(fresh.events,Date.parse('2026-12-09T06:00:00')).b,[...latest,...shadow]);
const overlap={...fresh.events,regular:[event('2026-12-09T00:00:00','2026-12-12T00:00:00',[['Plain','5-Star Raids']]),...fresh.events.regular]};
assert.deepEqual(selectRaidEvents(overlap,Date.parse('2026-12-09T08:00:00')).b,[...latest,...shadow]);
assert.throws(()=>selectRaidEvents(fresh.events,Date.parse('2026-12-20T08:00:00')),/No current regular/);
await check(fresh,'LeekDuck');
await check({...fresh,updatedAt:new Date(now-4*36e5).toISOString()},'ScrapedDuck');
await check({...fresh,updatedAt:'invalid'},'ScrapedDuck');
await check({...fresh,events:{...fresh.events,regular:[]}},'ScrapedDuck');
await check({...fresh,events:{}},null,true);
const refreshBody=src.slice(src.indexOf('let RAID_REFRESHING='),src.indexOf('\nrefreshRaids();'));
const cache=new Map(),calls=[],ls={get:k=>cache.get(k),set:(k,v)=>cache.set(k,v)};
const render={clear:()=>calls.push('clear')},notify=()=>calls.push('render');
const refresh=new Function('ls','fetchRaids','selectRaidEvents','console','RCACHE','fillBosses','runRaid','autoReset','runAuto','setRaidSrc','setAutoSrc',
`let RD={b:[]},RDT='',RDS='',RDF=true;${refreshBody};return refreshRaids;`)(ls,async()=>({d:{b:[...latest,...shadow]},e:fresh.events,c:fresh.updatedAt,s:'LeekDuck'}),selectRaidEvents,console,render,...Array(6).fill(notify));
await Promise.all([refresh(),refresh()]);
assert.equal(calls.filter(c=>c==='clear').length,1);
await refresh();assert.equal(calls.filter(c=>c==='clear').length,1);
cache.get('rf-rd').t=0;await refresh();
assert.equal(calls.filter(c=>c==='clear').length,1);
console.log('Raid event timing, selection, refresh and fallback checks passed');
})().catch(e=>{console.error(e);process.exitCode=1;});
