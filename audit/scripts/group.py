import sys, json, urllib.request, time
sys.path.insert(0,'scripts'); import rpc
from eth_utils import keccak
BLK=hex(117672599); URL=rpc.RPCS[56]
IMPL_SLOT=int.from_bytes(keccak(text="eip1967.proxy.implementation"),'big')-1
BEACON_SLOT=int.from_bytes(keccak(text="eip1967.proxy.beacon"),'big')-1
def sel(s): return "0x"+keccak(text=s).hex()[:8]
def enc(a): return a.lower().replace("0x","").rjust(64,'0')
def a(x): return "0x"+x[-40:] if x and x!="0x" and int(x,16)!=0 else None

def batch(reqs):
    # reqs: list of (id, method, params)
    payload=[{"jsonrpc":"2.0","id":i,"method":m,"params":p} for i,(m,p) in enumerate(reqs)]
    data=json.dumps(payload).encode()
    for _ in range(4):
        try:
            rq=urllib.request.Request(URL,data=data,headers={"Content-Type":"application/json"})
            with urllib.request.urlopen(rq,timeout=100) as r: res=json.load(r)
            out={it["id"]:it.get("result") for it in res}
            return out
        except Exception as e: time.sleep(2); last=e
    raise last

vaults=[]
for i,line in enumerate(open("evidence/bsc_assets_ranked.tsv")):
    if i>=30: break
    p=line.rstrip().split("\t"); vaults.append(p)  # tvl,status,sym,plat,addr

# Round 1: beacon slot, impl slot, controller(), token() for each
reqs=[]; idx={}
for j,(tvl,st,sym,plat,V) in enumerate(vaults):
    idx[('beacon',j)]=len(reqs); reqs.append(("eth_getStorageAt",[V,hex(BEACON_SLOT),BLK]))
    idx[('impl',j)]=len(reqs);   reqs.append(("eth_getStorageAt",[V,hex(IMPL_SLOT),BLK]))
    idx[('ctrl',j)]=len(reqs);   reqs.append(("eth_call",[{"to":V,"data":sel("controller()")},BLK]))
    idx[('tok',j)]=len(reqs);    reqs.append(("eth_call",[{"to":V,"data":sel("token()")},BLK]))
r1=batch(reqs)
info=[]
for j,(tvl,st,sym,plat,V) in enumerate(vaults):
    beacon=a(r1[idx[('beacon',j)]]); impl=a(r1[idx[('impl',j)]])
    ctrl=a(r1[idx[('ctrl',j)]]); tok=a(r1[idx[('tok',j)]])
    info.append(dict(tvl=tvl,st=st,sym=sym,plat=plat,V=V,beacon=beacon,impl1967=impl,ctrl=ctrl,tok=tok))

# Round 2: beacon.implementation() ; controller.strategies(token)
reqs=[]; idx={}
for j,d in enumerate(info):
    if d["beacon"]:
        idx[('bimpl',j)]=len(reqs); reqs.append(("eth_call",[{"to":d["beacon"],"data":sel("implementation()")},BLK]))
    if d["ctrl"] and d["tok"]:
        idx[('strat',j)]=len(reqs); reqs.append(("eth_call",[{"to":d["ctrl"],"data":sel("strategies(address)")+enc(d["tok"])},BLK]))
r2=batch(reqs) if reqs else {}
for j,d in enumerate(info):
    d["beaconImpl"]=a(r2[idx[('bimpl',j)]]) if ('bimpl',j) in idx else None
    d["strat"]=a(r2[idx[('strat',j)]]) if ('strat',j) in idx else None

# Round 3: strat impl slot ; code of logic
reqs=[]; idx={}
for j,d in enumerate(info):
    if d["strat"]:
        idx[('si',j)]=len(reqs); reqs.append(("eth_getStorageAt",[d["strat"],hex(IMPL_SLOT),BLK]))
r3=batch(reqs) if reqs else {}
for j,d in enumerate(info):
    d["stratImpl"]=a(r3[idx[('si',j)]]) if ('si',j) in idx else (d["strat"])
    d["logic"]=d["beaconImpl"] or d["stratImpl"] or d["strat"]

# Round 4: code of each logic
reqs=[]; idx={}
seen={}
logics=list({d["logic"] for d in info if d["logic"]})
for k,L in enumerate(logics):
    idx[L]=len(reqs); reqs.append(("eth_getCode",[L,BLK]))
r4=batch(reqs) if reqs else {}
lhash={}
for L in logics:
    c=r4[idx[L]]
    lhash[L]="0x"+keccak(bytes.fromhex(c[2:])).hex()[:10] if c and c!="0x" else None
for d in info:
    d["logicHash"]=lhash.get(d["logic"])
json.dump(info, open("evidence/vault_grouping.json","w"), indent=2)
for d in info:
    print(f'{d["tvl"]:>11} {d["sym"]:<15} {d["plat"]:<13} ctrl={(d["ctrl"] or "-")[:10]} logic={(d["logic"] or "-")} hash={d["logicHash"]}')
from collections import Counter
print("\n=== logic families ===")
for h,n in Counter(d["logicHash"] for d in info).most_common(): print(f"  {h}: {n}")
print("=== controllers ===")
for h,n in Counter(d["ctrl"] for d in info).most_common(): print(f"  {h}: {n}")
