# Invariants (must hold or users robbed)
I-1: vault.getPricePerFullShare() cannot be inflated/deflated within one tx by an unprivileged caller.
I-2: withdraw(shares) returns <= pro-rata share of real assets; cannot extract more than deposited+yield.
I-3: strategy.balanceOf() (Venus net position) reflects real recoverable assets, not a manipulable spot value.
I-4: Only governance/authorized can move strategy funds to arbitrary destinations.
I-5: Shares minted on deposit == amount*totalSupply/pool with pool measured before transfer-in (no free shares).
