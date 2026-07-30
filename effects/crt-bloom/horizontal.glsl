void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    vec2 pixel = 1.0 / iResolution.xy;

    vec3 bloom = vec3(0.0);
    float total_weight = 0.0;

    for (int i = -10; i <= 10; ++i) {
        float x = float(i) / 10.0;

        float narrow =
            exp(-x * x / max({{falloff}}, 0.001));

        float wide =
            exp(
                -x * x /
                max({{falloff}} * {{spread}}, 0.001)
            );

        float weight = mix(
            narrow,
            wide,
            {{softness}}
        );

        vec2 offset = vec2(
            x * {{radius}} * pixel.x,
            0.0
        );

        vec3 sample_color =
            texture(EFFECT_INPUT, uv + offset).rgb;

        float brightness = max(
            sample_color.r,
            max(sample_color.g, sample_color.b)
        );

        // Soft-knee bright extraction.
        // Threshold chooses where bloom begins.
        float knee = 0.25;

        float bright_mask = smoothstep(
            {{threshold}},
            min({{threshold}} + knee, 1.0),
            brightness
        );

        bloom +=
            sample_color *
            bright_mask *
            weight;

        total_weight += weight;
    }

    bloom /= max(total_weight, 0.0001);

    fragColor = vec4(bloom, 1.0);
}