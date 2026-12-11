-- Crypto Mining Tycoon: shared configuration
-- Game pass / developer product IDs: create them in Creator Hub
-- (Monetization -> Passes / Developer Products) and paste the IDs here.
-- While an ID is 0 the item is shown as "soon" and can't be bought.

local Config = {}

Config.StartCash = 100
Config.BaseSlots = 10          -- rigs that can work at the same time
Config.SlotsPerRebirth = 2
Config.MarketTick = 8          -- seconds between price changes
Config.SaveKey = "CryptoMiner_v1"

-- In-game coins (fictional game currency, not real crypto)
Config.Coins = {
	{ id = "GRAM", name = "GRAM", base = 2,     vol = 0.06, color = Color3.fromRGB(0, 152, 234) },
	{ id = "SOL",  name = "SOL",  base = 25,    vol = 0.08, color = Color3.fromRGB(153, 69, 255) },
	{ id = "BTC",  name = "BTC",  base = 400,   vol = 0.05, color = Color3.fromRGB(247, 147, 26) },
}

-- Rigs. shop = can be bought for Cash (reset on rebirth).
-- Case rigs (shop = false) are kept after rebirth.
-- rate = coins per second.
Config.Rigs = {
	-- shop rigs
	{ id = "cpu",     name = "Old CPU",        coin = "GRAM", rate = 0.5,  price = 50,        shop = true, rarity = "Common" },
	{ id = "gtx",     name = "GTX 1060",       coin = "GRAM", rate = 2,    price = 400,       shop = true, rarity = "Common" },
	{ id = "rx",      name = "RX 580",         coin = "SOL",  rate = 0.3,  price = 2500,      shop = true, rarity = "Uncommon" },
	{ id = "rtx30",   name = "RTX 3080",       coin = "SOL",  rate = 1.2,  price = 15000,     shop = true, rarity = "Uncommon" },
	{ id = "asic1",   name = "ASIC S9",        coin = "BTC",  rate = 0.08, price = 90000,     shop = true, rarity = "Rare" },
	{ id = "rtx40",   name = "RTX 4090",       coin = "SOL",  rate = 6,    price = 400000,    shop = true, rarity = "Rare" },
	{ id = "asic2",   name = "ASIC S19 Pro",   coin = "BTC",  rate = 0.5,  price = 2500000,   shop = true, rarity = "Epic" },
	{ id = "farm",    name = "Mining Farm",    coin = "BTC",  rate = 3,    price = 20000000,  shop = true, rarity = "Epic" },
	-- case-only rigs
	{ id = "gramtap", name = "GRAM Tapper",    coin = "GRAM", rate = 15,   shop = false, rarity = "Uncommon" },
	{ id = "solflare",name = "Sol Flare",      coin = "SOL",  rate = 10,   shop = false, rarity = "Rare" },
	{ id = "golden",  name = "Golden ASIC",    coin = "BTC",  rate = 2,    shop = false, rarity = "Epic" },
	{ id = "quantum", name = "Quantum Miner",  coin = "BTC",  rate = 12,   shop = false, rarity = "Legendary" },
	{ id = "gramgod", name = "GRAM Overlord",  coin = "GRAM", rate = 2500, shop = false, rarity = "Legendary" },
	{ id = "satoshi", name = "Satoshi's Rig",  coin = "BTC",  rate = 60,   shop = false, rarity = "Mythic" },
}

Config.RarityColors = {
	Common    = Color3.fromRGB(170, 170, 170),
	Uncommon  = Color3.fromRGB(80, 200, 90),
	Rare      = Color3.fromRGB(60, 140, 255),
	Epic      = Color3.fromRGB(170, 70, 255),
	Legendary = Color3.fromRGB(255, 170, 0),
	Mythic    = Color3.fromRGB(255, 50, 90),
}

-- Cases. Weights are converted to % and shown to players (odds disclosure).
-- productKey -> case is bought with Robux (developer product).
Config.Cases = {
	{ id = "basic", name = "Basic Case", price = 1500, color = Color3.fromRGB(120, 120, 130),
	  loot = { { "gtx", 50 }, { "rx", 30 }, { "gramtap", 15 }, { "rtx30", 5 } } },
	{ id = "pro", name = "Pro Case", price = 60000, color = Color3.fromRGB(60, 140, 255),
	  loot = { { "rtx30", 40 }, { "asic1", 30 }, { "solflare", 20 }, { "golden", 9 }, { "quantum", 1 } } },
	{ id = "whale", name = "Whale Case", price = 5000000, color = Color3.fromRGB(170, 70, 255),
	  loot = { { "asic2", 45 }, { "golden", 35 }, { "quantum", 15 }, { "gramgod", 4.5 }, { "satoshi", 0.5 } } },
	{ id = "gram", name = "GRAM Case", productKey = "GramCase", color = Color3.fromRGB(0, 152, 234),
	  loot = { { "gramtap", 40 }, { "solflare", 30 }, { "golden", 20 }, { "gramgod", 8 }, { "satoshi", 2 } } },
	{ id = "mythic", name = "Mythic Case", productKey = "MythicCase", color = Color3.fromRGB(255, 50, 90),
	  loot = { { "golden", 40 }, { "quantum", 35 }, { "gramgod", 17 }, { "satoshi", 8 } } },
}

-- Game passes (one-time Robux purchase)
Config.GamePasses = {
	{ key = "x2Mining", name = "x2 Mining",    desc = "All rigs mine twice as fast",   price = 299, id = 0 },
	{ key = "AutoSell", name = "Auto Sell",    desc = "Coins are sold automatically",  price = 149, id = 0 },
	{ key = "VIP",      name = "VIP",          desc = "+50% income, VIP tag",          price = 399, id = 0 },
	{ key = "Slots",    name = "+10 Rig Slots",desc = "10 more working rigs",          price = 199, id = 0 },
	{ key = "Lucky",    name = "Lucky Miner",  desc = "Better case odds (rare x2)",    price = 249, id = 0 },
}

-- Developer products (can be bought many times)
Config.Products = {
	{ key = "Cash1",      name = "Cash Pack S",    desc = "+$25K (scales with rebirths)",  price = 49,  id = 0 },
	{ key = "Cash2",      name = "Cash Pack L",    desc = "+$500K (scales with rebirths)", price = 199, id = 0 },
	{ key = "Boost",      name = "x3 Boost 15 min",desc = "Triple mining for 15 minutes",  price = 99,  id = 0 },
	{ key = "GramCase",   name = "GRAM Case",      desc = "Open a GRAM Case",              price = 79,  id = 0 },
	{ key = "MythicCase", name = "Mythic Case",    desc = "Open a Mythic Case",            price = 249, id = 0 },
}

function Config.GetRig(id)
	for _, r in ipairs(Config.Rigs) do
		if r.id == id then return r end
	end
end

function Config.GetCase(id)
	for _, c in ipairs(Config.Cases) do
		if c.id == id then return c end
	end
end

function Config.GetCoin(id)
	for _, c in ipairs(Config.Coins) do
		if c.id == id then return c end
	end
end

function Config.RebirthCost(rebirths)
	return math.floor(1000000 * (rebirths + 1) ^ 1.6)
end

function Config.RebirthMultiplier(rebirths)
	return 1 + rebirths * 0.5
end

-- Odds in percent, optionally with the Lucky pass (rarer items x2 weight)
function Config.CaseOdds(case, lucky)
	local weights, total = {}, 0
	for i, entry in ipairs(case.loot) do
		local w = entry[2]
		if lucky and i > 2 then w = w * 2 end
		weights[i] = w
		total += w
	end
	local odds = {}
	for i, entry in ipairs(case.loot) do
		odds[i] = { rig = entry[1], pct = weights[i] / total * 100 }
	end
	return odds
end

function Config.Format(n)
	n = tonumber(n) or 0
	local suffixes = { "", "K", "M", "B", "T", "Qa", "Qi" }
	local i = 1
	local neg = n < 0
	n = math.abs(n)
	while n >= 1000 and i < #suffixes do
		n /= 1000
		i += 1
	end
	local s
	if i == 1 then
		s = n < 10 and string.format("%.2f", n) or string.format("%d", math.floor(n))
	else
		s = string.format("%.2f", n):gsub("%.?0+$", "") .. suffixes[i]
	end
	return (neg and "-" or "") .. s
end

return Config
