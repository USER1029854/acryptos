# ACryptoS — Defensive Security Audit — Findings

**Target:** DefiLlama `acryptos` (protocol id 208) — https://defillama.com/protocol/acryptos
**Scope of question:** how an *unprivileged* attacker takes value or control they are not entitled to.
**Primary chain audited:** BNB Smart Chain (chain 56), which holds ~89% of TVL. Cross-chain notes below.
**Pinned blocks:** BSC `117672599`, Ethereum `25819973`, Arbitrum `497648316`, Base `50362119`.
**Live TVL (unrekt registry, crown-jewel cross-checked on-chain):** all ≈ **$10.56M**; BSC $9.43M, Arbitrum $874k, Avalanche $116k, Base $114k.
**Engagement date:** 2026-08-23. Evidence: `audit/` (sources, decompilations, fork scripts, logs, `manifest.json`, `commands.sh`).

---

## VERDICT (read the Open Questions first)

**No unprivileged CRITICAL or HIGH vulnerability was found in the audited scope.** Every path by which value can leave a value‑holding contract that I reached is gated to `controller` / `governance` / `strategist`, or is economically fair and not manipulable by an unprivileged caller. This is a mature Yearn‑derived aggregator whose bespoke new component (the "ACLM" Uniswap‑V3 manager) uses **liquidity‑based, spot‑independent share accounting** plus a **price‑deviation guard**, both of which I confirmed on a mainnet fork.

**Dollar amount at risk from a proven unprivileged critical: $0.** The findings below are LOW / informational or are privileged‑actor / out‑of‑scope items. A clean on‑chain result here does **not** mean the whole system is sound — see Open Questions and "What I could not fully verify."

Confidence: **High** for the crown‑jewel Venus path and the ACLM price‑manipulation surface (source read + fork PoC). **Medium** for the parts that are unverified on‑chain and were cleared behaviorally/by shared‑bytecode rather than by line‑by‑line source (gen2 beacon impls, oracle/quoter internals, non‑BSC deployments).

---

## OPEN QUESTIONS (ranked by cost if they go the wrong way)

*(Q‑1, the ACLM dual‑token deposit, was the highest‑cost open question at first draft. It is now **RESOLVED** — see the RESOLVED note below. The remaining residuals are Q‑2..Q‑4.)*

**Q‑2 — LayerZero OFT trusted‑remote configuration for the ACS token.**
The ACS governance token `0x8888…` is an upgradeable **LayerZero OFT**; its impl `0x02d444…` is unverified. Direct `mint(address,uint256)` is gated (`!governance`) and forged `lzReceive` from an EOA reverts `Error('!LZ')` (endpoint‑gated) — so on‑chain forgery is blocked. What I did **not** verify is that `trustedRemoteLookup` points only at legitimate ACS peers on every configured chain. *Cost if wrong:* a mis‑set trusted remote would let a message from an attacker‑controlled address on a peer chain mint ACS (value bounded by ACS mcap ≈ $243k plus $195k of ACS/ACSI staked in vaults, not the main vault TVL). *What settles it:* read `trustedRemoteLookup` for each configured `srcChainId` and confirm each equals the known ACS deployment there.

**Q‑3 — Unverified oracle `0x3195f1b7` and quoter `0x842546aa` internals.**
Both are unverified and used by the ACLM (`getPriceUsd` display/valuation; the quoter for V3 deposit amount math). I established behaviorally that share value does not depend on `getPriceUsd` and the base deposit formula is fair, so a wrong price here does **not** move share accounting. *Cost if wrong:* if a future/other ACLM code path did consume `getPriceUsd` for a value decision, its spot‑based nature would matter. *What settles it:* verified source or a decompiled read of `getPriceUsd` and the deposit's use of the quoter's return.

**Q‑4 — Non‑BSC deployments and non‑uni‑v3 ACLM adapters.**
ACLM is unverified on Arbitrum/Base too (different builds). The pancake‑v3 (`0x89952a…`), biswap‑v3 (`0x26f4e9…`) and other gen2 impls (channel/apelending/dforce/annex) share the gen2 base but have DEX‑specific adapters I did not individually fork‑test. *Cost if wrong:* a per‑adapter accounting bug on one deployment (weakest‑deployment‑governs). *What settles it:* repeat the fork invariants (share‑value spot‑independence, `VLT` guard, fair base deposit) per impl and per chain.

### RESOLVED — Q‑1, ACLM dual‑token deposit (was highest‑cost open question)
The real deposit selector is **`fa80327e(uint256[] amounts, uint256 minShares)` (payable)** — recovered from the vault's seed deposit tx `0x16a93d91…` (block 27846275: `amounts=[1.71e18 ETH, MAX]`, `msg.value=3 BNB`, i.e. `amounts[1]=MAX` means "wrap the sent native BNB for the WBNB side"). Replayed on the fork at the pinned block:
- **Baseline** `deposit(1 ETH + 20 BNB)` → mints **40.935 shares** (works).
- **Under spot manipulation** (slot0 pushed +300 / +2000 / −2000 ticks) → **reverts `Error('VLT')` every time.**
So the deposit path carries the **same spot‑vs‑TWAP deviation guard** as `checkUpkeep`/`performUpkeep`, on top of liquidity‑based (spot‑independent) share value. An unprivileged caller **cannot** mint shares while the pool is manipulated, closing the deposit‑side of the manipulation attack. **The ACLM price‑manipulation surface is fully closed by PoC** (deposit + withdraw + rebalance all guarded).

---

## FINDINGS

### F‑1 (LOW / informational) — First‑depositor share‑inflation in the legacy `ACryptoSVault` (yVault‑v1) template
**Where:** `ACryptoSVault.sol` (Solidity 0.5.17), `deposit()`:
```
if (totalSupply() == 0) { shares = _amount; }
else { shares = (_amount.mul(totalSupply())).div(_pool); }   // _pool = balance() before transfer
```
with `balance() = token.balanceOf(vault) + controller.balanceOf(token)`.
**Invariant broken:** "a later depositor receives shares proportional to their deposit." When a gen1 vault is empty, an attacker who is the first depositor (1 wei → 1 share) can donate `token` directly to the vault to inflate `balance()`, so a subsequent victim's `shares = V·1/X` rounds to 0 while their funds are absorbed; the attacker's single share then redeems the pooled total.
**Why it is only LOW here / gate result:** this steals a *future* victim's deposit, not funds present now — it fails the "live" limb of the reachability gate for a critical. On‑chain the empty active vaults I checked (BUSD/DAI‑valas, TUSD‑venus with `totalSupply==0`) are **gen2** vaults (controller `0xb48091…`) whose `balance()` reads the strategy position, **not** idle balance, so the donation trick does not inflate them and gen2 also enforces `minShares`. The vulnerable template is the *legacy* gen1 one; I did not find an empty **gen1** vault that a UI still directs deposits to. **Value at risk today: ~$0** (no live victim flow into an empty gen1 vault).
**Minimal fix:** seed each vault with a dead first deposit, or mint virtual shares / require a minimum first deposit (OZ ERC4626 "virtual shares" pattern).
**Falsifier:** an empty (`totalSupply==0`) gen1 `ACryptoSVault` still listed as active with an active deposit route.

### F‑2 (informational, privileged) — `StrategyACryptoSVenusLeverageUGV4` lets `strategist` set `withdrawalFee` uncapped
**Where:** `StrategyACryptoSVenusLeverageUGV4` (used by the USDT‑venus vault, ~$38k) line 1101: `require(msg.sender == strategist || msg.sender == governance)`. The later **V4b** (the $5.47M crown‑jewel strategy) tightened the same setter to `governance`‑only. `withdrawalFee` is applied as `_amount·withdrawalFee/FEE_DENOMINATOR` with no on‑chain cap.
**Why not in scope as an unprivileged finding:** the actor is a privileged `strategist`; a high fee is "a privileged party misusing powers they legitimately hold." Reported as a drift/hardening note (a fix landed in one sibling and not the other — classic "same thing done twice"). **Value at risk from an *unprivileged* caller: $0.**
**Fix:** back‑port the V4b `governance`‑only gate (and a `< FEE_DENOMINATOR` cap) to V4.

### F‑3 (out of scope — MEV) — `harvest()` swaps XVS→want with `amountOutMin = 0`
**Where:** Venus/Channel leverage strategies, `harvest()` → `IUniswapRouter.swapExactTokensForTokens(_xvs, 0, path, …)`. `harvest()` is public but `require(msg.sender == tx.origin)`.
**Why out of scope:** this is sandwich/MEV on the small periodic XVS reward swap, "generalised MEV against honest users," and touches yield not principal. **Not an attacker‑positive path against user funds.** Noted for the team; a slippage bound would remove the value leak.

---

## GATE FAILURES (one line each — investigated, not findings)
- Upgrade authority over beacons/proxies and `executeTransaction(target,…)` on strategies → **privileged** (`governance`, "behind timelock and/or multisig" per code comment); not unprivileged.
- `earn()` (Controller/gen1 vault) is permissionless but only moves idle controller balance *into* the strategy (non‑draining).
- StableSwap AMM (site of the Feb‑2021 flash‑loan incident) → target pools (`ACS4UST/QUSD/IRON`) now hold $0; total StableSwap value ≈ $30k → fails "live value" for a critical.
- ACS `mint(address,uint256)` → `!governance`; ACS `lzReceive` → `!LZ` (endpoint‑gated); not unprivileged.
- Re‑initialization of gen2 beacon impls directly → impls hold no funds and grant no authority to their own storage (beacon proxies use their own storage); griefing at most, not value extraction.

## DORMANT‑PATH REGISTER (contingent on an admin action; analysed, not live)
- **D‑1:** Governance can drain any strategy via `executeTransaction` or a beacon/strategy upgrade. Who: `governance` (gen1 ControllerV2 governance `0xfd6e996c…`; gen2 `AccessControlEnumerable` DEFAULT_ADMIN on controller `0xb48091…`). Speed: immediate unless a timelock sits in front (not verified on‑chain). Reopens: any compromise of that key. This is the dominant *centralization* risk and the true custodian of the ~$10.5M.
- **D‑2:** `strategist` can set fees / borrow limits / the XVS→want swap router (`setUniswapRouter`) on strategies. A malicious router would redirect harvested rewards. Privileged, contingent.

---

## COVERAGE (why "clean" is credible for the audited scope)
- **Set enumerated, not sampled:** 283 BSC assets reconstructed from the team's own registry (`api.unrekt.net/api/v2/acryptos-asset`), ranked by TVL (`audit/evidence/bsc_assets_ranked.tsv`); top 30 grouped by runtime‑code hash into template families (`audit/evidence/vault_grouping.json`).
- **Crown jewel ($5.47M, 2198.95 ETH):** `ACryptoSVault` (yVault‑v1) → `ControllerV2 0xd95b9c08` → `StrategyACryptoSVenusLeverageUGV4b` (Venus recursive single‑asset fold). Every exit gated (withdraw = controller‑only; withdrawAll = ctrl/strat/gov; executeTransaction = gov). `balanceOf()` is single‑asset via Venus `exchangeRateStored`/`borrowBalanceStored` — no cross‑asset oracle to manipulate. Source‑read end‑to‑end.
- **Leverage family (Venus V4/V4b ×7, Channel V6, Cake V3, …):** structurally identical gated pattern; cleared by pattern + spot‑check.
- **ACLM (Uniswap‑V3 manager, ~$0.7M BSC + $0.87M ARB):** fork‑proven — share value spot‑independent; `VLT` deviation guard on the rebalance/upkeep path; withdraw redeems pro‑rata liquidity; base deposit fair. `performUpkeep` (fee‑minting rebalance) unreachable while the pool is manipulated.
- **gen2 Venus vault (~$0.6M active):** `deposit(uint256)` fork‑proven fair (`1000 XRP → 972.6292 shares == 1000·ts/balance`).
- **Merkl Distributor ($44k USDT):** standard audited Angle Merkl template (dispute + `_verifyProof` + governor‑gated recovery).
- **ACS OFT:** mint governance‑gated; cross‑chain mint endpoint‑gated.
- **Fork PoC harness:** pyrevm forking BSC at the pinned block + solc 0.8.19; block env corrected (pyrevm defaults `number=0/timestamp=1`, which produces spurious `Panic(0x11)` in time‑dependent code — a harness pitfall documented in `audit/CARRY_FORWARD.md`).

## WHAT I COULD NOT FULLY VERIFY / ASSUMPTIONS
- The four gen2 impls (uni‑v3, pancake‑v3, biswap‑v3, venus) and the oracle/quoter are **unverified on‑chain**; conclusions about them rest on decompilation (evmole selectors + sevm, poor CFG) + constant extraction + **fork behavior**, not source. Byte‑absence of a value (e.g. the `0x989cd2da` selector) is not proof of its absence — behavior was used as the arbiter.
- Non‑BSC deployments were only spot‑checked (ACLM unverified there; same beacon/impl pattern).
- Off‑chain dependencies the system's *display/automation* relies on: the unrekt/acryptos indexer API (TVL only; `misrepresentedTokens=true`), the Chainlink‑automation keeper that calls `performUpkeep` (guarded by `VLT`), and LayerZero relayers/oracle for ACS cross‑chain. None of these controls custody of the main vault TVL, which is on‑chain and gated as above.

---

## ARGUING THE OTHER SIDE (best unprivileged attack I could construct, and where it dies)
Attack: flash‑loan capital → push the ACLM pool price so the vault's ETH/WBNB position looks mis‑valued → deposit cheaply / trigger a rebalance / withdraw richly, atomically.
- Step "revalue the position by moving spot" → **dies**: `balance()`/`pps` are invariant under ±30% spot moves (liquidity units, fork‑proven).
- Step "force a rebalance at the manipulated price via `performUpkeep`" → **dies**: `checkUpkeep` reverts `Error('VLT')` at even ~0.5% spot‑vs‑reference deviation (fork‑proven).
- Step "mint cheap shares via deposit at the manipulated price" → **dies**: the real deposit `fa80327e(...)` reverts `Error('VLT')` under spot manipulation and otherwise mints liquidity‑fair shares (both fork‑proven).
Every step of the strongest atomic attack dies against a fork‑proven guard. The manipulation story is fully closed by PoC; what remains open (Q‑2..Q‑4) is *unverified code and configuration I read behaviorally rather than from source*, not a constructed attack that nearly worked.
A multi‑block manipulation could in principle drag a short‑window TWAP, but holding a distorted pool across the TWAP window is capital‑at‑risk‑across‑blocks and fails the "cheap/flash‑loanable" limb of the reachability gate.
