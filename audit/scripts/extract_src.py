import sys, json, os, re
def extract(cachefile, outdir):
    rec=json.load(open(cachefile))
    name=rec["ContractName"] or "unknown"
    addr=rec["address"]
    src=rec["SourceCode"]
    base=f"{outdir}/{addr}_{name}"
    os.makedirs(base, exist_ok=True)
    files={}
    if src.startswith("{{") or src.startswith("{\""):
        s=src
        if s.startswith("{{"): s=s[1:-1]
        try:
            obj=json.loads(s)
            sources=obj.get("sources", obj)
            for path,v in sources.items():
                content=v["content"] if isinstance(v,dict) and "content" in v else v
                safe=path.replace("/","__")
                open(f"{base}/{safe}","w").write(content)
                files[path]=len(content)
        except Exception as e:
            open(f"{base}/{name}.sol","w").write(src)
            files["_raw"]=len(src)
    else:
        open(f"{base}/{name}.sol","w").write(src)
        files[name]=len(src)
    return base, name, files

if __name__=="__main__":
    base,name,files=extract(sys.argv[1], sys.argv[2] if len(sys.argv)>2 else "sources/tree")
    print(f"{name} -> {base}")
    for f,l in sorted(files.items(), key=lambda x:-x[1]): print(f"  {l:>7}  {f}")
