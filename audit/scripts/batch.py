import sys, json, os, urllib.request, time
sys.path.insert(0,'scripts'); import rpc
from eth_utils import keccak
def sel(sig): return "0x"+keccak(text=sig).hex()[:8]
def enc_addr(a): return a.lower().replace("0x","").rjust(64,"0")

def batch_call(chain, calls, block, rpcurl=None):
    # calls: list of (id, to, data)
    url=rpcurl or rpc.RPCS[chain]
    payload=[{"jsonrpc":"2.0","id":i,"method":"eth_call","params":[{"to":to,"data":data},block]} for i,(cid,to,data) in enumerate(calls)]
    req=urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type":"application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req,timeout=90) as r:
                res=json.load(r)
            out={}
            for item in res:
                i=item["id"]; cid=calls[i][0]
                out[cid]=item.get("result")
            return out
        except Exception as e:
            time.sleep(1.5*(attempt+1)); last=str(e)
    raise RuntimeError("batch failed "+last)

def as_addr(x):
    if not x or x=="0x": return None
    return "0x"+x[-40:]
def as_int(x):
    if not x or x=="0x": return None
    return int(x,16)

if __name__=="__main__":
    chain=56; blk=hex(117672599)
    vault="0x35cadd2daa782556b7fd90a98663bacdb78d863e"
    calls=[
      ("token",vault,sel("token()")),
      ("controller",vault,sel("controller()")),
      ("governance",vault,sel("governance()")),
      ("totalSupply",vault,sel("totalSupply()")),
      ("balance",vault,sel("balance()")),
      ("pps",vault,sel("getPricePerFullShare()")),
      ("min",vault,sel("min()")),
    ]
    r=batch_call(chain,calls,blk)
    token=as_addr(r["token"]); controller=as_addr(r["controller"])
    print("token       ", token)
    print("controller  ", controller)
    print("governance  ", as_addr(r["governance"]))
    print("totalSupply ", as_int(r["totalSupply"]))
    print("balance()   ", as_int(r["balance"]))
    print("pps         ", as_int(r["pps"]))
    print("min         ", as_int(r["min"]))
    # now controller.strategies(token), controller.balanceOf(token), token.balanceOf(vault)
    calls2=[
      ("strat",controller,sel("strategies(address)")+enc_addr(token)),
      ("cbal",controller,sel("balanceOf(address)")+enc_addr(token)),
      ("vbal",token,sel("balanceOf(address)")+enc_addr(vault)),
      ("want",controller,sel("want(address)")+enc_addr(token)),
      ("cgov",controller,sel("governance()")),
      ("crewards",controller,sel("rewards()")),
      ("tname",token,sel("symbol()")),
      ("tdec",token,sel("decimals()")),
    ]
    r2=batch_call(chain,calls2,blk)
    strat=as_addr(r2["strat"])
    print("strategy    ", strat)
    print("ctrl.bal    ", as_int(r2["cbal"]))
    print("vault tokbal", as_int(r2["vbal"]))
    print("ctrl.want   ", as_addr(r2["want"]))
    print("ctrl.gov    ", as_addr(r2["cgov"]))
    print("ctrl.rewards", as_addr(r2["crewards"]))
    print("tok decimals", as_int(r2["tdec"]))
    json.dump({"vault":vault,"token":token,"controller":controller,"strategy":strat,
               "totalSupply":as_int(r["totalSupply"]),"balance":as_int(r["balance"]),
               "pps":as_int(r["pps"]),"ctrl_bal":as_int(r2["cbal"]),"vault_tokbal":as_int(r2["vbal"]),
               "decimals":as_int(r2["tdec"])}, open("evidence/eth_venus_vault_state.json","w"), indent=2)
