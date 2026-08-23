# Theories (attacker robbery hypotheses)
T-1: Leveraged Venus strategy balanceOf() manipulable via exchange-rate / donation -> vault share price manipulation -> deposit/withdraw arb. (crown-jewel path)
T-2: yVault first-depositor / share inflation on any EMPTY active vault (many deprecated at ~0). Check for empty active vaults on-chain.
T-3: ACLM V3 managers (new bespoke code) mint/withdraw accounting vs actual V3 position value.
T-4: Permissionless earn()/harvest()/rebalance() reachable to move funds or trigger bad swaps.

## Updates
T-1 DOWNGRADED: crown-jewel strategy is single-asset fold; balanceOf not cheaply oracle-manipulable. Venus exchangeRate donation attack expensive vs large vETH market. Keep as low-pri.
T-5 (NEW, HIGH): ACLM V3 managers - concentrated liquidity share accounting. Mint/withdraw vs real position value; current-tick price manipulation to mint cheap/withdraw rich; getPrice from pool.slot0 (spot) vs TWAP. <-- PRIORITY
T-6 (NEW): StableSwap AMM - historical Feb2021 flashloan exploit. Is fix in deployed bytecode? get_virtual_price / add_liquidity imbalance.

## Updates 2
T-5 (ACLM spot manip) LARGELY KILLED: balance()/pps invariant under pool price manip on fork. Liquidity-based accounting.
  Residual: confirm DEPOSIT doesn't use spot getPriceUsd for share mint. (find deposit tx)
T-6 (StableSwap) LOW: pools hold ~$30k total, ACS4 exploit pools all $0/dead.
