extends Control

## Settings screen: Cel quality, letterbox bars, film grain, subtitles, audio levels.

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0.08, 0.075, 0.068, 1.0)
	add_child(bg)

	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 64)
	margin.add_theme_constant_override("margin_top", 48)
	add_child(margin)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 14)
	margin.add_child(vbox)

	var hdr := Label.new()
	hdr.text = "SETTINGS"
	hdr.add_theme_font_size_override("font_size", 32)
	vbox.add_child(hdr)

	for opt_text in [
		"Cinematic Letterbox Bars (Cutscenes): ON",
		"Subtle Film Grain & Vignette: ON",
		"Subtitles (Bottom-Center): ON",
		"Hand-Painted Cel Quality: HIGH (3-Band + Ink Outlines)",
	]:
		var chk := CheckButton.new()
		chk.text = opt_text
		chk.button_pressed = true
		vbox.add_child(chk)

	var back := Button.new()
	back.text = "<- Back to Main Menu"
	back.custom_minimum_size = Vector2(220, 40)
	back.pressed.connect(func(): get_tree().change_scene_to_file("res://scenes/main_menu.tscn"))
	vbox.add_child(back)
