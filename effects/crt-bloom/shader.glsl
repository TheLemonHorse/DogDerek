void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    vec2 px = 1.0 / iResolution.xy;

    vec4 source = texture(iChannel0, uv);

    float bloomRadius = {{radius}};
    float bloomFalloff = {{falloff}};
    float bloomIntensity = {{intensity}};

    vec3 bloom = vec3(0.0);
    float totalWeight = 0.0;

    // Compile-time loop bound stays fixed.
    // Runtime radius decides which samples actually contribute.
    for (int x = -20; x <= 20; x++) {
        for (int y = -20; y <= 20; y++) {
            if (x == 0 && y == 0)
                continue;

            vec2 offset = vec2(float(x), float(y));
            float dist = length(offset);

            if (dist > bloomRadius)
                continue;

            float weight =
                1.0 / (1.0 + dist * bloomFalloff);

            vec3 sampleColor =
                texture(iChannel0, uv + offset * px).rgb;

            float brightness =
                max(sampleColor.r,
                    max(sampleColor.g, sampleColor.b));

            bloom +=
                sampleColor *
                brightness *
                weight;

            totalWeight += weight;
        }
    }

    if (totalWeight > 0.0)
        bloom /= totalWeight;

    vec3 result =
        source.rgb +
        bloom * bloomIntensity;

    fragColor = vec4(result, source.a);
}
