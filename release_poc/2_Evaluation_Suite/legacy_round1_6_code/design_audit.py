import json,glob,sys,collections,re
bench={b['id']:b for b in json.load(open(sys.argv[1]))}
def audit(d):
    S={}
    for f in glob.glob(d+'/spec/*.json'):
        S[f.split('/')[-1][:-5]]=json.load(open(f))
    c=collections.defaultdict(collections.Counter); hit=collections.Counter(); ask=collections.Counter()
    for i,s in S.items():
        t=s['theme']
        for k in('page','corners','button','font','density'): c[k][t[k]]+=1
        v=bench[i]['visual_brief'].lower()
        cues={'dark':('dark' if re.search(r'\bdark\b|black|night|cinematic|midnight',v) else None, t['page']=='dark'),
              'round':('r' if re.search(r'round|pill|soft|friendly',v) else None, t['corners']=='round' or t['button']=='pill'),
              'serif':('s' if re.search(r'serif|editorial|magazine|literary',v) else None, t['font']!='sans'),
              'square':('q' if re.search(r'square|sharp|terminal|monospace|hard',v) else None, t['corners']=='square')}
        for k,(a,ok) in cues.items():
            if a: ask[k]+=1; hit[k]+=ok
    print(d.split('/')[-1],len(S),{k:dict(v) for k,v in c.items()})
    print('  followed cue:',{k:f"{hit[k]}/{ask[k]}" for k in ask})
for d in sys.argv[2:]: audit(d)
