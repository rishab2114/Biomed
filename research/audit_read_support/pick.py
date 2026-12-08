import gzip,json,random
rng=random.Random(777)
for S in ('HG002','HG003'):
    r=json.load(gzip.open(f'/home/user/Biomed/benchmarks/receipts/read_support_{S.lower()}.json.gz','rt'))
    new,ctl=r['newly_asserted'],r['long_standing_control']
    special=[x for x in new+ctl if x[6]<10 or (x[6]>=10 and not (x[7]>=3 and x[7]/x[6]>=0.2))]
    pick={tuple(x[:2]):x for x in special+rng.sample(new,150)+rng.sample(ctl,150)}
    rows=sorted(pick.values())
    json.dump(rows,open(f'{S}.pick.json','w'))
    with open(f'{S}.pick.bed','w') as f:
        for x in rows: f.write(f'{x[0]}\t{x[1]-1}\t{x[1]}\n')
    print(S,len(rows),'sites,',len(special),'special')
