void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    vec2 pixel = 1.0 / iResolution.xy;

    // Sharp image entering the bloom pair.
    vec4 original = texture(EFFECT_SOURCE, uv);

    vec3 blur = vec3(0.0);
    float total_weight = 0.0;

    for (int i = -10; i <= 10; ++i) {
        float y = float(i) / 10.0;

        float narrow =
            exp(-y * y / max({{falloff}}, 0.001));

        float wide =
            exp(
                -y * y /
                max({{falloff}} * {{spread}}, 0.001)
            );

        float weight = mix(
            narrow,
            wide,
            {{softness}}
        );

        vec2 offset = vec2(
            0.0,
            y * {{radius}} * pixel.y
        );

        blur +=
            texture(EFFECT_INPUT, uv + offset).rgb *
            weight;

        total_weight += weight;
    }

    blur /= max(total_weight, 0.0001);

    vec3 result =
        original.rgb +
        blur * {{intensity}};

    fragColor = vec4(
        result,
        original.a
    );
}