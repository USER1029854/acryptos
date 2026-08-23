import os, sys
from pyrevm import EVM
from eth_utils import keccak, to_checksum_address
from eth_abi import encode as abi_encode, decode as abi_decode

BSC=os.environ["BSC_RPC"]
BLK=117672599
ATT=to_checksum_address("0x00000000000000000000000000000000000A11cE")

ETH="0x2170ed0880ac9a755fd29b2688956bd959f933f8"
WBNB="0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c"

BLK_TS=1787513569
def new_evm(tracing=False):
    from pyrevm import BlockEnv
    evm=EVM(fork_url=BSC, fork_block=hex(BLK), tracing=tracing, gas_limit=60_000_000)
    evm.set_block_env(BlockEnv(number=BLK, timestamp=BLK_TS))
    return evm

def sel(sig): return keccak(text=sig)[:4]

def call(evm, to, sig, types=None, args=None, caller=ATT, value=0):
    data = sel(sig) + (abi_encode(types,args) if types else b"")
    r = evm.message_call(caller=to_checksum_address(caller), to=to_checksum_address(to), calldata=list(data), value=value)
    return bytes(r)

def sslot(holder, mapslot):
    return int.from_bytes(keccak(abi_encode(["address","uint256"],[to_checksum_address(holder), mapslot])),'big')

def find_balance_slot(evm, token, holder=ATT, maxslot=40):
    target = 777 * 10**18
    for s in list(range(maxslot)):
        slot = sslot(holder, s)
        old = evm.storage(to_checksum_address(token), slot)
        evm.insert_account_storage(to_checksum_address(token), slot, target)
        try:
            bal = int.from_bytes(call(evm, token, "balanceOf(address)", ["address"],[holder]),'big')
        except Exception:
            bal=None
        if bal == target:
            evm.insert_account_storage(to_checksum_address(token), slot, old or 0)
            return s
        evm.insert_account_storage(to_checksum_address(token), slot, old or 0)
    return None

def fund(evm, token, holder, amount, slot):
    evm.insert_account_storage(to_checksum_address(token), sslot(holder, slot), amount)

def erc20bal(evm, token, who):
    return int.from_bytes(call(evm, token, "balanceOf(address)",["address"],[who]),'big')

if __name__=="__main__":
    evm=new_evm()
    V="0xb8a203626169e418982a2cb69f920c07c93a11b3"
    sETH=find_balance_slot(evm, ETH); sWBNB=find_balance_slot(evm, WBNB)
    print("balance slots: ETH", sETH, "WBNB", sWBNB)
    fund(evm, ETH, ATT, 100*10**18, sETH); fund(evm, WBNB, ATT, 100*10**18, sWBNB)
    print("attacker ETH", erc20bal(evm,ETH,ATT)/1e18, "WBNB", erc20bal(evm,WBNB,ATT)/1e18)
    call(evm, ETH, "approve(address,uint256)", ["address","uint256"], [V, 2**256-1])
    call(evm, WBNB, "approve(address,uint256)", ["address","uint256"], [V, 2**256-1])
    sh0=erc20bal(evm,V,ATT); print("shares before", sh0)
    for amt in [10**18]:
        for sig in ["deposit(uint256)"]:
            try:
                r=call(evm, V, sig, ["uint256"], [amt])
                print(f"{sig}({amt}) OK ret={r.hex()[:80]}")
            except Exception as e:
                print(f"{sig}({amt}) REVERT: {str(e)[:160]}")
    sh1=erc20bal(evm,V,ATT)
    print("shares after", sh1, "minted", sh1-sh0)
    print("attacker ETH", erc20bal(evm,ETH,ATT)/1e18, "WBNB", erc20bal(evm,WBNB,ATT)/1e18)
