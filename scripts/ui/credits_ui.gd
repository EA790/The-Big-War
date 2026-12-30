extends Control

## Credits screen — standalone Godot 4.8 + Blender project.

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0.08, 0.075, 0.068, 1.0)
	add_child(bg)

	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(center)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 18)
	center.add_child(vbox)

	var lbl := Label.new()
	lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl.text = "THE BIG WAR\n\"It became bigger.\"\n\nBuilt with Godot 4.8 + Blender 5.3\nStandalone Episodic Narrative Project"
	lbl.add_theme_font_size_override("font_size", 24)
	vbox.add_child(lbl)

	var back := Button.new()
	back.text = "<- Back to Main Menu"
	back.pressed.connect(func(): get_tree().change_scene_to_file("res://scenes/main_menu.tscn"))
	vbox.add_child(back)
