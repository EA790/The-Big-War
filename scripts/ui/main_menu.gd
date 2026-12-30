extends Control

## Main Menu for THE BIG WAR — functional navigation to all screens.

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0.08, 0.075, 0.068, 1.0)
	add_child(bg)

	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 96)
	margin.add_theme_constant_override("margin_top", 72)
	add_child(margin)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 12)
	margin.add_child(vbox)

	var title := Label.new()
	title.text = "THE BIG WAR"
	title.add_theme_font_size_override("font_size", 56)
	title.add_theme_color_override("font_color", Color(0.93, 0.89, 0.82))
	vbox.add_child(title)

	var slogan := Label.new()
	slogan.text = "IT BECAME BIGGER."
	slogan.add_theme_color_override("font_color", Color(0.78, 0.68, 0.50))
	vbox.add_child(slogan)

	var spacer := Control.new()
	spacer.custom_minimum_size = Vector2(0, 24)
	vbox.add_child(spacer)

	var items: Array = [
		["Continue (Ep 01 Vertical Slice)", _on_continue],
		["New Game (Season 1 — WW1)", _on_new_game],
		["Episode Select", func(): get_tree().change_scene_to_file("res://scenes/episode_select.tscn")],
		["Story Graph", func(): get_tree().change_scene_to_file("res://scenes/story_graph.tscn")],
		["Characters (Dossier)", func(): get_tree().change_scene_to_file("res://scenes/character_dossier.tscn")],
		["Historical Codex", func(): get_tree().change_scene_to_file("res://scenes/character_dossier.tscn")],
		["Settings", func(): get_tree().change_scene_to_file("res://scenes/settings.tscn")],
		["Credits", func(): get_tree().change_scene_to_file("res://scenes/credits.tscn")],
	]

	for item in items:
		var btn := Button.new()
		btn.text = str(item[0])
		btn.custom_minimum_size = Vector2(360, 40)
		btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		btn.pressed.connect(item[1])
		vbox.add_child(btn)


func _on_continue() -> void:
	if SaveSystem.has_save(1, 1):
		SaveSystem.load_checkpoint(1, 1)
	get_tree().change_scene_to_file("res://scenes/game_ep01.tscn")


func _on_new_game() -> void:
	StoryState.reset_for_new_game(1)
	get_tree().change_scene_to_file("res://scenes/game_ep01.tscn")
