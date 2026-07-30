vec3 hsv2rgb(vec3 c) {
    vec3 p = abs(fract(c.xxx + vec3(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0);
    return c.z * mix(vec3(1.0), clamp(p - 1.0, 0.0, 1.0), c.y);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    vec4 c = texture(iChannel0, uv);

    // Broad "purple/magenta-ish" detector.
    float magenta_strength =
        max(0.0, min(c.r, c.b) - c.g);

    if (magenta_strength > 0.08) {
        float hue = fract(iTime * {{speed}} + uv.y * {{frequency}} + uv.x * 10.0);

        vec3 rainbow = hsv2rgb(vec3(hue, 1.0, 1.0));

        // Preserve some of the original brightness so antialiased edges stay smooth.
        float brightness = max(c.r, max(c.g, c.b));

        fragColor = vec4(rainbow * brightness, c.a);
    } else {
        fragColor = c;
    }
}
