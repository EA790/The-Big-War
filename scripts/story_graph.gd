class_name StoryGraph
extends RefCounted

## Loads TOML data files (including [[array_of_tables]]) and represents
## THE BIG WAR's global DBH-style Story Graph (nodes + choice edges).

var meta: Dictionary = {}
var nodes: Dictionary = {}       # id -> Dictionary
var node_order: Array[String] = []
var edges: Array[Dictionary] = []


static func parse_toml_file(res_path: String) -> Dictionary:
	var result: Dictionary = {}
	if not FileAccess.file_exists(res_path):
		push_error("StoryGraph: TOML file not found: %s" % res_path)
		return result
	var text: String = FileAccess.get_file_as_string(res_path)
	return parse_toml_text(text)


static func parse_toml_text(text: String) -> Dictionary:
	var root: Dictionary = {}
	var current_table: Dictionary = root
	var lines: PackedStringArray = text.split("\n")

	for raw_line in lines:
		var line: String = _strip_comment(raw_line).strip_edges()
		if line.is_empty():
			continue

		if line.begins_with("[[") and line.ends_with("]]"):
			var arr_key: String = line.substr(2, line.length() - 4).strip_edges()
			if not root.has(arr_key):
				root[arr_key] = []
			var entry: Dictionary = {}
			(root[arr_key] as Array).append(entry)
			current_table = entry
			continue

		if line.begins_with("[") and line.ends_with("]"):
			var sec_key: String = line.substr(1, line.length() - 2).strip_edges()
			if not root.has(sec_key):
				root[sec_key] = {}
			current_table = root[sec_key]
			continue

		var eq_idx: int = line.find("=")
		if eq_idx == -1:
			continue
		var key: String = line.substr(0, eq_idx).strip_edges()
		var val_str: String = line.substr(eq_idx + 1).strip_edges()
		current_table[key] = _parse_value(val_str)

	return root


static func _strip_comment(line: String) -> String:
	var in_quotes: bool = false
	var escaped: bool = false
	for i in range(line.length()):
		var ch: String = line[i]
		if escaped:
			escaped = false
			continue
		if ch == "\\":
			escaped = true
			continue
		if ch == "\"":
			in_quotes = not in_quotes
			continue
		if ch == "#" and not in_quotes:
			return line.substr(0, i)
	return line


static func _parse_value(val_str: String) -> Variant:
	if val_str.begins_with("\"") and val_str.ends_with("\"") and val_str.length() >= 2:
		return val_str.substr(1, val_str.length() - 2).replace("\\\"", "\"")
	if val_str == "true":
		return true
	if val_str == "false":
		return false
	if val_str.begins_with("[") and val_str.ends_with("]"):
		var inner: String = val_str.substr(1, val_str.length() - 2).strip_edges()
		var arr: Array = []
		if inner.is_empty():
			return arr
		for part in _split_array_items(inner):
			arr.append(_parse_value(part.strip_edges()))
		return arr
	if val_str.is_valid_int():
		return int(val_str)
	if val_str.is_valid_float():
		return float(val_str)
	return val_str


static func _split_array_items(inner: String) -> Array[String]:
	var items: Array[String] = []
	var buf: String = ""
	var in_quotes: bool = false
	var escaped: bool = false
	for i in range(inner.length()):
		var ch: String = inner[i]
		if escaped:
			buf += ch
			escaped = false
			continue
		if ch == "\\":
			buf += ch
			escaped = true
			continue
		if ch == "\"":
			in_quotes = not in_quotes
			buf += ch
			continue
		if ch == "," and not in_quotes:
			items.append(buf)
			buf = ""
			continue
		buf += ch
	if not buf.strip_edges().is_empty():
		items.append(buf)
	return items


func load_from_toml(res_path: String = "res://data/story_graph.toml") -> bool:
	var parsed: Dictionary = parse_toml_file(res_path)
	if parsed.is_empty():
		return false
	meta = parsed.get("meta", {})
	nodes.clear()
	node_order.clear()
	edges.clear()

	for n in parsed.get("nodes", []):
		if n is Dictionary and n.has("id"):
			var nid: String = str(n["id"])
			nodes[nid] = n
			node_order.append(nid)

	for e in parsed.get("edges", []):
		if e is Dictionary and e.has("id"):
			edges.append(e)
	return true


func get_node_by_id(node_id: String) -> Dictionary:
	return nodes.get(node_id, {})


func get_outgoing_edges(node_id: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for e in edges:
		if str(e.get("from", "")) == node_id:
			out.append(e)
	return out
