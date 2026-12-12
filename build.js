// Usage: node build.js <gamemaster.min.json> <rocket.json> <GAME_MASTER.json> <pokebattler-raids.json> [gamemasterDate] [raidMovesDate] [maxBossesDate] [max.json]
// Injects compacted fallback data into app.html -> index.html (GitHub Pages) and artifact.html (preview)
const fs=require('fs'),path=require('path');const root=__dirname;
const src=fs.readFileSync(path.join(root,'app.html'),'utf8');
const tf=src.match(/\/\/<transform>([\s\S]*?)\/\/<\/transform>/)[1];
const {compactGM,compactRaidMoves,compactMaxMoves,compactMax}=new Function(tf+';return {compactGM,compactRaidMoves,compactMaxMoves,compactMax};')();
const read=i=>JSON.parse(fs.readFileSync(process.argv[i],'utf8'));
const master=read(4);
const rocket=read(3),gm=compactGM(read(2)),rk={g:rocket.g},rm=compactRaidMoves(master),mx=compactMaxMoves(master),mb=compactMax(read(5)),ml=process.argv[9]?read(9):null;
if(!Array.isArray(rk.g)||!rk.g.length||!rocket.updatedAt)throw new Error('Invalid Rocket feed');
const now=new Date().toISOString(),[gmt,rmt,mbt]=[6,7,8].map(i=>process.argv[i]||now),rkt=rocket.updatedAt;
const section=name=>src.match(new RegExp('//<'+name+'>([\\s\\S]*?)//</'+name+'>'))[1];
const {overallSaved,dataKey}=new Function('GM','RM',section('calc')+section('raid')+';return {overallSaved,dataKey};')(gm,rm);
const ro={k:dataKey(),rows:overallSaved()};
const J=o=>JSON.stringify(o).replace(/</g,'\\u003c');
const iv=fs.readFileSync(path.join(root,'iv.js'),'utf8');
let out=src.replace('<script src="iv.js"></script>',()=>'<script>\n'+iv+'</script>').replace('/*GM*/null/*/GM*/',()=>J(gm)).replace('/*RK*/null/*/RK*/',()=>J(rk))
 .replace('/*RM*/null/*/RM*/',()=>J(rm)).replace('/*RO*/null/*/RO*/',()=>J(ro)).replace('/*MX*/null/*/MX*/',()=>J(mx)).replace('/*MB*/null/*/MB*/',()=>J(mb)).replace('/*ML*/null/*/ML*/',()=>J(ml))
 .replace("/*GMT*/''/*/GMT*/",()=>J(gmt)).replace("/*RKT*/''/*/RKT*/",()=>J(rkt)).replace("/*RMT*/''/*/RMT*/",()=>J(rmt)).replace("/*MBT*/''/*/MBT*/",()=>J(mbt));
fs.writeFileSync(path.join(root,'index.html'),out);
// artifact variant: page content only (host adds the document skeleton)
const head=out.match(/<head>([\s\S]*?)<\/head>/)[1].replace(/<meta charset[^>]*>\n?|<meta name="viewport"[^>]*>\n?|<link rel="(manifest|icon|apple-touch-icon)"[^>]*>\n?/g,'');
const body=out.match(/<body>([\s\S]*?)<\/body>/)[1];
fs.writeFileSync(path.join(root,'artifact.html'),head.trim()+'\n'+body.trim()+'\n');
console.log('pokemon',gm.p.length,'moves',Object.keys(gm.m).length,'grunts',rk.g.length,'raid moves',Object.keys(rm).length,'overall rows',ro.rows.length,'dynamax',mx.d.length,'gigantamax',mx.g.length,'max bosses',mb.b.length,'current Max bosses',ml&&ml.current&&ml.current.length||0,'scheduled Max events',ml&&ml.events.length||0,'bytes',out.length);
