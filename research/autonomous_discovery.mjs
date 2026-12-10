// Phase 2A: query-free co-occurrence hypothesis mapper; Node >=18, no dependencies.
import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
function mapCandidates(papers,limit=1000){
 const normalize=s=>s.trim().toLowerCase().replace(/\s+/g," ");
 const cmp=(a,b)=>a<b?-1:a>b?1:0;
 const scope=p=>p.scope||"genomics";
 const byId=new Map(),doi=new Set(),index=new Map(),adj=new Map();
 for(const p of [...papers].sort((a,b)=>cmp(String(a.id),String(b.id)))){
  if(!p.id||!p.title||!p.url||!Array.isArray(p.concepts))throw Error("missing source fields");
  const id=String(p.id),d=p.doi?normalize(p.doi):"";
  if(byId.has(id)||d&&doi.has(d))continue;
  byId.set(id,p);if(d)doi.add(d);
  const concepts=[...new Set(p.concepts.map(normalize).filter(Boolean))].sort(cmp);
  for(const c of concepts){if(!index.has(c))index.set(c,new Set());index.get(c).add(id);if(!adj.has(c))adj.set(c,new Map());}
  for(let i=0;i<concepts.length;i++)for(let j=i+1;j<concepts.length;j++){const a=concepts[i],b=concepts[j];for(const [x,y] of [[a,b],[b,a]]){if(!adj.get(x).has(y))adj.get(x).set(y,new Set());adj.get(x).get(y).add(id);}}
 }
 const pairs=new Map();
 for(const [bridge,neighbors] of [...adj].sort((a,b)=>cmp(a[0],b[0]))){
  const n=[...neighbors.keys()].sort(cmp);
  for(let i=0;i<n.length;i++)for(let j=i+1;j<n.length;j++){
   const a=n[i],b=n[j];if(adj.get(a).has(b))continue;
   const left=[...neighbors.get(a)].sort(cmp),right=[...neighbors.get(b)].sort(cmp);
   let witness=null;
   for(const x of left){for(const y of right){if(x!==y&&scope(byId.get(x))!==scope(byId.get(y))){witness=[x,y];break;}}if(witness)break;}
   if(!witness)continue;
   const key=JSON.stringify([a,b]);if(!pairs.has(key))pairs.set(key,{a,b,paths:[],score:0,popularity:index.get(a).size*index.get(b).size});
   const entry=pairs.get(key),weight=Math.sqrt(left.length*right.length)/Math.max(1,Math.log2(n.length+1));
   entry.score+=weight;
   entry.paths.push({bridge,left_ids:left,right_ids:right,cross_scope_witness:witness,weight});
  }
 }
 const candidates=[...pairs.values()];const order=(a,b)=>cmp(a.a,b.a)||cmp(a.b,b.b);
 const decorate=c=>({...c,status:"unreviewed_cooccurrence_hypothesis",prior_art:"not_checked",paths:c.paths.sort((a,b)=>b.weight-a.weight||cmp(a.bridge,b.bridge))});
 const graph=[...candidates].sort((a,b)=>b.score-a.score||order(a,b)).slice(0,limit).map(decorate);
 const popularity=[...candidates].sort((a,b)=>b.popularity-a.popularity||order(a,b)).slice(0,limit).map(decorate);
 const ids=new Set(graph.flatMap(c=>c.paths.flatMap(p=>[...p.left_ids,...p.right_ids])).concat(popularity.flatMap(c=>c.paths.flatMap(p=>[...p.left_ids,...p.right_ids]))));
 const sources=Object.fromEntries([...ids].sort(cmp).map(id=>{const p=byId.get(id);return [id,{title:p.title,url:p.url,doi:p.doi||null,year:p.year,scope:scope(p)}];}));
 return {input_records:papers.length,unique_records:byId.size,concepts:index.size,candidate_count:candidates.length,limit,graph,popularity,sources};
}
function selfTest(){
 const p=(id,scope,concepts)=>({id,scope,concepts,title:id,url:"https://example.org/"+id});
 const data=[p("1","genomics",["A","X"]),p("2","chemistry",["B","X"]),p("3","chemistry",["C","X"]),p("4","genomics",["A","C"]),p("1","genomics",["duplicate"])];
 const r=mapCandidates(data,10);
 if(r.unique_records!==4||!r.graph.some(c=>c.a==="a"&&c.b==="b")||r.graph.some(c=>c.a==="a"&&c.b==="c")||r.graph.some(c=>c.a==="b"&&c.b==="c"))throw Error("fixture failed");
 if(JSON.stringify(r)!==JSON.stringify(mapCandidates(data,10)))throw Error("non deterministic");
 if(mapCandidates([p("1","genomics",["A","X"]),p("2","genomics",["B","X"])],10).candidate_count!==0)throw Error("scope control failed");
 return "3 fixture checks passed";
}
if(process.argv[2]==="--self-test"){console.log(selfTest());}else{
 const [input,output,rawLimit]=process.argv.slice(2); if(!input||!output)throw Error("usage: node research/autonomous_discovery.mjs input.json output.json [limit]");
 const limit=rawLimit===undefined?1000:Number(rawLimit);if(!Number.isSafeInteger(limit)||limit<1)throw Error("invalid limit");
 const raw=readFileSync(input);const result=mapCandidates(JSON.parse(raw),limit);result.input_sha256=createHash("sha256").update(raw).digest("hex");writeFileSync(output,JSON.stringify(result,null,2)+"\n");console.log(JSON.stringify({candidate_count:result.candidate_count,returned:result.graph.length}));
}
