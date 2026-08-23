# Exits (every path value can leave a value-holding contract)
(to be filled per contract)
Vault (ACryptoSVault): withdraw() -> user; earn() -> controller; harvest(reserve,amt) -> controller (controller-only).
Controller: withdraw()->vault; earn()->strategy; + admin sweeps (TBD).
Strategy: withdraw->controller; harvest; + admin (TBD) <-- audit.
