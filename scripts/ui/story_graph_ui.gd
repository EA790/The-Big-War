extends Control

## Visual DBH-style Story Graph screen rendering nodes & edges from StoryState.graph.

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0.07, 0.068, 0.064, 1.0)
	add_child(bg)

	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 64)
	margin.add_theme_constant_override("margin_right", 64)
	margin.add_theme_constant_override("margin_top", 48)
	margin.add_theme_constant_override("margin_bottom", 48)
	add_child(margin)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 14)
	margin.add_child(vbox)

	var hdr := Label.new()
	hdr.text = "STORY GRAPH — %s" % str(StoryState.graph.meta.get("title", "Season 1"))
	hdr.add_theme_font_size_override("font_size", 30)
	vbox.add_child(hdr)

	var list := VBoxContainer.new()
	list.add_theme_constant_override("separation", 8)
	vbox.add_child(list)

	for nid in StoryState.graph.node_order:
		var node: Dictionary = StoryState.graph.get_node_by_id(nid)
		var unlocked: bool = bool(StoryState.unlocked_nodes.get(nid, false))
		var lbl := Label.new()
		if unlocked:
			lbl.text = "[EP %s • %s] %s — %s" % [
				str(node.get("episode", "?")),
				str(node.get("protagonist", "")),
				str(node.get("title", nid)),
				str(node.get("summary", "")),
			]
			lbl.add_theme_color_override("font_color", Color(0.92, 0.88, 0.80))
		else:
			lbl.text = "[EP %s] ??? LOCKED BRANCH" % str(node.get("episode", "?"))
			lbl.add_theme_color_override("font_color", Color(0.45, 0.43, 0.39))
		list.add_child(lbl)

	var back := Button.new()
	back.text = "<- Back to Main Menu"
	back.custom_minimum_size = Vector2(220, 40)
	back.pressed.connect(func(): get_tree().change_scene_to_file("res://scenes/main_menu.tscn"))
	vbox.add_child(back)
