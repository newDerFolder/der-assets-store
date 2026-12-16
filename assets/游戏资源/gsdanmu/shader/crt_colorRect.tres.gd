extends ColorRect

func _ready() -> void:
	material.set_shader_parameter("crt_scan_line_color",GameData.crtShader_crt_scan_line_color)
	material.set_shader_parameter("aperture_grille_rate",GameData.crtShader_aperture_grille_rate)
	material.set_shader_parameter("rf_switch_esque_blur",GameData.crtShader_rf_switch_esque_blur)
	material.set_shader_parameter("white_noise_rate",GameData.crtShader_white_noise_rate)
