extends Node

## Autoload singleton managing Season 1/2 narrative state, Story Graph,
## relationship trust, flags, generals/squads metadata, and permadeath records.

signal flag_changed(flag_name: String, value: Variant)
signal trust_changed(target_id: String, new_value: int)
signal node_unlocked(node_id: String)

var season: int = 1
var current_episode: int = 1
var current_chapter: String = "H"
var current_protagonist: String = "lukas_bauer"

var graph: StoryGraph = StoryGraph.new()
var flags: Dictionary = {}
var trust: Dictionary = {}
var unlocked_nodes: Dictionary = {}
var visited_edges: Dictionary = {}
var dead_protagonists: Dictionary = {}  # protagonist_id -> cause (Ep 10 permadeath)

var characters_data: Dictionary = {}
var generals_data: Array = []
var squads_data: Array = []
var weapons_data: Array = []


func _ready() -> void:
	load_all_data()


func load_all_data() -> void:
	graph.load_from_toml("res://data/story_graph.toml")
	for nid in graph.node_order:
		var node: Dictionary = graph.get_node_by_id(nid)
		if bool(node.get("unlocked_by_default", false)):
			unlocked_nodes[nid] = true

	var gen_toml: Dictionary = StoryGraph.parse_toml_file("res://data/generals.toml")
	generals_data = gen_toml.get("generals", [])

	var sq_toml: Dictionary = StoryGraph.parse_toml_file("res://data/squads.toml")
	squads_data = sq_toml.get("squad_members", [])
	for member in squads_data:
		if member is Dictionary and member.has("id"):
			var mid: String = str(member["id"])
			if not trust.has(mid):
				trust[mid] = int(member.get("initial_trust", 50))

	var weap_toml: Dictionary = StoryGraph.parse_toml_file("res://data/weapons.toml")
	weapons_data = weap_toml.get("weapons", [])

	characters_data.clear()
	for cid in ["lukas_bauer", "oliver_hargreaves", "emile_laurent", "marco_bellini", "jack_whitfield", "sasha_volkov"]:
		var path: String = "res://data/characters/%s.toml" % cid
		if FileAccess.file_exists(path):
			characters_data[cid] = StoryGraph.parse_toml_file(path)


func set_flag(flag_name: String, value: Variant = true) -> void:
	if flag_name.is_empty():
		return
	flags[flag_name] = value
	flag_changed.emit(flag_name, value)


func has_flag(flag_name: String) -> bool:
	return bool(flags.get(flag_name, false))


func modify_trust(target_id: String, delta: int) -> void:
	if target_id.is_empty():
		return
	var current: int = int(trust.get(target_id, 50))
	var updated: int = clampi(current + delta, 0, 100)
	trust[target_id] = updated
	trust_changed.emit(target_id, updated)


func unlock_node(node_id: String) -> void:
	if not unlocked_nodes.get(node_id, false):
		unlocked_nodes[node_id] = true
		node_unlocked.emit(node_id)


func record_edge(edge_id: String) -> void:
	visited_edges[edge_id] = true


func record_permadeath(protagonist_id: String, cause: String) -> void:
	dead_protagonists[protagonist_id] = cause
	set_flag("permadeath_%s" % protagonist_id, true)


func is_permadeath_episode() -> bool:
	return current_episode >= 10


func reset_for_new_game(target_season: int = 1) -> void:
	season = target_season
	current_episode = 1
	current_chapter = "A"
	current_protagonist = "lukas_bauer"
	flags.clear()
	visited_edges.clear()
	dead_protagonists.clear()
	unlocked_nodes.clear()
	load_all_data()


func serialize() -> Dictionary:
	return {
		"season": season,
		"current_episode": current_episode,
		"current_chapter": current_chapter,
		"current_protagonist": current_protagonist,
		"flags": flags.duplicate(true),
		"trust": trust.duplicate(true),
		"unlocked_nodes": unlocked_nodes.duplicate(true),
		"visited_edges": visited_edges.duplicate(true),
		"dead_protagonists": dead_protagonists.duplicate(true),
	}


func deserialize(data: Dictionary) -> void:
	season = int(data.get("season", 1))
	current_episode = int(data.get("current_episode", 1))
	current_chapter = str(data.get("current_chapter", "A"))
	current_protagonist = str(data.get("current_protagonist", "lukas_bauer"))
	flags = data.get("flags", {}).duplicate(true)
	trust = data.get("trust", {}).duplicate(true)
	unlocked_nodes = data.get("unlocked_nodes", {}).duplicate(true)
	visited_edges = data.get("visited_edges", {}).duplicate(true)
	dead_protagonists = data.get("dead_protagonists", {}).duplicate(true)
