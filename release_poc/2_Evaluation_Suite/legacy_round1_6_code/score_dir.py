import json,glob,re,collections,sys,math
def wil(k,n,z=1.96):
    if not n: return (0,0)
    p=k/n;d=1+z*z/n;c=p+z*z/(2*n);a=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return round((c-a)/d*100),round((c+a)/d*100)
def norm(m):
    m=re.sub(r'\d+','N',m);m=re.sub(r"'[^']*'","'X'",m);m=re.sub(r'\[.*?\]','[..]',m);return m[:80]
for d in sys.argv[1:]:
    R=[json.load(open(f)) for f in sorted(glob.glob(d+'/*.json'))]
    n=len(R);f=sum(bool(r['first_attempt_ok']) for r in R);g=sum(bool(r['final_ok']) for r in R)
    pat=sum(r.get('chosen_pattern')==r['pattern_expected'] for r in R)
    print(f"{d}: n={n} first={f} {wil(f,n)} final={g} {wil(g,n)} pattern={pat} avg_s={sum(r['total_seconds'] for r in R)/max(n,1):.0f}")
    c=collections.Counter()
    for r in R:
        for m in {norm(x['message']) for x in r['attempts'][0]['issues']}: c[m]+=1
    for k,v in c.most_common(6): print('  ',v,k)
