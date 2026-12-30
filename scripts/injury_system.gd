class_name InjurySystem
extends Node

## Realistic 12-zone body-state injury system (NO HP BAR).
## Tracks bleeding, bandaging, fractures, lost limbs/eyes, concussion,
## trench foot, shell shock, Story Graph flag sync, and collapse -> WASTED.

signal injury_applied(protagonist_id: String, zone: String, new_state: String, bleed_rate: float)
signal bleeding_stopped(protagonist_id: String, zone: String)
signal blood_volume_changed(blood_volume: float, bleed_rate: float)
signal protagonist_collapsed(protagonist_id: String, cause_of_death: String, is_permadeath: bool)

const ZONES: Array[String] = [
	"head", "eyes", "neck", "torso",
	"arm_l", "arm_r", "hand_l", "hand_r",
	"leg_l", "leg_r", "foot_l", "foot_r",
]
const VALID_STATES: Array[String] = ["healthy", "wounded", "broken", "lost"]
const LETHAL_IF_LOST: Array[String] = ["head", "neck", "torso"]

@export var protagonist_id: String = "lukas_bauer"

var blood_volume: float = 1.0          # 1.0 full -> <= 0.25 collapse
var active_bleed_rate: float = 0.0     # per second
var concussion_timer: float = 0.0
var trench_foot_stage: int = 0
var trauma_level: int = 0              # 0..3 (shell shock)
var bandages_remaining: int = 2
var splints_remaining: int = 1
var is_collapsed: bool = false

var zones: Dictionary = {}
var zone_bandaged: Dictionary = {}


func _ready() -> void:
	reset_healthy()


func reset_healthy() -> void:
	blood_volume = 1.0
	active_bleed_rate = 0.0
	concussion_timer = 0.0
	trench_foot_stage = 0
	trauma_level = 0
	bandages_remaining = 2
	splints_remaining = 1
	is_collapsed = false
	zones.clear()
	zone_bandaged.clear()
	for z in ZONES:
		zones[z] = "healthy"
		zone_bandaged[z] = false


func _process(delta: float) -> void:
	step_simulation(delta)


func step_simulation(delta: float) -> void:
	if is_collapsed:
		return
	if concussion_timer > 0.0:
		concussion_timer = maxf(0.0, concussion_timer - delta)
	if active_bleed_rate > 0.0:
		blood_volume = maxf(0.0, blood_volume - active_bleed_rate * delta)
		blood_volume_changed.emit(blood_volume, active_bleed_rate)
		if blood_volume <= 0.25:
			_trigger_collapse("Untreated arterial bleeding")


func apply_injury(zone: String, new_state: String, bleed_delta: float = 0.0) -> void:
	if is_collapsed:
		return
	if not ZONES.has(zone) or not VALID_STATES.has(new_state):
		push_warning("InjurySystem: invalid zone/state %s / %s" % [zone, new_state])
		return

	zones[zone] = new_state
	zone_bandaged[zone] = false
	if bleed_delta > 0.0:
		active_bleed_rate = clampf(active_bleed_rate + bleed_delta, 0.0, 0.25)

	_sync_story_flags(zone, new_state)
	injury_applied.emit(protagonist_id, zone, new_state, active_bleed_rate)
	blood_volume_changed.emit(blood_volume, active_bleed_rate)

	if new_state == "lost" and LETHAL_IF_LOST.has(zone):
		_trigger_collapse("Catastrophic %s trauma" % zone)
		return

	var severe_count: int = 0
	for z in ZONES:
		var st: String = str(zones.get(z, "healthy"))
		if st == "broken" or st == "lost":
			severe_count += 1
	if severe_count >= 3:
		_trigger_collapse("Multiple stacked severe traumas")


func apply_bandage(zone: String = "") -> bool:
	if is_collapsed or bandages_remaining <= 0 or active_bleed_rate <= 0.0:
		return false
	var target_zone: String = zone
	if target_zone.is_empty():
		for z in ZONES:
			if str(zones.get(z, "healthy")) != "healthy" and not bool(zone_bandaged.get(z, false)):
				target_zone = z
				break
	if target_zone.is_empty():
		return false

	bandages_remaining -= 1
	zone_bandaged[target_zone] = true
	active_bleed_rate = 0.0
	bleeding_stopped.emit(protagonist_id, target_zone)
	blood_volume_changed.emit(blood_volume, active_bleed_rate)
	if Engine.has_singleton("StoryState") or get_tree() != null:
		var st_node: Node = get_node_or_null("/root/StoryState")
		if st_node != null:
			st_node.set_flag("inj_%s_%s_bandaged" % [protagonist_id, target_zone], true)
	return true


func get_movement_speed_multiplier() -> float:
	if str(zones.get("leg_l")) == "lost" or str(zones.get("leg_r")) == "lost":
		return 0.0
	if str(zones.get("leg_l")) == "broken" or str(zones.get("leg_r")) == "broken":
		return 0.35
	if trench_foot_stage >= 2:
		return 0.72
	return 1.0


func get_reload_speed_multiplier() -> float:
	if str(zones.get("hand_l")) in ["broken", "lost"] or str(zones.get("hand_r")) in ["broken", "lost"]:
		return 0.55
	if str(zones.get("hand_l")) == "wounded" or str(zones.get("hand_r")) == "wounded":
		return 0.80
	return 1.0


func _sync_story_flags(zone: String, new_state: String) -> void:
	var st_node: Node = get_node_or_null("/root/StoryState")
	if st_node == null:
		return
	if zone in ["hand_l", "hand_r"] and new_state != "healthy":
		st_node.set_flag("inj_%s_hand_damaged" % protagonist_id, true)
	if zone in ["leg_l", "leg_r"] and new_state in ["broken", "lost"]:
		st_node.set_flag("inj_%s_limping" % protagonist_id, true)
	if zone == "eyes" and new_state == "lost":
		st_node.set_flag("inj_%s_lost_eye" % protagonist_id, true)


func _trigger_collapse(cause: String) -> void:
	if is_collapsed:
		return
	is_collapsed = true
	var perma: bool = false
	var st_node: Node = get_node_or_null("/root/StoryState")
	if st_node != null:
		perma = st_node.is_permadeath_episode()
		if perma:
			st_node.record_permadeath(protagonist_id, cause)
	protagonist_collapsed.emit(protagonist_id, cause, perma)


func serialize() -> Dictionary:
	return {
		"protagonist_id": protagonist_id,
		"blood_volume": blood_volume,
		"active_bleed_rate": active_bleed_rate,
		"concussion_timer": concussion_timer,
		"trench_foot_stage": trench_foot_stage,
		"trauma_level": trauma_level,
		"bandages_remaining": bandages_remaining,
		"splints_remaining": splints_remaining,
		"zones": zones.duplicate(true),
		"zone_bandaged": zone_bandaged.duplicate(true),
	}
