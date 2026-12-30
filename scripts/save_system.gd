extends Node

## Autoload JSON Save/Load system (per season + checkpoint snapshots).

const SAVE_DIR: String = "user://saves"


func get_save_path(season_num: int = 1, slot: int = 1) -> String:
	return "%s/season_%d_slot_%d.json" % [SAVE_DIR, season_num, slot]


func has_save(season_num: int = 1, slot: int = 1) -> bool:
	return FileAccess.file_exists(get_save_path(season_num, slot))


func save_checkpoint(checkpoint_id: String, injury_snapshot: Dictionary = {}, slot: int = 1) -> bool:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(SAVE_DIR))
	var payload: Dictionary = {
		"version": 1,
		"timestamp_unix": Time.get_unix_time_from_system(),
		"checkpoint_id": checkpoint_id,
		"story_state": StoryState.serialize(),
		"injury_state": injury_snapshot,
	}
	var path: String = get_save_path(StoryState.season, slot)
	var f: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		push_error("SaveSystem: failed to open %s for writing" % path)
		return false
	f.store_string(JSON.stringify(payload, "\t"))
	f.close()
	return true


func load_checkpoint(season_num: int = 1, slot: int = 1) -> Dictionary:
	var path: String = get_save_path(season_num, slot)
	if not FileAccess.file_exists(path):
		return {}
	var raw: String = FileAccess.get_file_as_string(path)
	var parsed: Variant = JSON.parse_string(raw)
	if not (parsed is Dictionary):
		push_error("SaveSystem: corrupted JSON in %s" % path)
		return {}
	var data: Dictionary = parsed
	if data.has("story_state") and data["story_state"] is Dictionary:
		StoryState.deserialize(data["story_state"])
	return data
