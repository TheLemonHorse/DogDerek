const std = @import("std");

pub const GlyphContext = struct {
    x: u32,
    y: u32,
    codepoint: u21,
};

pub const GlyphResult = struct {
    x_offset: i32 = 0,
    y_offset: i32 = 0,
};

pub fn applyGlyphEffects(ctx: GlyphContext) GlyphResult {
    var result: GlyphResult = .{};

    // First prototype effect:
    // alternate glyphs move vertically.
    if (ctx.x % 2 == 0) {
        result.y_offset += 4;
    }

    return result;
}
