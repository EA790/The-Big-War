class_name WastedScreen
extends Control

## WASTED death screen: crimson vignette, cause of death, Continue (advances to
## next protagonist/part in Ep 1-9), Replay Chapter, Replay Episode, Exit to Menu.
## In Episode 10, displays PERMADEATH with no Continue button.

signal continue_next_part()
signal replay_chapter()
signal exit_to_menu()

var title_label: Label
var cause_label: Label
var rule_label: Label
var continue_btn: Button
var replay_btn: Button
var exit_btn: Button


func _ready() -> void:
	_build_ui()
	visible = false


func _build_ui() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)

	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0.28, 0.04, 0.04, 0.88)
	add_child(bg)

	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(center)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 16)
	center.add_child(vbox)

	title_label = Label.new()
	title_label.text = "WASTED"
	title_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title_label.add_theme_font_size_override("font_size", 72)
	title_label.add_theme_color_override("font_color", Color(0.82, 0.19, 0.20))
	vbox.add_child(title_label)

	cause_label = Label.new()
	cause_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	cause_label.add_theme_color_override("font_color", Color(0.92, 0.89, 0.83))
	vbox.add_child(cause_label)

	rule_label = Label.new()
	rule_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	rule_label.add_theme_color_override("font_color", Color(0.75, 0.70, 0.62))
	vbox.add_child(rule_label)

	var btn_row := HBoxContainer.new()
	btn_row.alignment = BoxContainer.ALIGNMENT_CENTER
	btn_row.add_theme_constant_override("separation", 16)
	vbox.add_child(btn_row)

	continue_btn = Button.new()
	continue_btn.text = "Continue (Next Protagonist)"
	continue_btn.pressed.connect(func(): continue_next_part.emit())
	btn_row.add_child(continue_btn)

	replay_btn = Button.new()
	replay_btn.text = "Replay Chapter"
	replay_btn.pressed.connect(func(): replay_chapter.emit())
	btn_row.add_child(replay_btn)

	exit_btn = Button.new()
	exit_btn.text = "Exit to Menu"
	exit_btn.pressed.connect(func(): exit_to_menu.emit())
	btn_row.add_child(exit_btn)


func show_death(protagonist_name: String, cause: String, is_permadeath: bool) -> void:
	visible = true
	cause_label.text = "%s — %s" % [protagonist_name, cause]
	if is_permadeath:
		title_label.text = "PERMADEATH"
		rule_label.text = "The story ends here. This loss carries directly into Season 2."
		continue_btn.visible = false
	else:
		title_label.text = "WASTED"
		rule_label.text = "Continue advances to the next protagonist/part. Replay restarts this chapter."
		continue_btn.visible = true
