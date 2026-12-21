import math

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


def rgb(r, g, b):
    return color.rgb32(r, g, b)


def glow(r, g, b):
    """A colour that ignores light and shadow, for lamps and neon. The shader looks for alpha 0."""
    return color.rgba32(r, g, b, 0)


# Runs on the graphics card. Brightness = sky light + sunlight, where surfaces facing
# the sun get more and surfaces in shadow get none. Far away things fade into haze.
sun_shader = Shader(language=Shader.GLSL, name="sun_shader", vertex="""#version 150
uniform struct {
    vec4 position;
    sampler2DShadow shadowMap;
    mat4 shadowViewMatrix;
} p3d_LightSource[1];
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelViewMatrix;
uniform mat3 p3d_NormalMatrix;
in vec4 vertex;
in vec3 normal;
in vec4 p3d_Color;
out vec4 paint;
out vec3 facing;
out vec3 view_position;
out vec4 shadow_position;

void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * vertex;
    view_position = vec3(p3d_ModelViewMatrix * vertex);
    facing = normalize(p3d_NormalMatrix * normal);
    shadow_position = p3d_LightSource[0].shadowViewMatrix * vec4(view_position, 1);
    paint = p3d_Color;
}
""", fragment="""#version 150
uniform struct {
    vec4 position;
    sampler2DShadow shadowMap;
    mat4 shadowViewMatrix;
} p3d_LightSource[1];
in vec4 paint;
in vec3 facing;
in vec3 view_position;
in vec4 shadow_position;
out vec4 result;

void main() {
    vec3 to_sun = normalize(p3d_LightSource[0].position.xyz - view_position * p3d_LightSource[0].position.w);
    float sun = max(dot(normalize(facing), to_sun), 0.0);

    // Average 9 nearby shadow checks for a soft edge.
    float lit = 0.0;
    for (int x = -1; x <= 1; x++)
        for (int y = -1; y <= 1; y++)
            lit += textureProj(p3d_LightSource[0].shadowMap,
                               shadow_position + vec4(x * 0.0003, y * 0.0003, -0.0008, 0) * shadow_position.w);
    lit /= 9.0;

    vec3 light = vec3(0.56, 0.52, 0.64) + vec3(0.86, 0.66, 0.44) * sun * lit;     // low evening sun
    vec3 shade = mix(paint.rgb, paint.rgb * light, paint.a);                      // glowing paint stays bright
    float haze = clamp((length(view_position) - 80.0) / 520.0, 0.0, 0.7);
    result = vec4(mix(shade, vec3(0.93, 0.70, 0.62), haze), 1.0);
}
""")
