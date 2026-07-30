void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;

    float px = {{offset}} / iResolution.x;

    vec4 center = texture(iChannel0, uv);

    float r = texture(
        iChannel0,
        uv + vec2(px, 0.0)
    ).r;

    float g = center.g;

    float b = texture(
        iChannel0,
        uv - vec2(px, 0.0)
    ).b;

    fragColor = vec4(
        r,
        g,
        b,
        center.a
    );
}