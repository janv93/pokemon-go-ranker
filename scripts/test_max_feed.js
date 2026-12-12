const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const src=fs.readFileSync(path.join(__dirname,'../app.html'),'utf8');
assert(src.includes("data/max.json"),'the live Max Battle schedule comes from the LeekDuck feed');
assert(!src.includes("fight.pokebattler.com/raids"),'Pokebattler is no longer queried for current Max boss status');

const start=src.indexOf('function currentMaxBossRows('),end=src.indexOf('\nlet MBL=',start);
assert(start>=0&&end>start,'Max Battle schedule selector is present');
const makeRows=(GM,MB,ML)=>new Function('GM','MB','ML','MAX_UNKNOWN',src.slice(start,end)+';return currentMaxBossRows;')(GM,MB,ML,new Set());
const currentRows=makeRows(
  {p:[['inteleon','Inteleon'],['charizard','Charizard'],['eevee','Eevee']]},
  {b:[
    ['INTELEON_GIGANTAMAX','6',0,60000,.75,1,0,1],
    ['CHARIZARD','3',1,12000,.6,1,0,0],
  ],t:{'3':[12000,.6],'5':[15000,.75],'6':[60000,.75]}},
  {events:[
    {start:'2026-12-10T00:00:00Z',end:'2026-12-13T00:00:00Z',b:[{name:'Charizard',gigantamax:false,tier:'3'}]},
    {start:'2026-12-14T00:00:00Z',end:'2026-12-15T00:00:00Z',b:[{name:'Eevee',gigantamax:false,tier:'1'}]},
    {start:'2026-12-01T00:00:00Z',end:'2026-12-02T00:00:00Z',b:[{name:'Inteleon',gigantamax:true,tier:'6'}]},
  ]},
);
const now=Date.parse('2026-12-12T12:00:00Z');
assert.deepEqual(currentRows(now),[
  ['CHARIZARD','3',0,12000,.6,1,0,0],
],'only bosses in LeekDuck active event windows are current; the outdated Inteleon status is ignored');
assert.deepEqual(currentRows(Date.parse('2026-12-13T00:00:00Z')),[],'a boss stops being current as soon as its LeekDuck event ends');

const synthetic=makeRows(
  {p:[['eevee','Eevee'],['sandshrew_alolan','Sandshrew (Alolan)']]},
  {b:[],t:{'1':[5000,.5]}},
  {events:[{start:'2026-12-10T00:00:00Z',end:'2026-12-13T00:00:00Z',b:[
    {name:'Eevee',gigantamax:false,tier:'1'},
    {name:'Alolan Sandshrew',gigantamax:false,tier:'1'},
  ]}]},
);
assert.deepEqual(synthetic(now),[
  ['EEVEE','1',0,5000,.5,1,0,0],
  ['SANDSHREW_ALOLAN','1',0,5000,.5,1,0,0],
],'new and regional LeekDuck bosses can use tier defaults');
const live=makeRows(
  {p:[['chansey','Chansey'],['deino','Deino'],['espurr','Espurr'],['inteleon','Inteleon']]},
  {b:[['INTELEON_GIGANTAMAX','6',0,60000,.75,1,0,1]],t:{'2':[8000,.6],'3':[12000,.6]}},
  {current:[
    {name:'Chansey',gigantamax:false,tier:'3'},
    {name:'Deino',gigantamax:false,tier:'3'},
    {name:'Espurr',gigantamax:false,tier:'2'},
  ],events:[
    {start:'2026-12-01T00:00:00Z',end:'2026-12-02T00:00:00Z',b:[{name:'Inteleon',gigantamax:true,tier:'6'}]},
  ]},
);
assert.deepEqual(live(now),[
  ['CHANSEY','3',0,12000,.6,1,0,0],
  ['DEINO','3',0,12000,.6,1,0,0],
  ['ESPURR','2',0,8000,.6,1,0,0],
],'the current roster includes all active Power Spot bosses and excludes expired LeekDuck events');
const unknown=makeRows(
  {p:[]},{b:[],t:{}},{events:[{start:'2026-12-10T00:00:00Z',end:'2026-12-13T00:00:00Z',b:[{name:'Unknown',gigantamax:false,tier:'3'}]}]},
);
assert.deepEqual(unknown(now),[],'unreleased or unrecognized names do not break Max rankings');

console.log('LeekDuck Max Battle status checks passed');
