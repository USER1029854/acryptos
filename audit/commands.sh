#!/usr/bin/env bash
# ACryptoS audit — key commands in order (re-runnable). Requires: python3, jq, curl,
# pip: web3 eth_abi eth_utils evmole pyrevm py-solc-x ; npm: sevm (in tools/).
set -e
cd "$(dirname "$0")"
source scripts/config.sh   # API keys + RPC endpoints

# --- Phase 0: intake ---
curl -s "https://api.llama.fi/protocol/acryptos" -o evidence/defillama_acryptos.json
curl -s "https://raw.githubusercontent.com/DefiLlama/DefiLlama-Adapters/main/projects/acryptos/index.js" -o sources/adapter_index.js
curl -s "https://api.unrekt.net/api/v2/acryptos-asset" -o evidence/unrekt_acryptos_asset.json
jq -r '.assets["56"] | to_entries | map(.value) | sort_by(-(.tvl_usd|tonumber)) | .[] | [.tvl_usd,.status,.tokensymbol,.platform,.address] | @tsv' \
   evidence/unrekt_acryptos_asset.json > evidence/bsc_assets_ranked.tsv

# --- Phase 2/3: classify + group value-holders by runtime code hash ---
python3 scripts/fetchsrc.py 56 50            # -> evidence/classify_56.json + sources/56_*.json
python3 scripts/group.py                     # -> evidence/vault_grouping.json (template families, controllers)

# --- Phase 2: recover unverified gen2 ACLM ---
# beacon.implementation() resolution, bytecode dump, selectors (evmole), decompile (sevm), constants (pyevmasm)
python3 - <<'PY'
import sys; sys.path.insert(0,'scripts'); import rpc
for a,l in [("0x4ec70cc0d018c0a69d5e54e5acaf089c6f3b12b1","uni_v3_aclm"),
            ("0x36d206f624eaa3a4ea31da6ade5c2a7a5ddb088f","venus_new")]:
    open(f"decompiled/{l}.bin","w").write(rpc.get_code(56,a,hex(117672599)))
PY
node tools/decompile.js decompiled/uni_v3_aclm.bin decompiled/uni_v3_aclm.sol.txt

# --- Phase 8: fork PoCs (pyrevm, BSC @117672599, block env fixed) ---
python3 scripts/fork.py                       # deposit interface probe + gen2 Venus fair-share proof
python3 scripts/rebalance_slot0.py            # VLT deviation guard proof (checkUpkeep/performUpkeep)
# crown-jewel live state:
python3 scripts/batch.py                      # -> evidence/eth_venus_vault_state.json

# --- verification ---
python3 verify_manifest.py
