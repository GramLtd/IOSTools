-- Crypto Mining Tycoon: server
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local DataStoreService = game:GetService("DataStoreService")
local MarketplaceService = game:GetService("MarketplaceService")
local PolicyService = game:GetService("PolicyService")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage:WaitForChild("Config"))
local World = require(script.Parent:WaitForChild("World"))

local store = DataStoreService:GetDataStore(Config.SaveKey)

-- Remotes ---------------------------------------------------------------
local remotes = Instance.new("Folder")
remotes.Name = "Remotes"
remotes.Parent = ReplicatedStorage

local function remote(class, name)
	local r = Instance.new(class)
	r.Name = name
	r.Parent = remotes
	return r
end

local ActionFn   = remote("RemoteFunction", "Action")
local StateEv    = remote("RemoteEvent", "State")
local MarketEv   = remote("RemoteEvent", "Market")
local CaseEv     = remote("RemoteEvent", "CaseResult")
local NotifyEv   = remote("RemoteEvent", "Notify")

-- World -------------------------------------------------------------------
local plots = World.Build()

-- Market ------------------------------------------------------------------
local market = {}
for _, c in ipairs(Config.Coins) do
	market[c.id] = { factor = 1, price = c.base, change = 0 }
end

local function marketSnapshot()
	local t = {}
	for id, m in pairs(market) do
		t[id] = { price = m.price, change = m.change }
	end
	return t
end

task.spawn(function()
	local rng = Random.new()
	while true do
		task.wait(Config.MarketTick)
		for _, c in ipairs(Config.Coins) do
			local m = market[c.id]
			local old = m.price
			-- random walk pulled back toward 1.0
			local drift = (1 - m.factor) * 0.1
			m.factor = math.clamp(m.factor * (1 + rng:NextNumber(-c.vol, c.vol) + drift), 0.4, 2.5)
			m.price = c.base * m.factor
			m.change = (m.price - old) / old * 100
		end
		MarketEv:FireAllClients(marketSnapshot())
		World.UpdateTicker(marketSnapshot())
	end
end)

-- Player data -------------------------------------------------------------
local sessions = {} -- [player] = { data, passes, plot, restricted, loaded }

local function defaultData()
	local coins = {}
	for _, c in ipairs(Config.Coins) do coins[c.id] = 0 end
	return {
		Cash = Config.StartCash,
		Coins = coins,
		Rigs = {},          -- [rigId] = count
		Rebirths = 0,
		BoostUntil = 0,
		Receipts = {},      -- processed purchase ids
		TotalEarned = 0,
	}
end

local function reconcile(data)
	local def = defaultData()
	for k, v in pairs(def) do
		if data[k] == nil then data[k] = v end
	end
	for id in pairs(def.Coins) do
		data.Coins[id] = data.Coins[id] or 0
	end
	return data
end

local function hasPass(s, key)
	return s.passes[key] == true
end

local function slotCount(s)
	return Config.BaseSlots + s.data.Rebirths * Config.SlotsPerRebirth + (hasPass(s, "Slots") and 10 or 0)
end

local function multiplier(s)
	local m = Config.RebirthMultiplier(s.data.Rebirths)
	if hasPass(s, "x2Mining") then m *= 2 end
	if hasPass(s, "VIP") then m *= 1.5 end
	if os.time() < s.data.BoostUntil then m *= 3 end
	return m
end

local function rigValue(rig)
	return rig.rate * Config.GetCoin(rig.coin).base
end

-- best rigs first, limited by slots
local function activeRigs(s)
	local list = {}
	for id, count in pairs(s.data.Rigs) do
		local rig = Config.GetRig(id)
		if rig then
			for _ = 1, count do table.insert(list, rig) end
		end
	end
	table.sort(list, function(a, b) return rigValue(a) > rigValue(b) end)
	local active = {}
	for i = 1, math.min(#list, slotCount(s)) do active[i] = list[i] end
	return active, #list
end

local function rates(s)
	local r = {}
	for _, c in ipairs(Config.Coins) do r[c.id] = 0 end
	local mult = multiplier(s)
	local active = activeRigs(s)
	for _, rig in ipairs(active) do
		r[rig.coin] += rig.rate * mult
	end
	return r
end

local function pushState(player)
	local s = sessions[player]
	if not s or not s.loaded then return end
	local active, total = activeRigs(s)
	StateEv:FireClient(player, {
		Cash = s.data.Cash,
		Coins = s.data.Coins,
		Rigs = s.data.Rigs,
		Rebirths = s.data.Rebirths,
		RebirthCost = Config.RebirthCost(s.data.Rebirths),
		Multiplier = multiplier(s),
		BoostLeft = math.max(0, s.data.BoostUntil - os.time()),
		Rates = rates(s),
		Slots = slotCount(s),
		ActiveCount = #active,
		TotalRigs = total,
		Passes = s.passes,
		Restricted = s.restricted,
	})
	local ls = player:FindFirstChild("leaderstats")
	if ls then
		ls.Cash.Value = math.floor(s.data.Cash)
		ls.Rebirths.Value = s.data.Rebirths
	end
end

local function refreshPlot(player)
	local s = sessions[player]
	if s and s.plot then
		World.ShowRigs(s.plot, (activeRigs(s)))
	end
end

local function save(player)
	local s = sessions[player]
	if not s or not s.loaded then return end
	local ok, err = pcall(function()
		store:UpdateAsync("p_" .. player.UserId, function()
			return s.data
		end)
	end)
	if not ok then warn("Save failed for", player.Name, err) end
end

local function notify(player, text, color)
	NotifyEv:FireClient(player, text, color)
end

-- Cases -------------------------------------------------------------------
local rng = Random.new()

local function rollCase(s, case)
	local odds = Config.CaseOdds(case, hasPass(s, "Lucky"))
	local roll = rng:NextNumber(0, 100)
	local acc = 0
	for _, o in ipairs(odds) do
		acc += o.pct
		if roll <= acc then return o.rig end
	end
	return odds[#odds].rig
end

local function openCase(player, case)
	local s = sessions[player]
	local rigId = rollCase(s, case)
	s.data.Rigs[rigId] = (s.data.Rigs[rigId] or 0) + 1
	CaseEv:FireClient(player, case.id, rigId)
	local rig = Config.GetRig(rigId)
	if rig.rarity == "Legendary" or rig.rarity == "Mythic" then
		for _, p in ipairs(Players:GetPlayers()) do
			notify(p, player.DisplayName .. " got " .. rig.name .. " (" .. rig.rarity .. ")!", Config.RarityColors[rig.rarity])
		end
	end
	refreshPlot(player)
	pushState(player)
end

-- Actions -------------------------------------------------------------------
local function sellAll(s)
	local earned = 0
	for id, amount in pairs(s.data.Coins) do
		if amount > 0 and market[id] then
			earned += amount * market[id].price
			s.data.Coins[id] = 0
		end
	end
	s.data.Cash += earned
	s.data.TotalEarned += earned
	return earned
end

local actions = {}

function actions.BuyRig(player, s, rigId)
	local rig = Config.GetRig(rigId)
	if not rig or not rig.shop then return false, "Unknown rig" end
	if s.data.Cash < rig.price then return false, "Not enough cash" end
	s.data.Cash -= rig.price
	s.data.Rigs[rigId] = (s.data.Rigs[rigId] or 0) + 1
	refreshPlot(player)
	return true, "Bought " .. rig.name
end

function actions.Sell(player, s, coinId)
	if coinId and market[coinId] then
		local amount = s.data.Coins[coinId]
		local earned = amount * market[coinId].price
		s.data.Coins[coinId] = 0
		s.data.Cash += earned
		s.data.TotalEarned += earned
		return true, "Sold for $" .. Config.Format(earned)
	end
	return true, "Sold for $" .. Config.Format(sellAll(s))
end

function actions.OpenCase(player, s, caseId)
	local case = Config.GetCase(caseId)
	if not case or not case.price then return false, "Unknown case" end
	if s.data.Cash < case.price then return false, "Not enough cash" end
	s.data.Cash -= case.price
	openCase(player, case)
	return true
end

function actions.Rebirth(player, s)
	local cost = Config.RebirthCost(s.data.Rebirths)
	if s.data.Cash < cost then return false, "Need $" .. Config.Format(cost) end
	s.data.Rebirths += 1
	s.data.Cash = Config.StartCash
	for id in pairs(s.data.Coins) do s.data.Coins[id] = 0 end
	-- shop rigs are reset, case rigs stay
	for id in pairs(s.data.Rigs) do
		local rig = Config.GetRig(id)
		if not rig or rig.shop then s.data.Rigs[id] = nil end
	end
	refreshPlot(player)
	for _, p in ipairs(Players:GetPlayers()) do
		notify(p, player.DisplayName .. " reached Rebirth " .. s.data.Rebirths .. "!", Color3.fromRGB(255, 220, 80))
	end
	return true, "Rebirth! Multiplier x" .. Config.RebirthMultiplier(s.data.Rebirths)
end

ActionFn.OnServerInvoke = function(player, action, arg)
	local s = sessions[player]
	if not s or not s.loaded then return false, "Loading..." end
	local fn = actions[action]
	if typeof(action) ~= "string" or not fn then return false, "Bad action" end
	-- simple rate limit
	local now = os.clock()
	if now - (s.lastAction or 0) < 0.15 then return false, "Too fast" end
	s.lastAction = now
	local ok, msg = fn(player, s, arg)
	pushState(player)
	return ok, msg
end

-- Purchases -------------------------------------------------------------------
local productById, passById = {}, {}
for _, p in ipairs(Config.Products) do if p.id ~= 0 then productById[p.id] = p end end
for _, p in ipairs(Config.GamePasses) do if p.id ~= 0 then passById[p.id] = p end end

local productHandlers = {
	Cash1 = function(player, s)
		local amount = 25000 * Config.RebirthMultiplier(s.data.Rebirths)
		s.data.Cash += amount
		notify(player, "+$" .. Config.Format(amount), Color3.fromRGB(90, 220, 90))
	end,
	Cash2 = function(player, s)
		local amount = 500000 * Config.RebirthMultiplier(s.data.Rebirths)
		s.data.Cash += amount
		notify(player, "+$" .. Config.Format(amount), Color3.fromRGB(90, 220, 90))
	end,
	Boost = function(player, s)
		s.data.BoostUntil = math.max(os.time(), s.data.BoostUntil) + 15 * 60
		notify(player, "x3 Boost activated!", Color3.fromRGB(255, 200, 0))
	end,
	GramCase = function(player)
		openCase(player, Config.GetCase("gram"))
	end,
	MythicCase = function(player)
		openCase(player, Config.GetCase("mythic"))
	end,
}

MarketplaceService.ProcessReceipt = function(info)
	local player = Players:GetPlayerByUserId(info.PlayerId)
	local s = player and sessions[player]
	if not s or not s.loaded then
		return Enum.ProductPurchaseDecision.NotProcessedYet
	end
	local receipts = s.data.Receipts
	if table.find(receipts, info.PurchaseId) then
		return Enum.ProductPurchaseDecision.PurchaseGranted
	end
	local product = productById[info.ProductId]
	if not product or not productHandlers[product.key] then
		warn("Unknown product", info.ProductId)
		return Enum.ProductPurchaseDecision.NotProcessedYet
	end
	local ok, err = pcall(productHandlers[product.key], player, s)
	if not ok then
		warn("Product handler error", err)
		return Enum.ProductPurchaseDecision.NotProcessedYet
	end
	table.insert(receipts, info.PurchaseId)
	while #receipts > 50 do table.remove(receipts, 1) end
	save(player)
	pushState(player)
	return Enum.ProductPurchaseDecision.PurchaseGranted
end

MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(player, passId, purchased)
	local pass = passById[passId]
	local s = sessions[player]
	if purchased and pass and s then
		s.passes[pass.key] = true
		notify(player, pass.name .. " unlocked!", Color3.fromRGB(255, 200, 0))
		refreshPlot(player)
		pushState(player)
	end
end)

-- Join / leave -------------------------------------------------------------------
local function onPlayerAdded(player)
	local s = { data = defaultData(), passes = {}, loaded = false, restricted = true }
	sessions[player] = s

	local ls = Instance.new("Folder")
	ls.Name = "leaderstats"
	local cash = Instance.new("NumberValue")
	cash.Name = "Cash"
	cash.Parent = ls
	local reb = Instance.new("IntValue")
	reb.Name = "Rebirths"
	reb.Parent = ls
	ls.Parent = player

	-- load data (retry a few times; never save over data we failed to read)
	local data
	for attempt = 1, 3 do
		local ok, result = pcall(function()
			return store:GetAsync("p_" .. player.UserId)
		end)
		if ok then
			data = result or defaultData()
			break
		end
		warn("Load failed", attempt, result)
		task.wait(2)
	end
	if not data then
		player:Kick("Could not load your data, please rejoin.")
		return
	end
	if not player.Parent then return end
	s.data = reconcile(data)

	-- game passes
	for _, pass in ipairs(Config.GamePasses) do
		if pass.id ~= 0 then
			local ok, owns = pcall(MarketplaceService.UserOwnsGamePassAsync, MarketplaceService, player.UserId, pass.id)
			s.passes[pass.key] = ok and owns or false
		end
	end

	-- paid random items (Robux cases) are not allowed in some countries
	local ok, policy = pcall(PolicyService.GetPolicyInfoForPlayerAsync, PolicyService, player)
	s.restricted = (not ok) or policy.ArePaidRandomItemsRestricted

	-- plot
	s.plot = World.ClaimPlot(plots, player)
	s.loaded = true

	local function onCharacter(char)
		task.wait(0.2)
		if s.plot then
			char:PivotTo(s.plot.spawn.CFrame + Vector3.new(0, 4, 0))
		end
		if hasPass(s, "VIP") then
			local head = char:WaitForChild("Head", 5)
			if head then World.AddTag(head, "VIP", Color3.fromRGB(255, 215, 0)) end
		end
	end
	player.CharacterAdded:Connect(onCharacter)
	if player.Character then task.spawn(onCharacter, player.Character) end

	refreshPlot(player)
	MarketEv:FireClient(player, marketSnapshot())
	pushState(player)
end

Players.PlayerAdded:Connect(onPlayerAdded)
for _, p in ipairs(Players:GetPlayers()) do task.spawn(onPlayerAdded, p) end

Players.PlayerRemoving:Connect(function(player)
	save(player)
	local s = sessions[player]
	if s and s.plot then World.ReleasePlot(s.plot) end
	sessions[player] = nil
end)

game:BindToClose(function()
	if RunService:IsStudio() then task.wait(1) end
	local threads = {}
	for _, p in ipairs(Players:GetPlayers()) do
		table.insert(threads, task.spawn(save, p))
	end
	task.wait(3)
end)

-- Mining loop ------------------------------------------------------------------
task.spawn(function()
	local sinceSave = 0
	while true do
		task.wait(1)
		sinceSave += 1
		for player, s in pairs(sessions) do
			if s.loaded then
				local r = rates(s)
				for id, v in pairs(r) do
					s.data.Coins[id] += v
				end
				if hasPass(s, "AutoSell") then sellAll(s) end
				pushState(player)
			end
		end
		if sinceSave >= 60 then
			sinceSave = 0
			for player in pairs(sessions) do task.spawn(save, player) end
		end
	end
end)
