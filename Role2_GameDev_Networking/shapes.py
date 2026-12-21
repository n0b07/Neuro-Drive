import math

from panda3d.core import TransparencyAttrib
from ursina import Mesh, Shader, color


class ShapeBuilder:
    """Collects simple coloured shapes and joins them into large meshes.

    Drawing a few big meshes is much faster than drawing thousands of small ones.
    With a tile size the world is split into square pieces, so the graphics card
    can skip the pieces that are behind the camera.
    """

    def __init__(self, tile=None):
        self.tile = tile
        self.pieces = {}        # which square -> (vertices, triangles, colors, normals)
        self.move_to(0, 0)

    def move_to(self, x, z, turn=0):
        """Shapes added after this are placed around (x, z) and turned by some degrees."""
        self.x, self.z, self.turn = x, z, turn
        self.sin, self.cos = math.sin(math.radians(turn)), math.cos(math.radians(turn))

    def to_world(self, point):
        x, y, z = point
        return self.x + x * self.cos + z * self.sin, y, self.z - x * self.sin + z * self.cos

    def polygon(self, points, paint, inside):
        """A flat surface. `inside` is any point behind it, which tells us which side to show."""
        points = [self.to_world(p) for p in points]
        # The direction the surface faces, added up edge by edge.
        nx = ny = nz = 0.0
        for (x1, y1, z1), (x2, y2, z2) in zip(points, points[1:] + points[:1]):
            nx += (y1 - y2) * (z1 + z2)
            ny += (z1 - z2) * (x1 + x2)
            nz += (x1 - x2) * (y1 + y2)
        size = math.sqrt(nx * nx + ny * ny + nz * nz)
        if size < 1e-9:
            return
        x, y, z = points[0]
        ix, iy, iz = self.to_world(inside)
        if nx * (x - ix) + ny * (y - iy) + nz * (z - iz) < 0:
            points.reverse()
            size = -size

        square = (x // self.tile, z // self.tile) if self.tile else None
        vertices, triangles, colors, normals = self.pieces.setdefault(square, ([], [], [], []))
        first = len(vertices)
        vertices += points
        normals += [(nx / size, ny / size, nz / size)] * len(points)
        colors += [paint] * len(points)
        for i in range(1, len(points) - 1):
            triangles += [first, first + i + 1, first + i]

    def panel(self, center, width, height, paint):
        """A flat upright rectangle facing +z, for windows and signs."""
        x, y, z = center
        w, h = width / 2, height / 2
        self.polygon([(x - w, y - h, z), (x + w, y - h, z), (x + w, y + h, z), (x - w, y + h, z)],
                     paint, (x, y, z - 1))

    def loft(self, sections, paint):
        """A skin stretched over a row of outlines, like fabric over the ribs of a boat."""
        for front, back in zip(sections, sections[1:]):
            inside = [sum(axis) / (2 * len(front)) for axis in zip(*front, *back)]
            for i in range(len(front)):
                j = (i + 1) % len(front)
                self.polygon([front[i], front[j], back[j], back[i]], paint, inside)
        middles = [[sum(axis) / len(s) for axis in zip(*s)] for s in sections]
        self.polygon(sections[0], paint, middles[1])
        self.polygon(sections[-1], paint, middles[-2])

    def box(self, center, size, paint):
        x, y, z = center
        w, h, d = size[0] / 2, size[1] / 2, size[2] / 2
        self.loft([[(x - w, y - h, z + end), (x + w, y - h, z + end),
                    (x + w, y + h, z + end), (x - w, y + h, z + end)] for end in (-d, d)], paint)

    def bar(self, start, end, thickness, paint):
        """A thin square bar between two points."""
        t = thickness / 2
        self.loft([[(x - t, y - t, z - t), (x + t, y - t, z - t), (x + t, y + t, z + t), (x - t, y + t, z + t)]
                   for x, y, z in (start, end)], paint)

    def cylinder(self, center, radius, length, paint, axis="y", end_radius=None, sides=14):
        """Set end_radius to make a cone. The axis is x (a wheel), y (a barrel) or z (a pipe)."""
        cx, cy, cz = center
        sections = []
        for offset, r in ((-length / 2, radius), (length / 2, radius if end_radius is None else end_radius)):
            ring = []
            for i in range(sides):
                a = r * math.cos(2 * math.pi * i / sides)
                b = r * math.sin(2 * math.pi * i / sides)
                ring.append({"x": (cx + offset, cy + a, cz + b), "y": (cx + a, cy + offset, cz + b),
                             "z": (cx + a, cy + b, cz + offset)}[axis])
            sections.append(ring)
        self.loft(sections, paint)

    def floor(self, x1, z1, x2, z2, height, paint):
        """A flat rectangle lying on the ground."""
        self.polygon([(x1, height, z1), (x2, height, z1), (x2, height, z2), (x1, height, z2)],
                     paint, (x1, height - 1, z1))

    def build(self):
        """Returns one mesh, or a list with one mesh per square when a tile size was given."""
        meshes = [Mesh(vertices=v, triangles=t, colors=c, normals=n) for v, t, c, n in self.pieces.values()]
        return meshes if self.tile else meshes[0]


# The alpha of a colour is not used for transparency here. It tells the shader the material:
# 0 glowing, 0.25 car paint, 0.5 glass, 0.75 water, 1 plain.
def rgb(r, g, b):
    return color.rgb32(r, g, b)


def glow(r, g, b):
    """Ignores light and shadow, for lamps and neon."""
    return color.rgba(r / 255, g / 255, b / 255, 0)


def shiny(r, g, b):
    return color.rgba(r / 255, g / 255, b / 255, 0.25)


def glass(r, g, b):
    return color.rgba(r / 255, g / 255, b / 255, 0.5)


def water(r, g, b):
    return color.rgba(r / 255, g / 255, b / 255, 0.75)


def plain(paint):
    """The same colour without a material, for the minimap."""
    return color.rgba(paint[0], paint[1], paint[2], 1)


def show(entity, mesh):
    """Put a mesh from ShapeBuilder on an entity."""
    entity.model = mesh
    entity.shader = sun_shader
    entity.model.setTransparency(TransparencyAttrib.M_none)     # our alpha means material, not see-through


# Runs on the graphics card for every pixel. Brightness = sky light + sunlight, where
# surfaces facing the sun get more and surfaces in shadow get none. Shiny materials also
# mirror the sky, more so when seen at a flat angle. Far away things fade into haze.
sun_shader = Shader(language=Shader.GLSL, name="sun_shader", vertex="""#version 150
uniform struct {
    vec4 position;
    sampler2DShadow shadowMap;
    mat4 shadowViewMatrix;
} p3d_LightSource[1];
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelViewMatrix;
uniform mat4 p3d_ModelMatrix;
in vec4 vertex;
in vec3 normal;
in vec4 p3d_Color;
out vec4 paint;
out vec3 facing;
out vec3 world;
out vec4 shadow_position;

void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * vertex;
    world = vec3(p3d_ModelMatrix * vertex);
    facing = mat3(p3d_ModelMatrix) * normal;
    shadow_position = p3d_LightSource[0].shadowViewMatrix * (p3d_ModelViewMatrix * vertex);
    paint = p3d_Color;
}
""", fragment="""#version 150
uniform struct {
    vec4 position;
    sampler2DShadow shadowMap;
    mat4 shadowViewMatrix;
} p3d_LightSource[1];
uniform mat4 p3d_ViewMatrixInverse;
uniform float osg_FrameTime;
in vec4 paint;
in vec3 facing;
in vec3 world;
in vec4 shadow_position;
out vec4 result;

// Smooth random blotches: random values at whole numbers, blended in between.
float random(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}
float blotches(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(random(i), random(i + vec2(1, 0)), f.x),
               mix(random(i + vec2(0, 1)), random(i + vec2(1, 1)), f.x), f.y);
}

// What a mirror pointing this way would show.
vec3 sky(vec3 direction) {
    float up = direction.y;
    vec3 above = mix(vec3(1.0, 0.70, 0.45), vec3(0.34, 0.42, 0.55), smoothstep(0.0, 0.6, up));
    return mix(vec3(0.24, 0.21, 0.24), above, smoothstep(-0.08, 0.04, up));
}

void main() {
    vec3 camera = vec3(p3d_ViewMatrixInverse * vec4(0, 0, 0, 1));
    vec3 to_sun = normalize(mat3(p3d_ViewMatrixInverse) * p3d_LightSource[0].position.xyz);
    vec3 looking = normalize(world - camera);
    float away = distance(world, camera);
    vec3 n = normalize(facing);
    vec3 base = paint.rgb;

    bool glowing = paint.a < 0.1;
    bool car_paint = !glowing && paint.a < 0.4;
    bool is_glass = paint.a > 0.4 && paint.a < 0.6;
    bool is_water = paint.a > 0.6 && paint.a < 0.9;

    if (is_water) {
        // Moving waves: several ripples in different directions tilt the surface.
        float t = osg_FrameTime;
        vec2 tilt = vec2(0);
        tilt += vec2(0.8, 0.6) * cos(dot(world.xz, vec2(0.8, 0.6)) * 0.55 + t * 1.1);
        tilt += vec2(-0.5, 0.86) * cos(dot(world.xz, vec2(-0.5, 0.86)) * 0.9 + t * 1.5);
        tilt += vec2(0.96, -0.28) * cos(dot(world.xz, vec2(0.96, -0.28)) * 1.7 + t * 2.1);
        tilt += 2.4 * vec2(blotches(world.xz * 1.3 + t * 0.7) - 0.5, blotches(world.zx * 1.3 - t * 0.6) - 0.5);
        n = normalize(vec3(tilt.x, 14.0 + away * 0.6, tilt.y));      // calmer far away, or it flickers
    } else if (paint.a > 0.9 && n.y > 0.9 && world.y < 0.3) {
        // Ground: fine grain up close, and large worn patches.
        float near = 1.0 - smoothstep(15.0, 70.0, away);
        float grain = blotches(world.xz * 14.0) + blotches(world.xz * 5.0) - 1.0;
        float patches = blotches(world.xz * 0.22) + blotches(world.xz * 0.7) - 1.0;
        base *= 1.0 + 0.16 * near * grain + 0.13 * patches;
    }

    // Average 9 nearby shadow checks for a soft edge.
    float lit = 0.0;
    for (int x = -1; x <= 1; x++)
        for (int y = -1; y <= 1; y++)
            lit += textureProj(p3d_LightSource[0].shadowMap,
                               shadow_position + vec4(x * 0.0003, y * 0.0003, -0.0008, 0) * shadow_position.w);
    lit /= 9.0;

    vec3 light = vec3(0.56, 0.52, 0.64) + vec3(0.86, 0.66, 0.44) * max(dot(n, to_sun), 0.0) * lit;    // low evening sun
    vec3 shade = glowing ? base : base * light;

    if (car_paint || is_glass || is_water) {
        vec3 mirrored = reflect(looking, n);
        float flat_angle = pow(1.0 - max(dot(-looking, n), 0.0), 5.0);
        float mirror = car_paint ? 0.10 + 0.55 * flat_angle : is_glass ? 0.28 + 0.60 * flat_angle : 0.06 + 0.70 * flat_angle;
        shade = mix(shade, sky(mirrored), mirror);
        float glint = pow(max(dot(mirrored, to_sun), 0.0), is_water ? 220.0 : 70.0);
        shade += vec3(1.0, 0.82, 0.58) * glint * lit * (is_water ? 1.2 : 0.7);
    }

    float haze = clamp((away - 80.0) / 520.0, 0.0, 0.7);
    result = vec4(mix(shade, vec3(0.93, 0.70, 0.62), haze), glowing ? 0.0 : 1.0);     // alpha 0 tells glow.py what glows
}
""")
