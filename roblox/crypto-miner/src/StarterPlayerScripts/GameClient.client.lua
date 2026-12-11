-- Crypto Mining Tycoon: client UI (built from code, phone friendly)
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local MarketplaceService = game:GetService("MarketplaceService")
local TweenService = game:GetService("TweenService")

local player = Players.LocalPlayer
local Config = require(ReplicatedStorage:WaitForChild("Config"))
local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local ActionFn = Remotes:WaitForChild("Action")

local F = Config.Format
local state = nil
local market = {}

-- helpers ---------------------------------------------------------------
local function new(class, props, children)
	local o = Instance.new(class)
	for k, v in pairs(props or {}) do
		if k ~= "Parent" then o[k] = v end
	end
	for _, c in ipairs(children or {}) do c.Parent = o end
	if props and props.Parent then o.Parent = props.Parent end
	return o
end

local function corner(r) return new("UICorner", { CornerRadius = UDim.new(0, r or 10) }) end
local function stroke(c, t) return new("UIStroke", { Color = c or Color3.fromRGB(60, 60, 80), Thickness = t or 2 }) end
local function pad(p) return new("UIPadding", { PaddingLeft = UDim.new(0, p), PaddingRight = UDim.new(0, p), PaddingTop = UDim.new(0, p), PaddingBottom = UDim.new(0, p) }) end

local DARK = Color3.fromRGB(22, 24, 32)
local PANEL = Color3.fromRGB(32, 35, 46)
local ACCENT = Color3.fromRGB(0, 152, 234)
local GREEN = Color3.fromRGB(60, 200, 90)
local RED = Color3.fromRGB(230, 70, 70)

local function label(props)
	props.BackgroundTransparency = props.BackgroundTransparency or 1
	props.Font = props.Font or Enum.Font.GothamBold
	props.TextColor3 = props.TextColor3 or Color3.new(1, 1, 1)
	props.TextScaled = props.TextScaled ~= false
	local maxText = props.MaxText or 28
	props.MaxText = nil
	return new("TextLabel", props, { new("UITextSizeConstraint", { MaxTextSize = maxText }) })
end

local function button(props, onClick)
	props.BackgroundColor3 = props.BackgroundColor3 or ACCENT
	props.Font = props.Font or Enum.Font.GothamBlack
	props.TextColor3 = props.TextColor3 or Color3.new(1, 1, 1)
	props.TextScaled = true
	props.AutoButtonColor = true
	local maxText = props.MaxText or 24
	props.MaxText = nil
	local b = new("TextButton", props, { corner(8), new("UITextSizeConstraint", { MaxTextSize = maxText }), pad(4) })
	b.Activated:Connect(onClick)
	return b
end

-- root ----------------------------------------------------------------------
local gui = new("ScreenGui", { Name = "MinerUI", ResetOnSpawn = false, IgnoreGuiInset = false,
	ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = player:WaitForChild("PlayerGui") })

-- toasts
local toastHolder = new("Frame", { Size = UDim2.new(0.6, 0, 0.3, 0), Position = UDim2.new(0.2, 0, 0.2, 0),
	BackgroundTransparency = 1, Parent = gui }, {
	new("UIListLayout", { VerticalAlignment = Enum.VerticalAlignment.Top, HorizontalAlignment = Enum.HorizontalAlignment.Center, Padding = UDim.new(0, 4) }),
})
local function toast(text, color)
	local t = label({ Text = text, Size = UDim2.new(1, 0, 0, 34), BackgroundTransparency = 0.2,
		BackgroundColor3 = DARK, TextColor3 = color or Color3.new(1, 1, 1), Parent = toastHolder, MaxText = 22 })
	corner(8).Parent = t
	task.delay(3, function()
		TweenService:Create(t, TweenInfo.new(0.4), { TextTransparency = 1, BackgroundTransparency = 1 }):Play()
		task.wait(0.4)
		t:Destroy()
	end)
end

-- top HUD -------------------------------------------------------------------
local top = new("Frame", { Size = UDim2.new(1, -20, 0, 92), Position = UDim2.new(0, 10, 0, 6),
	BackgroundTransparency = 1, Parent = gui })
new("UISizeConstraint", { MaxSize = Vector2.new(700, 92), Parent = top })
top.AnchorPoint = Vector2.new(0.5, 0)
top.Position = UDim2.new(0.5, 0, 0, 6)

local cashLabel = label({ Size = UDim2.new(1, 0, 0, 36), Text = "$0", TextColor3 = GREEN,
	Font = Enum.Font.GothamBlack, MaxText = 34, Parent = top })
local multLabel = label({ Size = UDim2.new(1, 0, 0, 16), Position = UDim2.new(0, 0, 0, 34),
	Text = "", TextColor3 = Color3.fromRGB(255, 210, 90), MaxText = 14, Parent = top })

local coinRow = new("Frame", { Size = UDim2.new(1, 0, 0, 40), Position = UDim2.new(0, 0, 0, 52),
	BackgroundTransparency = 1, Parent = top }, {
	new("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, HorizontalAlignment = Enum.HorizontalAlignment.Center, Padding = UDim.new(0, 6) }),
})
local coinChips = {}
for _, c in ipairs(Config.Coins) do
	local chip = new("Frame", { Size = UDim2.new(1 / #Config.Coins, -6, 1, 0), BackgroundColor3 = DARK,
		BackgroundTransparency = 0.15, Parent = coinRow }, { corner(8), stroke(c.color, 1.5) })
	local amount = label({ Size = UDim2.new(1, -8, 0.55, 0), Position = UDim2.new(0, 4, 0, 1),
		Text = c.id .. " 0", TextColor3 = c.color, MaxText = 18, Parent = chip })
	local info = label({ Size = UDim2.new(1, -8, 0.42, 0), Position = UDim2.new(0, 4, 0.55, 0),
		Text = "", TextColor3 = Color3.fromRGB(200, 200, 210), Font = Enum.Font.Gotham, MaxText = 12, Parent = chip })
	coinChips[c.id] = { amount = amount, info = info }
end

-- bottom nav ------------------------------------------------------------------
local nav = new("Frame", { Size = UDim2.new(1, -20, 0, 56), AnchorPoint = Vector2.new(0.5, 1),
	Position = UDim2.new(0.5, 0, 1, -8), BackgroundTransparency = 1, Parent = gui }, {
	new("UISizeConstraint", { MaxSize = Vector2.new(700, 56) }),
	new("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, HorizontalAlignment = Enum.HorizontalAlignment.Center, Padding = UDim.new(0, 6) }),
})

-- panel -------------------------------------------------------------------
local panel = new("Frame", { Size = UDim2.new(0.94, 0, 0.62, 0), AnchorPoint = Vector2.new(0.5, 0.5),
	Position = UDim2.new(0.5, 0, 0.53, 0), BackgroundColor3 = PANEL, Visible = false, Parent = gui },
	{ corner(14), stroke(ACCENT, 2), new("UISizeConstraint", { MaxSize = Vector2.new(620, 520) }) })
local panelTitle = label({ Size = UDim2.new(1, -60, 0, 40), Position = UDim2.new(0, 14, 0, 6),
	Text = "", TextXAlignment = Enum.TextXAlignment.Left, Font = Enum.Font.GothamBlack, Parent = panel })
button({ Size = UDim2.fromOffset(40, 40), Position = UDim2.new(1, -46, 0, 6), Text = "X", BackgroundColor3 = RED, Parent = panel },
	function() panel.Visible = false end)
local content = new("ScrollingFrame", { Size = UDim2.new(1, -16, 1, -56), Position = UDim2.new(0, 8, 0, 50),
	BackgroundTransparency = 1, ScrollBarThickness = 6, CanvasSize = UDim2.new(), AutomaticCanvasSize = Enum.AutomaticSize.Y,
	BorderSizePixel = 0, Parent = panel })

local updaters = {}
local currentTab = nil

local function clearContent()
	for _, c in ipairs(content:GetChildren()) do c:Destroy() end
	updaters = {}
	new("UIListLayout", { Padding = UDim.new(0, 6), SortOrder = Enum.SortOrder.LayoutOrder, Parent = content })
	content.CanvasPosition = Vector2.new()
end

local function row(height, order)
	return new("Frame", { Size = UDim2.new(1, -8, 0, height), BackgroundColor3 = DARK, LayoutOrder = order or 0, Parent = content },
		{ corner(10) })
end

local function act(action, arg)
	local ok, msg = ActionFn:InvokeServer(action, arg)
	if msg then toast(msg, ok and GREEN or RED) end
	return ok
end

-- case opening animation --------------------------------------------------------
local caseOverlay = new("Frame", { Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.new(0, 0, 0),
	BackgroundTransparency = 0.35, Visible = false, ZIndex = 20, Parent = gui })
local caseWindow = new("Frame", { Size = UDim2.new(0.95, 0, 0, 120), AnchorPoint = Vector2.new(0.5, 0.5),
	Position = UDim2.fromScale(0.5, 0.45), BackgroundColor3 = DARK, ClipsDescendants = true, ZIndex = 21, Parent = caseOverlay },
	{ corner(12), stroke(ACCENT, 2), new("UISizeConstraint", { MaxSize = Vector2.new(640, 120) }) })
local strip = new("Frame", { Size = UDim2.new(0, 0, 1, -16), Position = UDim2.new(0, 0, 0, 8),
	BackgroundTransparency = 1, ZIndex = 22, Parent = caseWindow })
new("Frame", { Size = UDim2.new(0, 4, 1, 0), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0),
	BackgroundColor3 = Color3.fromRGB(255, 220, 60), BorderSizePixel = 0, ZIndex = 25, Parent = caseWindow })
local caseResultLabel = label({ Size = UDim2.new(0.9, 0, 0, 50), AnchorPoint = Vector2.new(0.5, 0),
	Position = UDim2.new(0.5, 0, 0.45, 70), Text = "", ZIndex = 21, Font = Enum.Font.GothamBlack, MaxText = 32, Parent = caseOverlay })
local caseQueue, caseBusy = {}, false

local TILE = 100
local function tile(rigId, x)
	local rig = Config.GetRig(rigId)
	local color = Config.RarityColors[rig.rarity]
	local f = new("Frame", { Size = UDim2.fromOffset(TILE - 6, 100), Position = UDim2.fromOffset(x, 0),
		BackgroundColor3 = PANEL, ZIndex = 22, Parent = strip }, { corner(8), stroke(color, 3) })
	label({ Size = UDim2.new(1, -6, 0.6, 0), Position = UDim2.fromOffset(3, 4), Text = rig.name, ZIndex = 23, MaxText = 16, Parent = f })
	label({ Size = UDim2.new(1, -6, 0.3, 0), Position = UDim2.new(0, 3, 0.65, 0), Text = rig.rarity, TextColor3 = color, ZIndex = 23, MaxText = 14, Parent = f })
end

local function playCase(caseId, rigId)
	caseBusy = true
	local case = Config.GetCase(caseId)
	for _, c in ipairs(strip:GetChildren()) do c:Destroy() end
	caseResultLabel.Text = case.name
	caseResultLabel.TextColor3 = case.color
	caseOverlay.Visible = true
	local odds = Config.CaseOdds(case, false)
	local function randomRig()
		local r, acc = math.random() * 100, 0
		for _, o in ipairs(odds) do
			acc += o.pct
			if r <= acc then return o.rig end
		end
		return odds[1].rig
	end
	local count, winIndex = 50, 44
	for i = 1, count do
		tile(i == winIndex and rigId or randomRig(), (i - 1) * TILE)
	end
	strip.Size = UDim2.new(0, count * TILE, 1, -16)
	local windowWidth = caseWindow.AbsoluteSize.X
	strip.Position = UDim2.new(0, windowWidth / 2 - TILE / 2, 0, 8)
	local finalX = windowWidth / 2 - ((winIndex - 1) * TILE + TILE / 2) + math.random(-30, 30)
	local tw = TweenService:Create(strip, TweenInfo.new(4.5, Enum.EasingStyle.Quint, Enum.EasingDirection.Out),
		{ Position = UDim2.new(0, finalX, 0, 8) })
	tw:Play()
	tw.Completed:Wait()
	local rig = Config.GetRig(rigId)
	caseResultLabel.Text = "You got " .. rig.name .. "!"
	caseResultLabel.TextColor3 = Config.RarityColors[rig.rarity]
	task.wait(2)
	caseOverlay.Visible = false
	caseBusy = false
	if #caseQueue > 0 then
		local nextCase = table.remove(caseQueue, 1)
		playCase(nextCase[1], nextCase[2])
	end
end

Remotes:WaitForChild("CaseResult").OnClientEvent:Connect(function(caseId, rigId)
	if caseBusy then
		table.insert(caseQueue, { caseId, rigId })
	else
		task.spawn(playCase, caseId, rigId)
	end
end)

-- tabs ---------------------------------------------------------------------------
local tabs = {}

function tabs.Shop()
	panelTitle.Text = "Rig Shop"
	local info = label({ Size = UDim2.new(1, -8, 0, 22), Text = "", TextColor3 = Color3.fromRGB(190, 190, 200),
		Font = Enum.Font.Gotham, MaxText = 16, LayoutOrder = 0, Parent = content })
	table.insert(updaters, function()
		info.Text = string.format("Working rigs: %d / %d slots (best rigs work first)", state.ActiveCount, state.Slots)
	end)
	local order = 1
	for _, rig in ipairs(Config.Rigs) do
		if rig.shop then
			local color = Config.RarityColors[rig.rarity]
			local coin = Config.GetCoin(rig.coin)
			local r = row(64, order)
			order += 1
			stroke(color, 1.5).Parent = r
			label({ Size = UDim2.new(0.6, 0, 0.5, 0), Position = UDim2.new(0, 10, 0, 4), Text = rig.name,
				TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = color, MaxText = 20, Parent = r })
			local owned = label({ Size = UDim2.new(0.6, 0, 0.4, 0), Position = UDim2.new(0, 10, 0.55, 0),
				Text = "", TextXAlignment = Enum.TextXAlignment.Left, Font = Enum.Font.Gotham,
				TextColor3 = coin.color, MaxText = 14, Parent = r })
			local b = button({ Size = UDim2.new(0.34, 0, 1, -14), Position = UDim2.new(0.64, 0, 0, 7),
				Text = "$" .. F(rig.price), Parent = r }, function() act("BuyRig", rig.id) end)
			table.insert(updaters, function()
				owned.Text = string.format("+%s %s/s  ·  owned %d", F(rig.rate), rig.coin, state.Rigs[rig.id] or 0)
				b.BackgroundColor3 = state.Cash >= rig.price and GREEN or Color3.fromRGB(80, 80, 90)
			end)
		end
	end
end

function tabs.Cases()
	panelTitle.Text = "Cases"
	local order = 0
	for _, case in ipairs(Config.Cases) do
		local robux = case.productKey ~= nil
		local product
		if robux then
			for _, p in ipairs(Config.Products) do if p.key == case.productKey then product = p end end
		end
		if not (robux and state.Restricted) then
			local r = row(150, order)
			order += 1
			stroke(case.color, 2).Parent = r
			label({ Size = UDim2.new(0.6, 0, 0, 28), Position = UDim2.new(0, 10, 0, 6), Text = case.name,
				TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = case.color, Font = Enum.Font.GothamBlack, Parent = r })
			local priceText = robux and ("R$ " .. product.price) or ("$" .. F(case.price))
			local b = button({ Size = UDim2.new(0.36, 0, 0, 40), Position = UDim2.new(0.62, 0, 0, 6), Text = "Open " .. priceText,
				BackgroundColor3 = robux and Color3.fromRGB(0, 170, 80) or ACCENT, Parent = r }, function()
				if robux then
					if product.id == 0 then toast("Coming soon!", RED) return end
					MarketplaceService:PromptProductPurchase(player, product.id)
				else
					act("OpenCase", case.id)
				end
			end)
			-- odds disclosure
			local oddsBox = label({ Size = UDim2.new(1, -20, 0, 96), Position = UDim2.new(0, 10, 0, 48),
				Text = "", TextXAlignment = Enum.TextXAlignment.Left, TextYAlignment = Enum.TextYAlignment.Top,
				Font = Enum.Font.Gotham, RichText = true, TextWrapped = true, MaxText = 14, Parent = r })
			table.insert(updaters, function()
				local lucky = state.Passes.Lucky
				local parts = {}
				for _, o in ipairs(Config.CaseOdds(case, lucky)) do
					local rig = Config.GetRig(o.rig)
					local col = Config.RarityColors[rig.rarity]
					table.insert(parts, string.format('<font color="#%s">%s</font> %.1f%%', col:ToHex(), rig.name, o.pct))
				end
				oddsBox.Text = (lucky and "Odds (Lucky): " or "Odds: ") .. table.concat(parts, "  ·  ")
				if not robux then
					b.BackgroundColor3 = state.Cash >= case.price and ACCENT or Color3.fromRGB(80, 80, 90)
				end
			end)
		end
	end
	if state.Restricted then
		label({ Size = UDim2.new(1, -8, 0, 40), Text = "Robux cases are not available in your region.",
			Font = Enum.Font.Gotham, TextColor3 = Color3.fromRGB(180, 180, 190), MaxText = 14, LayoutOrder = 100, Parent = content })
	end
end

function tabs.Exchange()
	panelTitle.Text = "Exchange"
	local order = 0
	for _, c in ipairs(Config.Coins) do
		local r = row(70, order)
		order += 1
		stroke(c.color, 1.5).Parent = r
		local top1 = label({ Size = UDim2.new(0.6, 0, 0.5, 0), Position = UDim2.new(0, 10, 0, 4), Text = "",
			TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = c.color, Parent = r })
		local bottom = label({ Size = UDim2.new(0.6, 0, 0.4, 0), Position = UDim2.new(0, 10, 0.55, 0), Text = "",
			TextXAlignment = Enum.TextXAlignment.Left, Font = Enum.Font.Gotham, MaxText = 14, Parent = r })
		button({ Size = UDim2.new(0.34, 0, 1, -14), Position = UDim2.new(0.64, 0, 0, 7), Text = "Sell",
			BackgroundColor3 = GREEN, Parent = r }, function() act("Sell", c.id) end)
		table.insert(updaters, function()
			local m = market[c.id] or { price = c.base, change = 0 }
			local amount = state.Coins[c.id] or 0
			top1.Text = string.format("%s %s", F(amount), c.id)
			bottom.Text = string.format("1 %s = $%s  %s%.1f%%  →  $%s", c.id, F(m.price),
				m.change >= 0 and "▲" or "▼", math.abs(m.change), F(amount * m.price))
			bottom.TextColor3 = m.change >= 0 and GREEN or RED
		end)
	end
	local r = row(56, order)
	button({ Size = UDim2.new(1, -14, 1, -14), Position = UDim2.fromOffset(7, 7), Text = "SELL ALL",
		BackgroundColor3 = GREEN, Parent = r }, function() act("Sell") end)
	label({ Size = UDim2.new(1, -8, 0, 36), Text = "Tip: prices change every few seconds. Sell when ▲!",
		Font = Enum.Font.Gotham, TextColor3 = Color3.fromRGB(180, 180, 190), MaxText = 14, LayoutOrder = order + 1, Parent = content })
end

function tabs.Rebirth()
	panelTitle.Text = "Rebirth"
	local r = row(200, 0)
	local text = label({ Size = UDim2.new(1, -20, 0, 120), Position = UDim2.fromOffset(10, 8), Text = "",
		TextWrapped = true, RichText = true, MaxText = 20, Parent = r })
	local b = button({ Size = UDim2.new(1, -20, 0, 54), Position = UDim2.new(0, 10, 1, -62), Text = "REBIRTH",
		BackgroundColor3 = Color3.fromRGB(255, 170, 0), Parent = r }, function() act("Rebirth") end)
	table.insert(updaters, function()
		local nextMult = Config.RebirthMultiplier(state.Rebirths + 1)
		text.Text = string.format(
			"Rebirths: <b>%d</b>\nCost: <b>$%s</b>\nReward: income <b>x%s</b> forever, <b>+%d</b> rig slots\n<font color=\"#ff8080\">Resets cash, coins and shop rigs. Case rigs stay!</font>",
			state.Rebirths, F(state.RebirthCost), tostring(nextMult), Config.SlotsPerRebirth)
		b.BackgroundColor3 = state.Cash >= state.RebirthCost and Color3.fromRGB(255, 170, 0) or Color3.fromRGB(80, 80, 90)
	end)
end

function tabs.Store()
	panelTitle.Text = "Robux Store"
	local order = 0
	local function item(entry, isPass)
		local r = row(64, order)
		order += 1
		stroke(Color3.fromRGB(0, 170, 80), 1.5).Parent = r
		label({ Size = UDim2.new(0.6, 0, 0.5, 0), Position = UDim2.new(0, 10, 0, 4), Text = entry.name,
			TextXAlignment = Enum.TextXAlignment.Left, Parent = r })
		label({ Size = UDim2.new(0.6, 0, 0.4, 0), Position = UDim2.new(0, 10, 0.55, 0), Text = entry.desc,
			TextXAlignment = Enum.TextXAlignment.Left, Font = Enum.Font.Gotham, TextColor3 = Color3.fromRGB(190, 190, 200),
			MaxText = 14, Parent = r })
		local b = button({ Size = UDim2.new(0.34, 0, 1, -14), Position = UDim2.new(0.64, 0, 0, 7),
			Text = "R$ " .. entry.price, BackgroundColor3 = Color3.fromRGB(0, 170, 80), Parent = r }, function()
			if entry.id == 0 then toast("Coming soon!", RED) return end
			if isPass then
				if state.Passes[entry.key] then return end
				MarketplaceService:PromptGamePassPurchase(player, entry.id)
			else
				MarketplaceService:PromptProductPurchase(player, entry.id)
			end
		end)
		if isPass then
			table.insert(updaters, function()
				if state.Passes[entry.key] then
					b.Text = "OWNED"
					b.BackgroundColor3 = Color3.fromRGB(80, 80, 90)
				end
			end)
		end
	end
	label({ Size = UDim2.new(1, -8, 0, 26), Text = "Game Passes", TextColor3 = Color3.fromRGB(255, 210, 90),
		LayoutOrder = order, Parent = content })
	order += 1
	for _, p in ipairs(Config.GamePasses) do item(p, true) end
	label({ Size = UDim2.new(1, -8, 0, 26), Text = "Boosts & Packs", TextColor3 = Color3.fromRGB(255, 210, 90),
		LayoutOrder = order, Parent = content })
	order += 1
	for _, p in ipairs(Config.Products) do
		local isCase = p.key == "GramCase" or p.key == "MythicCase"
		if not (isCase and state.Restricted) then item(p, false) end
	end
end

local function runUpdaters()
	if not state or not panel.Visible then return end
	for _, fn in ipairs(updaters) do pcall(fn) end
end

local function openTab(name)
	if not state then return end
	if panel.Visible and currentTab == name then
		panel.Visible = false
		return
	end
	currentTab = name
	clearContent()
	tabs[name]()
	panel.Visible = true
	runUpdaters()
end

for _, def in ipairs({
	{ "Shop", "SHOP", ACCENT },
	{ "Cases", "CASES", Color3.fromRGB(170, 70, 255) },
	{ "Exchange", "SELL", GREEN },
	{ "Rebirth", "REBIRTH", Color3.fromRGB(255, 150, 0) },
	{ "Store", "R$", Color3.fromRGB(0, 170, 80) },
}) do
	button({ Size = UDim2.new(0.2, -6, 1, 0), Text = def[2], BackgroundColor3 = def[3], Parent = nav },
		function() openTab(def[1]) end)
end

-- updates -------------------------------------------------------------------------
local function refreshHUD()
	if not state then return end
	cashLabel.Text = "$" .. F(state.Cash)
	local m = string.format("Income x%s", F(state.Multiplier))
	if state.BoostLeft > 0 then
		m ..= string.format("  ·  x3 BOOST %d:%02d", state.BoostLeft // 60, state.BoostLeft % 60)
	end
	if state.Rebirths > 0 then m ..= "  ·  Rebirth " .. state.Rebirths end
	multLabel.Text = m
	for _, c in ipairs(Config.Coins) do
		local chip = coinChips[c.id]
		local mk = market[c.id] or { price = c.base, change = 0 }
		chip.amount.Text = c.id .. " " .. F(state.Coins[c.id] or 0)
		chip.info.Text = string.format("+%s/s · $%s %s", F(state.Rates[c.id] or 0), F(mk.price), mk.change >= 0 and "▲" or "▼")
	end
end

Remotes:WaitForChild("State").OnClientEvent:Connect(function(s)
	state = s
	refreshHUD()
	runUpdaters()
end)

Remotes:WaitForChild("Market").OnClientEvent:Connect(function(m)
	market = m
	refreshHUD()
	runUpdaters()
end)

Remotes:WaitForChild("Notify").OnClientEvent:Connect(function(text, color)
	toast(text, color)
end)
