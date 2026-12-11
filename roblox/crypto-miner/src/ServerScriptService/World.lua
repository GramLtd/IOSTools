-- Builds the map from code (no Studio needed) and manages player plots
local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage:WaitForChild("Config"))

local World = {}

local PLOT_COUNT = 6
local PLOT_RADIUS = 150
local PLOT_SIZE = 90
local GRID_COLS = 6
local GRID_SPACING = 12
local MAX_VISIBLE = 36

local map = Instance.new("Folder")
map.Name = "Map"
map.Parent = workspace

local tickerLabels = {}

local function part(props)
	local p = Instance.new("Part")
	p.Anchored = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	for k, v in pairs(props) do
		if k ~= "Parent" then p[k] = v end
	end
	p.Parent = props.Parent or map
	return p
end

local function billboard(adornee, text, color, size, offset)
	local bb = Instance.new("BillboardGui")
	bb.Size = size or UDim2.fromOffset(200, 50)
	bb.StudsOffset = offset or Vector3.new(0, 3, 0)
	bb.AlwaysOnTop = false
	bb.MaxDistance = 120
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.Text = text
	label.TextColor3 = color or Color3.new(1, 1, 1)
	label.TextScaled = true
	label.Font = Enum.Font.GothamBold
	label.TextStrokeTransparency = 0.3
	label.Parent = bb
	bb.Parent = adornee
	return label
end

local function surfaceText(p, face, text, color)
	local sg = Instance.new("SurfaceGui")
	sg.Face = face
	sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	sg.PixelsPerStud = 30
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.Text = text
	label.TextColor3 = color or Color3.new(1, 1, 1)
	label.TextScaled = true
	label.Font = Enum.Font.GothamBlack
	label.Parent = sg
	sg.Parent = p
	return label
end

function World.AddTag(head, text, color)
	local old = head:FindFirstChild("Tag")
	if old then old:Destroy() end
	local label = billboard(head, text, color, UDim2.fromOffset(100, 30), Vector3.new(0, 2.5, 0))
	label.Parent.Name = "Tag"
end

local function buildHub()
	-- ground
	part({ Name = "Ground", Size = Vector3.new(800, 4, 800), Position = Vector3.new(0, -2, 0),
		Color = Color3.fromRGB(35, 38, 48), Material = Enum.Material.Concrete })

	-- spawn
	local spawn = Instance.new("SpawnLocation")
	spawn.Anchored = true
	spawn.Size = Vector3.new(12, 1, 12)
	spawn.Position = Vector3.new(0, 0.5, 30)
	spawn.Color = Color3.fromRGB(0, 152, 234)
	spawn.Material = Enum.Material.Neon
	spawn.Neutral = true
	spawn.Duration = 0
	spawn.Parent = map

	-- exchange tower
	local tower = part({ Name = "Exchange", Size = Vector3.new(30, 50, 30), Position = Vector3.new(0, 25, -10),
		Color = Color3.fromRGB(20, 22, 30), Material = Enum.Material.Glass, Transparency = 0.1 })
	local ring = part({ Size = Vector3.new(32, 1.5, 32), Position = Vector3.new(0, 50, -10),
		Color = Color3.fromRGB(0, 152, 234), Material = Enum.Material.Neon })
	ring.CanCollide = false
	surfaceText(tower, Enum.NormalId.Front, "CRYPTO\nEXCHANGE", Color3.fromRGB(0, 200, 255))

	-- price ticker board facing spawn
	local board = part({ Name = "Ticker", Size = Vector3.new(40, 14, 1), Position = Vector3.new(0, 12, 6),
		Color = Color3.fromRGB(10, 10, 15) })
	local sg = Instance.new("SurfaceGui")
	sg.Face = Enum.NormalId.Front
	sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	sg.PixelsPerStud = 25
	sg.Parent = board
	local list = Instance.new("UIListLayout")
	list.FillDirection = Enum.FillDirection.Horizontal
	list.HorizontalAlignment = Enum.HorizontalAlignment.Center
	list.VerticalAlignment = Enum.VerticalAlignment.Center
	list.Parent = sg
	for _, c in ipairs(Config.Coins) do
		local l = Instance.new("TextLabel")
		l.Size = UDim2.fromScale(1 / #Config.Coins, 0.8)
		l.BackgroundTransparency = 1
		l.TextScaled = true
		l.Font = Enum.Font.GothamBlack
		l.TextColor3 = c.color
		l.Text = c.id .. "\n$" .. Config.Format(c.base)
		l.Parent = sg
		tickerLabels[c.id] = l
	end

	-- decorative coin pillars
	for i, c in ipairs(Config.Coins) do
		local x = (i - 2) * 24
		local base = part({ Size = Vector3.new(6, 10, 6), Position = Vector3.new(x, 5, 50),
			Color = Color3.fromRGB(25, 25, 35), Material = Enum.Material.Metal })
		local coin = part({ Shape = Enum.PartType.Cylinder, Size = Vector3.new(1.5, 8, 8),
			CFrame = CFrame.new(x, 15, 50) * CFrame.Angles(0, math.rad(90), 0),
			Color = c.color, Material = Enum.Material.Neon })
		coin.CanCollide = false
		billboard(base, c.id, c.color, UDim2.fromOffset(120, 40), Vector3.new(0, 16, 0))
		task.spawn(function()
			local a = 0
			while coin.Parent do
				a += 0.03
				coin.CFrame = CFrame.new(x, 15 + math.sin(a * 2) * 0.6, 50) * CFrame.Angles(0, a + math.rad(90), 0)
				task.wait()
			end
		end)
	end

	Lighting.ClockTime = 19
	Lighting.Brightness = 2
	Lighting.Ambient = Color3.fromRGB(70, 70, 90)
	Lighting.OutdoorAmbient = Color3.fromRGB(90, 90, 120)
	local bloom = Instance.new("BloomEffect")
	bloom.Intensity = 0.6
	bloom.Size = 30
	bloom.Threshold = 1.2
	bloom.Parent = Lighting
end

local function buildPlot(index)
	local angle = (index - 1) / PLOT_COUNT * math.pi * 2
	local center = Vector3.new(math.sin(angle) * PLOT_RADIUS, 0, math.cos(angle) * PLOT_RADIUS)
	local facing = CFrame.lookAt(center, Vector3.new(0, 0, 0))

	local folder = Instance.new("Folder")
	folder.Name = "Plot" .. index
	folder.Parent = map

	local floor = part({ Name = "Floor", Size = Vector3.new(PLOT_SIZE, 1, PLOT_SIZE),
		CFrame = facing * CFrame.new(0, 0.5, 0), Color = Color3.fromRGB(45, 48, 60),
		Material = Enum.Material.DiamondPlate, Parent = folder })

	-- border
	for _, off in ipairs({ { 0, PLOT_SIZE / 2 }, { 0, -PLOT_SIZE / 2 }, { PLOT_SIZE / 2, 0 }, { -PLOT_SIZE / 2, 0 } }) do
		local horizontal = off[1] == 0
		part({ Size = horizontal and Vector3.new(PLOT_SIZE, 1.2, 1) or Vector3.new(1, 1.2, PLOT_SIZE),
			CFrame = facing * CFrame.new(off[1], 1, off[2]), Color = Color3.fromRGB(0, 152, 234),
			Material = Enum.Material.Neon, Parent = folder })
	end

	local spawnPad = part({ Name = "Spawn", Size = Vector3.new(8, 0.4, 8),
		CFrame = facing * CFrame.new(0, 1.2, -PLOT_SIZE / 2 + 8), Color = Color3.fromRGB(0, 200, 120),
		Material = Enum.Material.Neon, CanCollide = false, Parent = folder })

	local sign = part({ Name = "Sign", Size = Vector3.new(30, 8, 1),
		CFrame = facing * CFrame.new(0, 8, -PLOT_SIZE / 2 + 2) * CFrame.Angles(0, math.pi, 0),
		Color = Color3.fromRGB(15, 15, 20), Parent = folder })
	local signLabels = {
		surfaceText(sign, Enum.NormalId.Front, "Free plot", Color3.new(1, 1, 1)),
		surfaceText(sign, Enum.NormalId.Back, "Free plot", Color3.new(1, 1, 1)),
	}

	local rigFolder = Instance.new("Folder")
	rigFolder.Name = "Rigs"
	rigFolder.Parent = folder

	return {
		index = index,
		owner = nil,
		floor = floor,
		spawn = spawnPad,
		signLabels = signLabels,
		rigFolder = rigFolder,
		origin = facing * CFrame.new(-(GRID_COLS - 1) * GRID_SPACING / 2, 1, -PLOT_SIZE / 2 + 22),
	}
end

local rarityScale = { Common = 1, Uncommon = 1.15, Rare = 1.3, Epic = 1.5, Legendary = 1.75, Mythic = 2 }

local function makeRig(rig, cf, parent)
	local model = Instance.new("Model")
	model.Name = rig.name
	local s = rarityScale[rig.rarity] or 1
	local color = Config.RarityColors[rig.rarity]
	local coinColor = Config.GetCoin(rig.coin).color

	local body = part({ Name = "Body", Size = Vector3.new(6, 4, 4) * s, CFrame = cf * CFrame.new(0, 2 * s, 0),
		Color = Color3.fromRGB(30, 30, 38), Material = Enum.Material.Metal, Parent = model })
	local strip = part({ Size = Vector3.new(6.1, 0.5, 4.1) * s, CFrame = body.CFrame * CFrame.new(0, 1 * s, 0),
		Color = color, Material = Enum.Material.Neon, CanCollide = false, Parent = model })
	strip.CastShadow = false
	for i = -1, 1 do
		local fan = part({ Shape = Enum.PartType.Cylinder, Size = Vector3.new(0.3, 1.6 * s, 1.6 * s),
			CFrame = body.CFrame * CFrame.new(i * 1.8 * s, 0, -2 * s - 0.1) * CFrame.Angles(0, math.rad(90), 0),
			Color = coinColor, Material = Enum.Material.Neon, CanCollide = false, Parent = model })
		fan.CastShadow = false
	end
	if s >= 1.5 then
		local light = Instance.new("PointLight")
		light.Color = color
		light.Range = 12
		light.Brightness = 2
		light.Parent = body
	end
	billboard(body, rig.name .. "\n+" .. Config.Format(rig.rate) .. " " .. rig.coin .. "/s", color,
		UDim2.fromOffset(140, 40), Vector3.new(0, 3.5 * s, 0))
	model.PrimaryPart = body
	model.Parent = parent
	return model
end

function World.ShowRigs(plot, rigs)
	plot.rigFolder:ClearAllChildren()
	for i = 1, math.min(#rigs, MAX_VISIBLE) do
		local col = (i - 1) % GRID_COLS
		local row = math.floor((i - 1) / GRID_COLS)
		local cf = plot.origin * CFrame.new(col * GRID_SPACING, 0, row * GRID_SPACING) * CFrame.Angles(0, math.pi, 0)
		makeRig(rigs[i], cf, plot.rigFolder)
	end
end

function World.ClaimPlot(plots, player)
	for _, plot in ipairs(plots) do
		if not plot.owner then
			plot.owner = player
			for _, l in ipairs(plot.signLabels) do l.Text = player.DisplayName .. "'s Mine" end
			return plot
		end
	end
end

function World.ReleasePlot(plot)
	plot.owner = nil
	for _, l in ipairs(plot.signLabels) do l.Text = "Free plot" end
	plot.rigFolder:ClearAllChildren()
end

function World.UpdateTicker(snapshot)
	for id, label in pairs(tickerLabels) do
		local m = snapshot[id]
		if m then
			local arrow = m.change >= 0 and "▲" or "▼"
			label.Text = string.format("%s\n$%s %s%.1f%%", id, Config.Format(m.price), arrow, math.abs(m.change))
		end
	end
end

function World.Build()
	buildHub()
	local plots = {}
	for i = 1, PLOT_COUNT do
		plots[i] = buildPlot(i)
	end
	return plots
end

return World
