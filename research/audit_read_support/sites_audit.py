import sys, gzip, json, random, subprocess
S = sys.argv[1]
def norm_gt(g): return tuple(sorted(g.replace('|','/').split('/')))
old_pos = set(); old_keys = set()
for l in open(f'{S}.old.tsv'):
    c,p,r,a,g,f = l.rstrip('\n').split('\t')
    old_pos.add((c,int(p))); old_keys.add((c,int(p),r,tuple(a.split(',')),norm_gt(g)))
new=[]; ls=[]; filt_new=0; gts={}
for l in open(f'{S}.new.tsv'):
    c,p,r,a,g,f = l.rstrip('\n').split('\t'); p=int(p); alts=tuple(a.split(','))
    if not (len(r)==1 and all(len(x)==1 for x in alts)): continue
    key=(c,p,r,alts,norm_gt(g))
    if not any((c,q) in old_pos for q in range(p-10,p+11)):
        new.append(key); filt_new += (f!='PASS'); gts[norm_gt(g)]=gts.get(norm_gt(g),0)+1
    elif key in old_keys: ls.append(key)
# stratum via bedtools on point intervals
def strat(keys):
    bed='\n'.join(f'{k[0]}\t{k[1]-1}\t{k[1]}' for k in keys)+'\n'
    out=subprocess.run(['bedtools','intersect','-u','-a','stdin','-b',f'bed/{S}.shareddiff.bed'],input=bed,capture_output=True,text=True).stdout
    d={(x.split()[0],int(x.split()[2])) for x in out.splitlines()}
    return ['difficult' if (k[0],k[1]) in d else 'not_difficult' for k in keys]
ns=strat(new); lss=strat(ls)
r=json.load(gzip.open(f'/home/user/Biomed/benchmarks/receipts/read_support_{S.lower()}.json.gz','rt'))
rec_new={(x[0],x[1],x[2],x[3],x[4],x[5]) for x in r['newly_asserted']}
aud_new={(k[0],k[1],k[2],','.join(k[3]),'/'.join(k[4]),s) for k,s in zip(new,ns)}
print(S,'newly asserted: audit',len(aud_new),'receipt',len(rec_new),'IDENTICAL' if aud_new==rec_new else f'DIFF only_audit={len(aud_new-rec_new)} only_receipt={len(rec_new-aud_new)}')
print(S,'  newly asserted with FILTER != PASS:',filt_new,' genotypes:',gts)
pool={'difficult':[],'not_difficult':[]}
for k,s in zip(ls,lss): pool[s].append((*k,s))
print(S,'long-standing pool: audit',{s:len(v) for s,v in pool.items()},'receipt',r['site_set_sizes']['long_standing'])
rng=random.Random(20261208); samp=[]
for s in ('difficult','not_difficult'): samp+=rng.sample(sorted(pool[s]),3000)
aud_c=sorted((k[0],k[1],k[2],','.join(k[3]),'/'.join(k[4]),k[5]) for k in samp)
rec_c=sorted(tuple(x[:6]) for x in r['long_standing_control'])
print(S,'control sample reproduced from seed:', aud_c==rec_c, '| every control site in pool & identical in v3.3.2:', all((x[0],x[1],x[2],tuple(x[3].split(',')),tuple(x[4].split('/'))) in old_keys for x in r['long_standing_control']))
