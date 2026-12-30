class_name DialogueSystem
extends Control

## Telltale-style dialogue box with speaker label, bottom-center subtitles,
## up to 4 timed/untimed choices, and hooks into InjurySystem & StoryState.

signal dialogue_finished()
signal injury_triggered(zone: String, state: String, bleed_rate: float)
signal bandage_prompt_requested()
signal choice_made(choice_index: int, flag_name: String)

var nodes_by_id: Dictionary = {}
var current_id: String = ""
var current_node: Dictionary = {}
var timer_remaining: float = 0.0
var timer_duration: float = 0.0
var waiting_for_bandage: bool = false

var speaker_label: Label
var subtitle_label: Label
var choices_grid: GridContainer
var timer_bar: ProgressBar
var continue_btn: Button


func _ready() -> void:
	_build_ui()


func _build_ui() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE

	var bottom_panel := PanelContainer.new()
	bottom_panel.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bottom_panel.offset_top = -220
	bottom_panel.offset_left = 120
	bottom_panel.offset_right = -120
	bottom_panel.offset_bottom = -24
	add_child(bottom_panel)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 8)
	bottom_panel.add_child(vbox)

	speaker_label = Label.new()
	speaker_label.add_theme_color_override("font_color", Color(0.78, 0.68, 0.50))
	vbox.add_child(speaker_label)

	subtitle_label = Label.new()
	subtitle_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	subtitle_label.add_theme_color_override("font_color", Color(0.95, 0.93, 0.89))
	vbox.add_child(subtitle_label)

	timer_bar = ProgressBar.new()
	timer_bar.custom_minimum_size = Vector2(0, 6)
	timer_bar.show_percentage = false
	timer_bar.visible = false
	vbox.add_child(timer_bar)

	choices_grid = GridContainer.new()
	choices_grid.columns = 2
	choices_grid.add_theme_constant_override("h_separation", 12)
	choices_grid.add_theme_constant_override("v_separation", 8)
	vbox.add_child(choices_grid)

	continue_btn = Button.new()
	continue_btn.text = "Continue [Space / Click]"
	continue_btn.pressed.connect(_on_continue_pressed)
	vbox.add_child(continue_btn)


func load_episode_dialogue(toml_path: String = "res://data/episodes/ep01.toml") -> bool:
	var parsed: Dictionary = StoryGraph.parse_toml_file(toml_path)
	nodes_by_id.clear()
	for entry in parsed.get("dialogue_nodes", []):
		if entry is Dictionary and entry.has("id"):
			nodes_by_id[str(entry["id"])] = entry
	return not nodes_by_id.is_empty()


func start_at(node_id: String) -> void:
	if not nodes_by_id.has(node_id):
		dialogue_finished.emit()
		return
	current_id = node_id
	current_node = nodes_by_id[node_id]
	waiting_for_bandage = bool(current_node.get("requires_bandage", false))

	speaker_label.text = str(current_node.get("speaker", ""))
	subtitle_label.text = str(current_node.get("text", ""))

	if current_node.has("trigger_injury_zone"):
		injury_triggered.emit(
			str(current_node.get("trigger_injury_zone", "hand_l")),
			str(current_node.get("trigger_injury_state", "wounded")),
			float(current_node.get("trigger_bleed_rate", 0.04))
		)

	for child in choices_grid.get_children():
		child.queue_free()

	var has_choices: bool = false
	for i in range(1, 5):
		var c_text: String = str(current_node.get("choice_%d_text" % i, ""))
		if c_text.is_empty():
			continue
		has_choices = true
		var btn := Button.new()
		btn.text = "[%d] %s" % [i, c_text]
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var idx := i
		btn.pressed.connect(func(): select_choice(idx))
		choices_grid.add_child(btn)

	timer_duration = float(current_node.get("timer_sec", 0.0))
	timer_remaining = timer_duration
	timer_bar.visible = has_choices and timer_duration > 0.0
	if timer_bar.visible:
		timer_bar.max_value = timer_duration
		timer_bar.value = timer_duration

	if waiting_for_bandage:
		continue_btn.visible = false
		bandage_prompt_requested.emit()
	else:
		continue_btn.visible = not has_choices


func _process(delta: float) -> void:
	if timer_bar.visible and timer_remaining > 0.0:
		timer_remaining = maxf(0.0, timer_remaining - delta)
		timer_bar.value = timer_remaining
		if timer_remaining <= 0.0:
			select_choice(4)


func select_choice(index: int) -> void:
	var next_id: String = str(current_node.get("choice_%d_next" % index, ""))
	var flag_name: String = str(current_node.get("choice_%d_flag" % index, ""))
	var trust_target: String = str(current_node.get("choice_%d_trust_target" % index, ""))
	var trust_delta: int = int(current_node.get("choice_%d_trust_delta" % index, 0))

	var st_node: Node = get_node_or_null("/root/StoryState")
	if st_node != null:
		if not flag_name.is_empty():
			st_node.set_flag(flag_name, true)
		if not trust_target.is_empty() and trust_delta != 0:
			st_node.modify_trust(trust_target, trust_delta)

	choice_made.emit(index, flag_name)
	timer_bar.visible = false
	_advance_to(next_id)


func notify_bandaged() -> void:
	if not waiting_for_bandage:
		return
	waiting_for_bandage = false
	_advance_to(str(current_node.get("next", "")))


func _on_continue_pressed() -> void:
	_advance_to(str(current_node.get("next", "")))


func _advance_to(next_id: String) -> void:
	if next_id.is_empty() or next_id == "END_SLICE":
		visible = false
		dialogue_finished.emit()
		return
	start_at(next_id)
