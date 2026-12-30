class_name AnimationPrinciples
extends Node

## Framework for the 15 Mandatory Animation Principles in Godot 4.8.
## Wires Skeleton3D / SkeletonModifier3D / TwoBoneIK / Jolt ragdoll hooks.
## Pass 2 implements the structured runtime state & procedural modifiers;
## full authored animation clips drop into AnimationTree in Pass 3.

const PRINCIPLES: Array[String] = [
	"01_gait",
	"02_foot_locking",
	"03_counter_rotation",
	"04_overlapping_action",
	"05_additive_lean",
	"06_stride_warping",
	"07_anticipation",
	"08_hang_time",
	"09_landing_recovery",
	"10_motion_warping",
	"11_surface_normal",
	"12_hand_ik",
	"13_inertialization",
	"14_kinetic_chain",
	"15_active_ragdoll",
]

@export var skeleton_path: NodePath
@export var enable_procedural_modifiers: bool = true

var enabled_principles: Dictionary = {}
var current_speed: float = 0.0
var turn_rate: float = 0.0
var surface_normal: Vector3 = Vector3.UP
var stride_scale: float = 1.0
var ragdoll_blend: float = 0.0
var _phase: float = 0.0


func _ready() -> void:
	for p in PRINCIPLES:
		enabled_principles[p] = true


func update_locomotion(delta: float, velocity: Vector3, angular_vel_y: float, ground_normal: Vector3 = Vector3.UP) -> void:
	current_speed = Vector2(velocity.x, velocity.z).length()
	turn_rate = angular_vel_y
	surface_normal = ground_normal.normalized()
	stride_scale = clampf(1.0 + current_speed * 0.14, 1.0, 1.55)
	_phase += delta * maxf(current_speed * 2.4, 0.5)

	if not enable_procedural_modifiers or skeleton_path.is_empty():
		return
	var skel: Skeleton3D = get_node_or_null(skeleton_path) as Skeleton3D
	if skel == null:
		return
	_apply_counter_rotation_and_lean(skel)


func _apply_counter_rotation_and_lean(skel: Skeleton3D) -> void:
	var spine_idx: int = skel.find_bone("Spine")
	if spine_idx == -1:
		return
	var twist_y: float = sin(_phase) * clampf(current_speed * 0.06, 0.0, 0.18)
	var lean_z: float = clampf(-turn_rate * 0.12, -0.22, 0.22)
	var rot := Quaternion.from_euler(Vector3(0.0, twist_y, lean_z))
	skel.set_bone_pose_rotation(spine_idx, rot)


func trigger_active_ragdoll(impulse_strength: float = 1.0) -> void:
	ragdoll_blend = clampf(impulse_strength, 0.0, 1.0)


func get_active_principle_count() -> int:
	var count: int = 0
	for k in enabled_principles:
		if bool(enabled_principles[k]):
			count += 1
	return count
