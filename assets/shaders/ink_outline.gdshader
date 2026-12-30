shader_type spatial;
render_mode cull_front, unshaded, depth_draw_opaque;

uniform vec4 outline_color : source_color = vec4(0.078, 0.074, 0.066, 1.0);
uniform float outline_width : hint_range(0.0005, 0.015) = 0.0032;

void vertex() {
	float dist = length((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
	float scaled_width = clamp(outline_width * (0.65 + dist * 0.12), outline_width * 0.5, outline_width * 2.2);
	VERTEX += normalize(NORMAL) * scaled_width;
}

void fragment() {
	ALBEDO = outline_color.rgb;
}
