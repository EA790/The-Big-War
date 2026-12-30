extends Node3D

## Episode 1 Playable Vertical Slice (Scene H — Western Front Trench):
## - Loads Lukas Bauer + French WW1 Trench + Gewehr 98 (glTF 2.0) with cel-outline shaders
## - Fixed cinematic Telltale-style 3/4 camera via CameraDirector
## - Dialogue + 4 choices from data/episodes/ep01.toml
## - Shrapnel bleeding left hand -> [H] Bandage prompt -> WASTED if untreated
## - Minimal movie-feel HUD (letterbox, subtitles, diegetic bandage prompt, crimson vignette)

var camera_director: CameraDirector
var injury_system: InjurySystem
var anim_principles: AnimationPrinciples
var dialogue_ui: DialogueSystem
var wasted_screen: WastedScreen

var bleed_vignette: ColorRect
var prompt_label: Label
var hud_layer: CanvasLayer
var cel_shader: Shader
var outline_shader: Shader


func _ready() -> void:
	cel_shader = load("res://assets/shaders/cel_surface.gdshader")
	outline_shader = load("res://assets/shaders/ink_outline.gdshader")

	_setup_lighting_and_world()
	_load_vertical_slice_assets()
	_setup_systems()
	_setup_minimal_hud()

	dialogue_ui.load_episode_dialogue("res://data/episodes/ep01.toml")
	dialogue_ui.start_at("vs_01")
	SaveSystem.save_checkpoint("ep01_scene_h_start", injury_system.serialize())


func _setup_lighting_and_world() -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42.0, 32.0, 0.0)
	sun.light_color = Color(0.86, 0.83, 0.76)
	sun.light_energy = 1.25
	sun.shadow_enabled = true
	add_child(sun)

	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.28, 0.27, 0.25)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.42, 0.40, 0.37)
	env.ambient_light_energy = 0.55
	env.fog_enabled = true
	env.fog_light_color = Color(0.32, 0.30, 0.28)
	env.fog_density = 0.025

	var world_env := WorldEnvironment.new()
	world_env.environment = env
	add_child(world_env)


func _load_vertical_slice_assets() -> void:
	_spawn_glb("Trench", "res://assets/environments/french_trench_lod0.glb", Vector3.ZERO, Vector3.ZERO)
	var lukas_path := "res://assets/characters/lukas_patchC.glb" if ResourceLoader.exists("res://assets/characters/lukas_patchC.glb") else "res://assets/characters/lukas_final.glb"
	var lukas_root: Node3D = _spawn_glb("LukasBauer", lukas_path, Vector3(0.0, 0.05, 0.0), Vector3.ZERO)
	_spawn_glb("Gewehr98", "res://assets/weapons/gewehr_98_lod0.glb", Vector3(0.28, 1.05, 0.18), Vector3(0.0, 15.0, -20.0))

	anim_principles = AnimationPrinciples.new()
	if lukas_root != null:
		var skel := _find_skeleton(lukas_root)
		if skel != null:
			anim_principles.skeleton_path = skel.get_path()
	add_child(anim_principles)


func _spawn_glb(node_name: String, res_path: String, pos: Vector3, rot_deg: Vector3) -> Node3D:
	if not ResourceLoader.exists(res_path):
		push_warning("GameEp01: asset not found yet: %s" % res_path)
		return null
	var packed: PackedScene = load(res_path) as PackedScene
	if packed == null:
		push_warning("GameEp01: failed to load PackedScene: %s" % res_path)
		return null
	var inst: Node3D = packed.instantiate() as Node3D
	if inst == null:
		return null
	inst.name = node_name
	inst.position = pos
	inst.rotation_degrees = rot_deg
	add_child(inst)
	_apply_cel_outline_recursive(inst)
	return inst


func _apply_cel_outline_recursive(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh != null and cel_shader != null and outline_shader != null:
			var outline_mat := ShaderMaterial.new()
			outline_mat.shader = outline_shader
			for s in range(mi.mesh.get_surface_count()):
				var orig := mi.get_active_material(s)
				var cel_mat := ShaderMaterial.new()
				cel_mat.shader = cel_shader
				if orig is StandardMaterial3D:
					var std := orig as StandardMaterial3D
					cel_mat.set_shader_parameter("albedo_tint", std.albedo_color)
					if std.albedo_texture != null:
						cel_mat.set_shader_parameter("albedo_tex", std.albedo_texture)
						cel_mat.set_shader_parameter("use_albedo_tex", true)
					else:
						cel_mat.set_shader_parameter("use_albedo_tex", false)
				else:
					cel_mat.set_shader_parameter("use_albedo_tex", false)
				cel_mat.next_pass = outline_mat
				mi.set_surface_override_material(s, cel_mat)
	for child in node.get_children():
		_apply_cel_outline_recursive(child)


func _find_skeleton(node: Node) -> Skeleton3D:
	if node is Skeleton3D:
		return node as Skeleton3D
	for child in node.get_children():
		var found := _find_skeleton(child)
		if found != null:
			return found
	return null


func _setup_systems() -> void:
	camera_director = CameraDirector.new()
	add_child(camera_director)
	camera_director.register_shot("trench_34", Vector3(2.4, 1.85, 2.8), Vector3(0.0, 1.25, 0.0), 40.0, Vector3(0.0, 0.0, -0.02))
	camera_director.register_shot("lukas_closeup", Vector3(0.95, 1.62, 1.35), Vector3(0.0, 1.48, 0.0), 32.0)
	camera_director.cut_to("trench_34")

	injury_system = InjurySystem.new()
	injury_system.protagonist_id = "lukas_bauer"
	add_child(injury_system)
	injury_system.blood_volume_changed.connect(_on_blood_volume_changed)
	injury_system.protagonist_collapsed.connect(_on_protagonist_collapsed)


func _setup_minimal_hud() -> void:
	hud_layer = CanvasLayer.new()
	add_child(hud_layer)

	# Crimson bleeding vignette (subtle, alpha scales with blood loss; NO HP bar)
	bleed_vignette = ColorRect.new()
	bleed_vignette.set_anchors_preset(Control.PRESET_FULL_RECT)
	bleed_vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bleed_vignette.color = Color(0.55, 0.05, 0.05, 0.0)
	hud_layer.add_child(bleed_vignette)

	# Cinematic letterbox bars
	var top_bar := ColorRect.new()
	top_bar.set_anchors_preset(Control.PRESET_TOP_WIDE)
	top_bar.offset_bottom = 48
	top_bar.color = Color(0.03, 0.03, 0.03, 1.0)
	hud_layer.add_child(top_bar)

	var bot_bar := ColorRect.new()
	bot_bar.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bot_bar.offset_top = -48
	bot_bar.color = Color(0.03, 0.03, 0.03, 1.0)
	hud_layer.add_child(bot_bar)

	# Diegetic bandage interaction prompt (hidden until bleeding)
	prompt_label = Label.new()
	prompt_label.set_anchors_preset(Control.PRESET_CENTER_TOP)
	prompt_label.offset_top = 68
	prompt_label.offset_left = -220
	prompt_label.offset_right = 220
	prompt_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	prompt_label.add_theme_color_override("font_color", Color(0.95, 0.78, 0.78))
	prompt_label.text = "[H] Apply Field Bandage (Left Hand Bleeding)"
	prompt_label.visible = false
	hud_layer.add_child(prompt_label)

	dialogue_ui = DialogueSystem.new()
	dialogue_ui.injury_triggered.connect(_on_dialogue_injury_triggered)
	dialogue_ui.bandage_prompt_requested.connect(func(): prompt_label.visible = true)
	hud_layer.add_child(dialogue_ui)

	wasted_screen = WastedScreen.new()
	wasted_screen.continue_next_part.connect(func(): get_tree().change_scene_to_file("res://scenes/episode_select.tscn"))
	wasted_screen.replay_chapter.connect(func(): get_tree().reload_current_scene())
	wasted_screen.exit_to_menu.connect(func(): get_tree().change_scene_to_file("res://scenes/main_menu.tscn"))
	hud_layer.add_child(wasted_screen)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("bandage"):
		if injury_system.apply_bandage("hand_l"):
			prompt_label.visible = false
			camera_director.set_trauma_tilt(0.0)
			dialogue_ui.notify_bandaged()
			SaveSystem.save_checkpoint("ep01_scene_h_bandaged", injury_system.serialize())
	elif event.is_action_pressed("pause_menu"):
		get_tree().change_scene_to_file("res://scenes/main_menu.tscn")


func _on_dialogue_injury_triggered(zone: String, state: String, bleed_rate: float) -> void:
	camera_director.cut_to("lukas_closeup")
	camera_director.set_trauma_tilt(0.65)
	injury_system.apply_injury(zone, state, bleed_rate)


func _on_blood_volume_changed(blood_vol: float, _bleed_rate: float) -> void:
	var severity: float = clampf((1.0 - blood_vol) / 0.75, 0.0, 1.0)
	bleed_vignette.color = Color(0.55, 0.05, 0.05, severity * 0.42)


func _on_protagonist_collapsed(pid: String, cause: String, is_permadeath: bool) -> void:
	prompt_label.visible = false
	dialogue_ui.visible = false
	wasted_screen.show_death(pid.replace("_", " ").capitalize(), cause, is_permadeath)
