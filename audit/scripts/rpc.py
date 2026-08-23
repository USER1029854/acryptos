#!/usr/bin/env python3
import json, os, sys, time, urllib.request, urllib.error

RPCS = {
    56: os.environ.get("BSC_RPC"),
    1: os.environ.get("ETH_RPC"),
    137: os.environ.get("POLY_RPC"),
    42161: os.environ.get("ARB_RPC"),
    8453: os.environ.get("BASE_RPC"),
}
ES_KEYS = [os.environ.get("ETHERSCAN_KEY"), os.environ.get("ETHERSCAN_KEY2")]

def rpc(chain, method, params, rpcurl=None, tries=4):
    url = rpcurl or RPCS[chain]
    data = json.dumps({"jsonrpc":"2.0","method":method,"params":params,"id":1}).encode()
    last=None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={"Content-Type":"application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                j = json.load(r)
            if "error" in j:
                last = j["error"]; time.sleep(1.2*(i+1)); continue
            return j["result"]
        except Exception as e:
            last = str(e); time.sleep(1.5*(i+1))
    raise RuntimeError(f"rpc {method} failed: {last}")

def call(chain, to, data, block="latest"):
    return rpc(chain, "eth_call", [{"to":to,"data":data}, block])

def get_code(chain, addr, block="latest"):
    return rpc(chain, "eth_getCode", [addr, block])

def get_storage(chain, addr, slot, block="latest"):
    if isinstance(slot,int): slot = hex(slot)
    return rpc(chain, "eth_getStorageAt", [addr, slot, block])

def balance(chain, addr, block="latest"):
    return int(rpc(chain, "eth_getBalance", [addr, block]),16)

# ERC20 helpers via selector
def _sel(sig):
    from Crypto.Hash import keccak
    k=keccak.new(digest_bits=256); k.update(sig.encode()); return "0x"+k.hexdigest()[:8]

import hashlib
def keccak256(b):
    # use pysha3? fallback to web3
    from eth_utils import keccak as ek
    return ek(b)

def sel(sig):
    from eth_utils import keccak as ek
    return "0x"+ek(text=sig).hex()[:8]

def erc20_balance(chain, token, holder, block="latest"):
    d = sel("balanceOf(address)") + holder[2:].rjust(64,"0")
    r = call(chain, token, d, block)
    return int(r,16) if r and r!="0x" else 0

def call_uint(chain, to, sig, block="latest"):
    d = sel(sig)
    r = call(chain, to, d, block)
    return int(r,16) if r and r!="0x" else None

def call_addr(chain, to, sig, block="latest"):
    d = sel(sig)
    r = call(chain, to, d, block)
    if not r or r=="0x": return None
    return "0x"+r[-40:]

def es_get(chainid, params, keyidx=0):
    params = dict(params); params["chainid"]=str(chainid); params["apikey"]=ES_KEYS[keyidx]
    q = "&".join(f"{k}={v}" for k,v in params.items())
    url = f"https://api.etherscan.io/v2/api?{q}"
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)
        except Exception as e:
            time.sleep(1.5*(i+1)); last=str(e)
    raise RuntimeError(f"etherscan failed {last}")

if __name__=="__main__":
    print("rpc helper loaded")
