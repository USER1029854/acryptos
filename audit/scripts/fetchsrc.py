import sys, json, os, time, urllib.request
sys.path.insert(0,'scripts'); import rpc
ES_KEYS=[os.environ["ETHERSCAN_KEY"], os.environ["ETHERSCAN_KEY2"]]
_ki=0
def es(chainid, address, action="getsourcecode"):
    global _ki
    for attempt in range(6):
        key=ES_KEYS[_ki % len(ES_KEYS)]; _ki+=1
        url=f"https://api.etherscan.io/v2/api?chainid={chainid}&module=contract&action={action}&address={address}&apikey={key}"
        try:
            with urllib.request.urlopen(url,timeout=60) as r:
                j=json.load(r)
            if j.get("status")=="1" or (j.get("result") and isinstance(j["result"],list)):
                return j
            # rate limited -> retry
            time.sleep(0.6)
        except Exception as e:
            time.sleep(1.0*(attempt+1))
    return j

def fetch_source(chainid, address, outdir="sources"):
    address=address.lower()
    cache=f"{outdir}/{chainid}_{address}.json"
    if os.path.exists(cache) and os.path.getsize(cache)>2:
        return json.load(open(cache))
    j=es(chainid,address)
    r=j["result"][0] if j.get("result") else {}
    rec={"chainid":chainid,"address":address,
         "ContractName":r.get("ContractName",""),
         "Proxy":r.get("Proxy",""),"Implementation":r.get("Implementation",""),
         "CompilerVersion":r.get("CompilerVersion",""),
         "OptimizationUsed":r.get("OptimizationUsed",""),
         "Runs":r.get("Runs",""),"EVMVersion":r.get("EVMVersion",""),
         "SourceCode":r.get("SourceCode",""),"ABI":r.get("ABI","")}
    json.dump(rec, open(cache,"w"))
    time.sleep(0.2)
    return rec

if __name__=="__main__":
    # classify list of addresses on given chain
    chainid=int(sys.argv[1]); n=int(sys.argv[2]) if len(sys.argv)>2 else 50
    tsv=sys.argv[3] if len(sys.argv)>3 else "evidence/bsc_assets_ranked.tsv"
    rows=[]
    for i,line in enumerate(open(tsv)):
        if i>=n: break
        p=line.rstrip("\n").split("\t")
        tvl,status,sym,plat,addr=p[0],p[1],p[2],p[3],p[4]
        rec=fetch_source(chainid, addr)
        impl=rec["Implementation"]
        implname=""
        if rec["Proxy"]=="1" and impl and impl!="0x"+"0"*40:
            irec=fetch_source(chainid, impl)
            implname=irec["ContractName"]
        rows.append({"tvl":tvl,"status":status,"sym":sym,"plat":plat,"addr":addr,
                     "name":rec["ContractName"],"proxy":rec["Proxy"],"impl":impl,"implname":implname})
        print(f'{tvl:>12} {status:<10} {sym:<16} {plat:<14} {addr} :: {rec["ContractName"]}'+(f' -> [{implname}] {impl}' if impl and impl!="0x"+"0"*40 else ''))
    json.dump(rows, open(f"evidence/classify_{chainid}.json","w"), indent=2)
