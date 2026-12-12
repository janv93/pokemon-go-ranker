const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const src=fs.readFileSync(path.join(__dirname,'../app.html'),'utf8');
assert(src.includes('data/max.json'),'the live Max roster comes from the published feed');
assert(!src.includes('fight.pokebattler.com/raids'),'Pokebattler is not queried for current Max boss status');

const start=src.indexOf('function currentMaxBossRows('),end=src.indexOf('\nlet MBL=',start);
assert(start>=0&&end>start,'Max Battle roster selector is present');
const selector=src.slice(start,end);
assert(!selector.includes('events')&&!selector.includes('LeekDuck'),'current Max bosses use only the live roster');
const currentRows=(GM,MB,ML)=>new Function('GM','MB','ML','MAX_UNKNOWN',selector+';return currentMaxBossRows;')(GM,MB,ML,new Set())();
assert.deepEqual(currentRows(
  {p:[['chansey','Chansey'],['deino','Deino'],['espurr','Espurr'],['inteleon','Inteleon']]},
  {b:[['INTELEON_GIGANTAMAX','6',0,60000,.75,1,0,1]],t:{'2':[8000,.6],'3':[12000,.6]}},
  {current:[
    {name:'Chansey',gigantamax:false,tier:'3'},
    {name:'Deino',gigantamax:false,tier:'3'},
    {name:'Espurr',gigantamax:false,tier:'2'},
  ],events:[
    {start:'2026-12-01T00:00:00Z',end:'2026-12-02T00:00:00Z',b:[{name:'Inteleon',gigantamax:true,tier:'6'}]},
  ]},
),[
  ['CHANSEY','3',0,12000,.6,1,0,0],
  ['DEINO','3',0,12000,.6,1,0,0],
  ['ESPURR','2',0,8000,.6,1,0,0],
],'use only the live roster, not stale or future event schedules');

assert.deepEqual(currentRows(
  {p:[['eevee','Eevee'],['sandshrew_alolan','Sandshrew (Alolan)']]},
  {b:[],t:{'1':[5000,.5]}},
  {current:[
    {name:'Eevee',gigantamax:false,tier:'1'},
    {name:'Alolan Sandshrew',gigantamax:false,tier:'1'},
  ]},
),[
  ['EEVEE','1',0,5000,.5,1,0,0],
  ['SANDSHREW_ALOLAN','1',0,5000,.5,1,0,0],
],'regional and new species can use tier defaults');

assert.deepEqual(currentRows({p:[]},{b:[],t:{}},{current:[
  {name:'Unknown',gigantamax:false,tier:'3'},
]}),[],'unrecognized species do not break Max rankings');

console.log('Snack Nap Max Battle roster checks passed');
