extends SceneTree

## Headless verification test suite for THE BIG WAR (Pass 2).
## Run: godot --headless --path . --script res://tests/verify_pass2.gd

var failures: int = 0


func _assert(cond: bool, msg: String) -> void:
	if cond:
		print("  [PASS] %s" % msg)
	else:
		failures += 1
		printerr("  [FAIL] %s" % msg)


func _init() -> void:
	call_deferred("_run_tests")


func _run_tests() -> void:
	print("=== THE BIG WAR — Pass 2 Headless Verification ===")

	# 1. TOML & Data verification
	var sg := StoryGraph.new()
	_assert(sg.load_from_toml("res://data/story_graph.toml"), "StoryGraph loaded story_graph.toml")
	_assert(sg.node_order.size() >= 8, "StoryGraph has >= 8 nodes (%d)" % sg.node_order.size())
	_assert(sg.edges.size() >= 6, "StoryGraph has >= 6 choice edges (%d)" % sg.edges.size())

	var gens: Array = StoryGraph.parse_toml_file("res://data/generals.toml").get("generals", [])
	_assert(gens.size() == 6, "generals.toml has 6 fictionalized archetypes (%d)" % gens.size())

	var squads: Array = StoryGraph.parse_toml_file("res://data/squads.toml").get("squad_members", [])
	_assert(squads.size() == 24, "squads.toml has 24 named squad members (%d)" % squads.size())

	var ep01 := StoryGraph.parse_toml_file("res://data/episodes/ep01.toml")
	_assert(ep01.get("scenes", []).size() == 8, "ep01.toml has 8 scenes A-H (%d)" % ep01.get("scenes", []).size())
	_assert(ep01.get("dialogue_nodes", []).size() >= 7, "ep01.toml has vertical slice dialogue nodes")

	# 2. InjurySystem bleeding -> bandage -> WASTED -> Ep10 permadeath
	var inj := InjurySystem.new()
	root.add_child(inj)
	inj.apply_injury("hand_l", "wounded", 0.05)
	inj.step_simulation(2.0)
	_assert(inj.blood_volume < 0.95, "Bleeding reduces blood_volume (%.2f)" % inj.blood_volume)
	_assert(inj.apply_bandage("hand_l"), "Bandage stops left-hand bleeding")
	_assert(inj.active_bleed_rate == 0.0, "Active bleed rate is 0.0 after bandaging")

	var collapsed := [false, false]
	inj.protagonist_collapsed.connect(func(_id, _cause, perma):
		collapsed[0] = true
		collapsed[1] = perma
	)
	inj.apply_injury("torso", "wounded", 0.20)
	for _i in range(50):
		inj.step_simulation(0.1)
	_assert(collapsed[0], "Untreated bleeding triggers WASTED collapse")
	_assert(not collapsed[1], "Episode 1 collapse is WASTED (not permadeath)")

	# 3. AnimationPrinciples 15-principle count
	var anim := AnimationPrinciples.new()
	root.add_child(anim)
	_assert(anim.get_active_principle_count() == 15, "All 15 animation principles registered")

	# 4. SaveSystem round-trip
	var ss: Node = root.get_node_or_null("SaveSystem")
	var st: Node = root.get_node_or_null("StoryState")
	if ss != null and st != null:
		st.set_flag("verify_pass2_flag", true)
		_assert(ss.save_checkpoint("test_cp", inj.serialize(), 99), "SaveSystem wrote JSON checkpoint")
		st.flags.clear()
		var loaded: Dictionary = ss.load_checkpoint(1, 99)
		_assert(not loaded.is_empty() and st.has_flag("verify_pass2_flag"), "SaveSystem restored StoryState flag")
	else:
		_assert(false, "Autoloads SaveSystem / StoryState present")

	# 5. Scene instantiation check
	for scene_path in [
		"res://scenes/main_menu.tscn",
		"res://scenes/episode_select.tscn",
		"res://scenes/story_graph.tscn",
		"res://scenes/character_dossier.tscn",
		"res://scenes/settings.tscn",
		"res://scenes/credits.tscn",
		"res://scenes/game_ep01.tscn",
	]:
		var ps: PackedScene = load(scene_path) as PackedScene
		var inst: Node = ps.instantiate() if ps != null else null
		_assert(inst != null, "Instantiated %s" % scene_path)
		if inst != null:
			inst.free()

	inj.free()
	anim.free()
	print("=== VERIFICATION COMPLETE: failures=%d ===" % failures)
	quit(0 if failures == 0 else 1)
