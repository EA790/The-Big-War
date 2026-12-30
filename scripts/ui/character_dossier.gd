extends Control

## Character Dossier & Codex screen displaying protagonists, squads, and generals.

var detail_label: Label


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
	vbox.add_theme_constant_override("separation", 16)
	margin.add_child(vbox)

	var hdr := Label.new()
	hdr.text = "CHARACTER DOSSIER & CODEX"
	hdr.add_theme_font_size_override("font_size", 30)
	vbox.add_child(hdr)

	var tabs := HBoxContainer.new()
	tabs.add_theme_constant_override("separation", 10)
	vbox.add_child(tabs)

	for cid in StoryState.characters_data.keys():
		var cdata: Dictionary = StoryState.characters_data[cid]
		var btn := Button.new()
		btn.text = str(cdata.get("name", cid))
		var key_id: String = cid
		btn.pressed.connect(func(): _show_character(key_id))
		tabs.add_child(btn)

	detail_label = Label.new()
	detail_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	detail_label.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(detail_label)

	if StoryState.characters_data.has("lukas_bauer"):
		_show_character("lukas_bauer")

	var back := Button.new()
	back.text = "<- Back to Main Menu"
	back.custom_minimum_size = Vector2(220, 40)
	back.pressed.connect(func(): get_tree().change_scene_to_file("res://scenes/main_menu.tscn"))
	vbox.add_child(back)


func _show_character(cid: String) -> void:
	var c: Dictionary = StoryState.characters_data.get(cid, {})
	detail_label.text = "%s (%s, age %s in 1914)\nHome: %s\nRole: %s\nWeapon: %s\nArc: %s\nGenerals loaded: %d | Squad members loaded: %d" % [
		str(c.get("name", cid)),
		str(c.get("nation", "")),
		str(c.get("age_1914", "")),
		str(c.get("home", "")),
		str(c.get("role", "")),
		str(c.get("primary_weapon", "")),
		str(c.get("arc", "")),
		StoryState.generals_data.size(),
		StoryState.squads_data.size(),
	]
