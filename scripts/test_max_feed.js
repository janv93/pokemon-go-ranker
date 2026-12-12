const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const src=fs.readFileSync(path.join(__dirname,'../app.html'),'utf8');
const transform=src.match(/\/\/<transform>([\s\S]*?)\/\/<\/transform>/)[1];
const compactMax=new Function(transform+';return compactMax;')();
const selectorStart=src.indexOf('function currentMaxBossRows('),selectorEnd=src.indexOf('\nlet MBL=',selectorStart);
assert(selectorStart>=0&&selectorEnd>selectorStart,'Pokebattler current Max selector is present');
const makeCurrentRows=new Function('MB',src.slice(selectorStart,selectorEnd)+';return currentMaxBossRows;');
const currentRows=(feed,time)=>makeCurrentRows(feed)(time);
const now=Date.parse('2026-12-12T22:30:00Z');

const feed=compactMax({tiers:[
  {tier:'RAID_LEVEL_6_MAX',info:{hp:100000,cpm:.9},raids:[
    {pokemon:'INTELEON_GIGANTAMAX',endDate:Date.parse('2026-12-08T21:00:00Z'),bossStats:{hp:100000,cpm:.9}},
  ]},
  {tier:'RAID_LEVEL_5_MAX',info:{hp:20000,cpm:.7},raids:[
    {pokemon:'MOLTRES',endDate:'2026-12-08T21:00:00Z',bossStats:{hp:20000,cpm:.7}},
    {pokemon:'CHANSEY',startDate:Date.parse('2026-12-10T00:00:00Z'),endDate:Date.parse('2026-12-15T00:00:00Z'),bossStats:{hp:20000,cpm:.7}},
    {pokemon:'FUTURE_BOSS',startDate:Date.parse('2026-12-13T00:00:00Z'),endDate:Date.parse('2026-12-14T00:00:00Z'),bossStats:{hp:20000,cpm:.7}},
  ]},
  {tier:'RAID_LEVEL_6_MAX_LEGACY',info:{hp:100000,cpm:.9},raids:[
    {pokemon:'OLD_GIGANTAMAX',bossStats:{hp:100000,cpm:.9}},
  ]},
]},now);

assert.deepEqual(feed.b.map(b=>[b[0],b[2]]),[
  ['INTELEON_GIGANTAMAX',1],
  ['MOLTRES',1],
  ['CHANSEY',0],
  ['FUTURE_BOSS',2],
  ['OLD_GIGANTAMAX',1],
],'date ranges and Pokebattler past/future tiers determine status');
assert.deepEqual(currentRows(feed,now).map(b=>b[0]),['CHANSEY'],'expired and upcoming bosses are not current');
assert.deepEqual(currentRows(feed,Date.parse('2026-12-16T00:00:00Z')).map(b=>b[0]),[],
  'a current boss drops out when its end time passes');
assert.deepEqual(currentRows(feed,Date.parse('2026-12-13T01:00:00Z')).map(b=>b[0]),['CHANSEY','FUTURE_BOSS'],
  'an upcoming boss enters the current list during its date range');

const legacyFeed={b:[
  ['INTELEON_GIGANTAMAX','6',1,100000,.9,15,2,1],
  ['MOLTRES','5',1,20000,.7,4,2,1],
  ['CHANSEY','3',0,12000,.6,1,0,1],
  ['UPCOMING','5',2,20000,.7,4,2,0],
]};
assert.deepEqual(currentRows(legacyFeed,now).map(b=>b[0]),['CHANSEY'],
  'older embedded Pokebattler rows without dates still honor past/current/upcoming status');

console.log('Pokebattler Max boss date checks passed');
