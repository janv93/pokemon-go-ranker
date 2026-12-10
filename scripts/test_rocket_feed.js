const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const src=fs.readFileSync(path.join(__dirname,'../app.html'),'utf8');
const fetchBody=src.slice(src.indexOf('async function fetchRocket('),src.indexOf('let ROCKET_REFRESHING='));
const refreshBody=src.slice(src.indexOf('let ROCKET_REFRESHING='),src.indexOf('\nrefreshRocket();'));
const now=Date.now(),g=[['Fire-type Female Grunt','fire',[['Litwick'],['Magmar'],['Delphox']],1]];
const feed={g,updatedAt:new Date(now).toISOString()};
async function validate(data,error){const urls=[],fetch=async u=>{urls.push(u);return {ok:true,json:async()=>data};};
const run=new Function('fetch',fetchBody+';return fetchRocket;')(fetch);
if(error)await assert.rejects(run(now),error);else assert.deepEqual(await run(now),{d:{g},c:data.updatedAt});
assert.equal(urls.length,1);assert(urls[0].includes('/pokemon-go-ranker/main/data/rocket.json'));}
(async()=>{await validate(feed);await validate({...feed,updatedAt:new Date(now-4*36e5).toISOString()});
await validate({...feed,updatedAt:new Date(now+6e5).toISOString()},/invalid/);
await validate({...feed,g:[['Grunt','',[],1]]},/invalid/);await validate({...feed,g:[]},/invalid/);
const cache=new Map(),calls=[],ls={get:k=>cache.get(k),set:(k,v)=>cache.set(k,v)},notify=()=>calls.push('render'),warn=()=>{};
let offline=false,requests=0;
const update=async()=>{requests++;if(offline)throw new Error('offline');return {d:{g},c:feed.updatedAt};};
const runner=new Function('ls','fetchRocket','console','setSrc','setAutoSrc','fillGrunts','run','autoReset','runAuto',
`let RK={g:[]},RKT='',RKF=true,RKE=false;${refreshBody};return {refreshRocket,state:()=>({RK,RKT,RKF,RKE})};`)(ls,update,{warn},...Array(6).fill(notify));
await Promise.all([runner.refreshRocket(),runner.refreshRocket()]);
assert.equal(requests,1);assert.equal(runner.state().RKE,false);assert.deepEqual(runner.state().RK,{g});
await runner.refreshRocket();assert.equal(requests,1);
cache.get('rf-rk3').t=0;offline=true;await runner.refreshRocket();
assert.equal(runner.state().RKE,true);assert.deepEqual(runner.state().RK,{g});
offline=false;await runner.refreshRocket();assert.equal(runner.state().RKE,false);
console.log('Rocket feed validation, caching, failure and recovery checks passed');
})().catch(e=>{console.error(e);process.exitCode=1;});
