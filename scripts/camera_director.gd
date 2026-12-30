class_name CameraDirector
extends Node3D

## Movie-feel fixed cinematic camera director (Telltale-style 3/4 angles,
## establishing shots, emotional closeups, and shell-shock Dutch tilt).

@export var active_camera: Camera3D
var shots: Dictionary = {}
var current_shot: String = ""
var dolly_velocity: Vector3 = Vector3.ZERO
var trauma_tilt_rad: float = 0.0


func _ready() -> void:
	if active_camera == null:
		active_camera = Camera3D.new()
		active_camera.fov = 42.0
		active_camera.current = true
		add_child(active_camera)


func register_shot(shot_name: String, pos: Vector3, look_target: Vector3, fov_deg: float = 42.0, drift: Vector3 = Vector3.ZERO) -> void:
	shots[shot_name] = {
		"pos": pos,
		"target": look_target,
		"fov": fov_deg,
		"drift": drift,
	}


func cut_to(shot_name: String) -> bool:
	if not shots.has(shot_name) or active_camera == null:
		return false
	current_shot = shot_name
	var s: Dictionary = shots[shot_name]
	active_camera.global_position = s["pos"]
	active_camera.look_at(s["target"], Vector3.UP)
	active_camera.fov = float(s["fov"])
	dolly_velocity = s["drift"]
	return true


func set_trauma_tilt(intensity: float) -> void:
	trauma_tilt_rad = deg_to_rad(clampf(intensity, 0.0, 1.0) * 6.5)


func _process(delta: float) -> void:
	if active_camera == null or current_shot.is_empty():
		return
	if dolly_velocity.length_squared() > 0.00001:
		active_camera.global_position += dolly_velocity * delta
	active_camera.rotation.z = lerpf(active_camera.rotation.z, trauma_tilt_rad, clampf(delta * 4.0, 0.0, 1.0))
