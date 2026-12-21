from direct.filter.FilterManager import FilterManager
from panda3d.core import FrameBufferProperties, SamplerState, Shader, Texture

VERTEX = """#version 150
uniform mat4 p3d_ModelViewProjectionMatrix;
in vec4 p3d_Vertex;
in vec2 p3d_MultiTexCoord0;
out vec2 uv;
void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    uv = p3d_MultiTexCoord0;
}
"""

# Keeps only the glowing pixels (sun_shader marks them with alpha 0) and smears them sideways.
SIDEWAYS = """#version 150
uniform sampler2D picture;
in vec2 uv;
out vec4 result;
void main() {
    float pixel = 1.0 / textureSize(picture, 0).x;
    vec3 sum = vec3(0);
    float weights = 0.0;
    for (int i = -8; i <= 8; i++) {
        float weight = exp(-i * i / 24.0);
        vec4 here = texture(picture, uv + vec2(i * 3.0 * pixel, 0));
        sum += here.rgb * clamp(1.0 - 2.0 * here.a, 0.0, 1.0) * weight;
        weights += weight;
    }
    result = vec4(sum / weights, 1);
}
"""

# Smears the result up and down, which turns the lines into soft blobs.
UPWARDS = """#version 150
uniform sampler2D picture;
in vec2 uv;
out vec4 result;
void main() {
    float pixel = 1.0 / textureSize(picture, 0).y;
    vec3 sum = vec3(0);
    float weights = 0.0;
    for (int i = -8; i <= 8; i++) {
        float weight = exp(-i * i / 24.0);
        sum += texture(picture, uv + vec2(0, i * 0.75 * pixel)).rgb * weight;
        weights += weight;
    }
    result = vec4(sum / weights, 1);
}
"""

# Adds the soft blobs on top of the normal picture, less where it is already bright.
COMBINE = """#version 150
uniform sampler2D picture;
uniform sampler2D blobs;
in vec2 uv;
out vec4 result;
void main() {
    vec3 scene = texture(picture, uv).rgb;
    result = vec4(scene + 0.9 * texture(blobs, uv).rgb * (1.0 - 0.8 * scene), 1);
}
"""


def smooth_texture():
    texture = Texture()
    texture.set_minfilter(SamplerState.FT_linear)
    texture.set_wrap_u(SamplerState.WM_clamp)
    texture.set_wrap_v(SamplerState.WM_clamp)
    return texture


def add_glow(window, camera):
    """Draw the scene into a picture first, so lamps and neon can spill light around them.

    The blur works on a picture 4 times smaller, which makes it 16 times cheaper.
    """
    manager = FilterManager(window, camera)
    picture, lines, blobs = smooth_texture(), smooth_texture(), smooth_texture()
    properties = FrameBufferProperties()
    properties.set_rgba_bits(8, 8, 8, 8)
    properties.set_multisamples(4)          # smooth edges
    screen = manager.render_scene_into(colortex=picture, fbprops=properties)
    sideways = manager.render_quad_into(div=4, colortex=lines)
    upwards = manager.render_quad_into(div=4, colortex=blobs)

    for quad, code, source in ((sideways, SIDEWAYS, picture), (upwards, UPWARDS, lines), (screen, COMBINE, picture)):
        quad.set_shader(Shader.make(Shader.SL_GLSL, VERTEX, code))
        quad.set_shader_input("picture", source)
    screen.set_shader_input("blobs", blobs)
    return manager
