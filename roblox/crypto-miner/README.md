# Crypto Mining Tycoon (Roblox)

Mine GRAM / SOL / BTC with rigs on your own plot, sell coins on a live exchange,
open cases (with in-game cash or Robux), rebirth for permanent multipliers.

- `src/` — Luau sources (map is built from code at runtime)
- `build.py` — builds `CryptoMiner.rbxlx`
- `publish.sh` — builds and publishes through Roblox Open Cloud

## Monetization setup
Create game passes and developer products in Creator Hub
(Monetization → Passes / Developer Products), then paste their IDs into
`src/ReplicatedStorage/Config.lua` (`Config.GamePasses`, `Config.Products`)
and republish. Items with ID 0 show "Coming soon".

Case odds are shown in-game, and Robux cases are hidden for players where
`PolicyService` reports paid random items as restricted.
