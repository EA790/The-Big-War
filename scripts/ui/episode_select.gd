extends Control

## Episode Select screen (Season 1 — 10 variable-length episodes).

const EPISODES: Array = [
	["01", "The Call", "1914 • 2h", true],
	["02", "First Blood", "1914 • 2.5h", false],
	["03", "The Hunters", "1915 • 2h", false],
	["04", "Letters Home", "1915 • 2h", false],
	["05", "Verdun", "1916 • 3h", false],
	["06", "The Sewers", "1916 • 2.5h", false],
	["07", "The Medic", "1917 • 2.5h", false],
	["08", "Russia's Winter", "1917 • 2.5h", false],
	["09", "The Spring Offensive", "1918 • 3h", false],
	["10", "Aftermath (PERMADEATH)", "1918-19 • 3h", false],
]


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0.08, 0.075, 0.068, 1.0)
	add_child(bg)

	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 64)
	margin.add_theme_constant_override("margin_right", 64)
	margin.add_theme_constant_override("margin_top", 48)
	margin.add_theme_constant_override("margin_bottom", 48)
	add_child(margin)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 18)
	margin.add_child(vbox)

	var hdr := Label.new()
	hdr.text = "EPISODE SELECT — SEASON 1 (WW1)"
	hdr.add_theme_font_size_override("font_size", 32)
	vbox.add_child(hdr)

	var grid := GridContainer.new()
	grid.columns = 5
	grid.add_theme_constant_override("h_separation", 14)
	grid.add_theme_constant_override("v_separation", 14)
	vbox.add_child(grid)

	for ep in EPISODES:
		var btn := Button.new()
		btn.custom_minimum_size = Vector2(210, 120)
		btn.text = "EP %s\n%s\n%s" % [ep[0], ep[1], ep[2]]
		btn.disabled = not bool(ep[3])
		if bool(ep[3]):
			btn.pressed.connect(func(): get_tree().change_scene_to_file("res://scenes/game_ep01.tscn"))
		grid.add_child(btn)

	var back := Button.new()
	back.text = "<- Back to Main Menu"
	back.custom_minimum_size = Vector2(220, 40)
	back.pressed.connect(func(): get_tree().change_scene_to_file("res://scenes/main_menu.tscn"))
	vbox.add_child(back)
