shader_type spatial;
render_mode diffuse_toon, specular_toon, cull_back;

uniform vec4 albedo_tint : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform bool use_albedo_tex = true;
uniform float band_mid : hint_range(0.0, 1.0) = 0.45;
uniform float band_shadow : hint_range(0.0, 1.0) = 0.12;
uniform float band_feather : hint_range(0.005, 0.15) = 0.04;
uniform vec3 shadow_tint : source_color = vec3(0.24, 0.21, 0.19);
uniform vec3 rim_color : source_color = vec3(0.75, 0.78, 0.80);
uniform float rim_strength : hint_range(0.0, 0.6) = 0.26;
uniform float roughness_val : hint_range(0.2, 1.0) = 0.85;

void fragment() {
	vec3 base_col = albedo_tint.rgb;
	if (use_albedo_tex) {
		base_col *= texture(albedo_tex, UV).rgb;
	}
	ALBEDO = base_col;
	ROUGHNESS = roughness_val;
	METALLIC = 0.05;
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	float mid_step = smoothstep(band_mid - band_feather, band_mid + band_feather, ndl);
	float dark_step = smoothstep(band_shadow - band_feather, band_shadow + band_feather, ndl);
	float cel = mix(0.22, mix(0.62, 1.0, mid_step), dark_step);
	vec3 lit_tint = mix(shadow_tint, vec3(1.0), cel);
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.2) * rim_strength * max(ndl + 0.3, 0.0);
	DIFFUSE_LIGHT += ALBEDO * LIGHT_COLOR * ATTENUATION * lit_tint + rim_color * rim * ATTENUATION;
}
