# ACryptoS Audit — Carry-Forward State
Pinned blocks: BSC=117672599, ETH=25819973, ARB=497648316, BASE=50362119
Target: DefiLlama acryptos (id 208). TVL: BSC $9.43M (89%), ARB $874k, AVAX $116k, BASE $114k.
Adapter (acryptos/index.js): cop-out, fetches off-chain api.unrekt.net; names NO contracts.
Registry source: api.unrekt.net/api/v2/acryptos-asset -> assets keyed by chainid.
  BSC: 283 assets (97 active, 186 deprecated). Ranked -> evidence/bsc_assets_ranked.tsv

## ARCHITECTURE
Gen1 (non-proxy, Solidity 0.5, Yearn yVault v1 fork): ACryptoSVault, ACryptoSVaultBnb,
  ACryptoSVault0 (ACS stake), ACryptoSVault0V2_ACSI (ACSI stake). Vault -> controller -> strategy.
Gen2 (ACryptoSBeaconProxy): beacon impls:
  0x36d206f624eaa3a4ea31da6ade5c2a7a5ddb088f  Venus leveraged single-token vault (NEW)
  0x4ec70cc0d018c0a69d5e54e5acaf089c6f3b12b1  Uniswap V3 ACLM
  0x89952a6db64d0c731b8e0b7545a0709d2a912539  Pancake V3 ACLM
  0x26f4e9f1cc37cd70f4962e7e1dea2cb6498a2e70  Biswap V3 ACLM
  0x52b6ea084a1f2e6177b23a7e17fbba8518aa3843  channel vault
  0xbf0febc00e6d54d22860a94d23775a07591c3ee2  apelending vault
  0xf347d2c9ea27f7f053cbb122bfada5ebf442b2bb  dforce vault
  0xc1369824cb225f1326ddf2a55075d5337e392ddf  annex vault
  0xee08a1f285e3763e967e923565eef3b0c791d8a5  valas vault (ERC1967)
ACS token 0x8888888888f004100C0353d657BE6300587A6CcD = ERC1967Proxy -> impl 0x02d444de78224490141176e50c57da97b2a6aa8d (upgradeable! has controller())

## CROWN JEWEL (verified on-chain @117672599)
Vault 0x35cadd2daa782556b7fd90a98663bacdb78d863e ACryptoSVault "acsETH" (DEPRECATED but $5.47M)
  token=ETH 0x2170ed0880ac9a755fd29b2688956bd959f933f8 (18dec)
  controller=0xd95b9c08285045393862607d6e5fc2d95b9ce129
  governance=0xfd6e996c8960d521e3d2624cc4c6648cfa1217b7 (vault+controller same)
  rewards=0xe4d2ed31fecd197a1857f6619cb60f5fcb7f13b7
  strategy=0x97add6f966e74776de2a1eb1ddae175d88448d77 (Venus leveraged) <-- holds 2198.95 ETH
  totalSupply=1962.03 acsETH, balance()=2198.95 ETH, pps=1.1207, min=10000(keeps 0 on hand)

## CROWN-JEWEL PATH: CLEARED for unprivileged drain (block 117672599)
Vault ACryptoSVault (yVault v1 fork, 0.5.17) -> ControllerV2 0xd95b9c08 (std Yearn ctrl) ->
  Strategy 0x97add6f9 proxy -> impl 0xa6399786 StrategyACryptoSVenusLeverageUGV4b (0.6.12).
- Strategy = SINGLE-ASSET recursive fold (supply ETH, borrow ETH, resupply). balanceOf() self-referential in ETH via Venus exchangeRateStored/borrowBalanceStored. NO cross-asset oracle. Not cheaply manipulable.
- Strategy exits: withdraw(uint)=controller-only; withdraw(asset)=controller-only; withdrawAll=ctrl/strat/gov; executeTransaction=gov-only(arbitrary call, centralization); harvest=public+EOA-gated, only routes XVS rewards (amountOutMin=0 -> MEV/sandwich on small XVS, OUT OF SCOPE).
- ControllerV2 exits: withdraw=vault-only; earn=public but non-draining; inCaseTokensGetStuck/yearn/withdrawAll=strat/gov.
=> No unprivileged fund-moving path. T-1 (balanceOf manip) downgraded: single-asset fold.
Vault governance=0xfd6e996c8960d521e3d2624cc4c6648cfa1217b7 (= controller.governance). Central authority.

## ACLM (gen2 Uniswap-V3 manager) — findings so far
Vault 0xb8a203 (ETH/WBNB-500) beacon proxy -> beacon 0x2b217f38 -> impl 0x4ec70c (UNVERIFIED, 24KB, sol0.8.19).
Recovered via evmole selectors + sevm(poor) + constant extraction + fork simulation.
Hardcoded: gen2 controller 0xb48091, WBNB, UniV3 NonfungiblePositionManager 0x7b8a01b3, oracle proxy 0x866e00->impl 0x3195f1b7 (UNVERIFIED), merkle Distributor 0x3ef3d8ba (verified).
Interfaces (from real txs + fork):
  WITHDRAW = ae0a4eb8(uint256 shares, bool, uint256[] minAmountsOut)  [confirmed from real tx 0x6c8f6e]
  DEPOSIT  = fa80327e(uint256[] amounts, uint256 minShares) payable   [panics 0x11 w/ my args - ABI TBD]
  harvest  = 4641257d() ; deposit(uint256) b6b55f25 reverts 989cd2da (disabled/guarded)
  getPriceUsd 76a813ae (spot, display), balance() b69ef8a8, pps 77c7b8fc
KEY RESULT (fork @117672599): balance() and pps are INVARIANT under +/-30% pool slot0 manipulation.
  => share accounting is LIQUIDITY-based, NOT spot-priced. Primary LP-manip attack BLOCKED.
  getPriceUsd/Underlying ARE spot-based but appear display-only (not in share math).
TODO: confirm deposit share math also price-independent (need real deposit tx ABI).

## PHASE 8 RESULTS (fork @117672599, pyrevm, block env FIXED: num=117672599 ts=1787513569)
IMPORTANT: pyrevm defaults block.number=0/ts=1 -> time-based code underflows Panic(0x11). Must set_block_env.
ACLM (0xb8a203 ETH/WBNB uni-v3):
 - balance()/pps INVARIANT under +/-30% pool slot0 manip => share value LIQUIDITY-based, spot-independent. [CONFIRMED]
 - Rebalance path: checkUpkeep REVERTS Error('VLT') on ANY spot!=TWAP deviation (>~0.5%). Deviation guard blocks
   manipulation-triggered rebalance (atomic flashloan attack). performUpkeep unreachable under manip. [CONFIRMED]
 - withdraw=ae0a4eb8(shares,bool,minAmounts[]) redeems pro-rata liquidity (fair). deposit(uint256) reverts 989cd2da (guard).
 - Real deposit rare; fa80327e/deposit(uint256[]) ABI not fully exercised. deposit shares common guarded internal w/ checkUpkeep.
 => ACLM price-manipulation attack surface: BLOCKED (liquidity accounting + VLT guard). Residual: deposit exact ABI unproven.
ACS token 0x8888 = LayerZero OFT, upgradeable. mint(address,uint256) GATED '!governance' (controller 0xb48091). A-3 CLOSED.
Merkl Distributor 0x3ef3d8ba ($44k USDT) = standard Angle Merkl template. Cleared.
Channel strategy 0x3ce44 ($270k) = same gated pattern as Venus leverage. Cleared.
V4 vs V4b diff: only setWithdrawalFee auth (strategist->gov). Minor privilege, not unprivileged.

## Q-1 RESOLVED (fork-proven)
ACLM deposit = fa80327e(uint256[] amounts, uint256 minShares) PAYABLE. amounts=[amt0, MAX], msg.value=BNB for token1(WBNB).
 - BASELINE deposit(1 ETH + 20 BNB) -> 40.935 shares minted (works).
 - Under spot manip (+/-300t..2000t): deposit REVERTS Error('VLT'). Same deviation guard as checkUpkeep.
=> ACLM deposit/withdraw/rebalance ALL VLT-guarded + liquidity-based accounting. Atomic price-manip BLOCKED. ACLM fully cleared for unprivileged manipulation.
Seed deposit tx: 0x16a93d913356484221f11af03ac464f721e12b1ecb2f1dc3f403519df04bf606 (block 27846275, val 3 BNB).
