"""Benda-benda pembentuk huruf "khaichi", dimodelkan dari nol di Blender.

Semua benda rebah di bidang z = 0 dan dilihat dari atas. Satu satuan = 100
satuan huruf: garis dasar y = 0, tinggi huruf kecil 1,8, tinggi bertangkai 3.
"""

import bpy
import bmesh
from pathlib import Path
from math import cos, sin, pi, radians, hypot, atan2, exp as math_exp
from mathutils import Vector, Matrix, noise

HEX = dict(
    ink="#12213F",
    ink2="#1E3463",
    shell="#FFF6EA",
    gold="#F7B52E",
    coral="#F0553A",
    mint="#35BE9C",
    lilac="#B39CF6",
    sky="#7CC8F8",
    blue="#2F6BE6",
    leaf="#2E9E5B",
    leaf2="#1F7F49",
    red="#D92316",
    wood="#E9B872",
)


def warna(h, a=1.0):
    h = HEX.get(h, h).lstrip("#")
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(f(int(h[i : i + 2], 16) / 255) for i in (0, 2, 4)) + (a,)


_mat = {}


def bahan(nama, w, kasar=0.4, logam=0.0, lapis=0.0, sss=0.0, tembus=0.0, ior=1.5, atur=None, **lain):
    if nama in _mat:
        return _mat[nama]
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = warna(w) if isinstance(w, str) else w
    p.inputs["Roughness"].default_value = kasar
    p.inputs["Metallic"].default_value = logam
    p.inputs["Coat Weight"].default_value = lapis
    p.inputs["Coat Roughness"].default_value = 0.04
    p.inputs["IOR"].default_value = ior
    if sss:
        p.inputs["Subsurface Weight"].default_value = sss
        p.inputs["Subsurface Radius"].default_value = (0.2, 0.1, 0.06)
        p.inputs["Subsurface Scale"].default_value = 0.5
    if tembus:
        p.inputs["Transmission Weight"].default_value = tembus
    for k, v in lain.items():
        p.inputs[k.replace("_", " ")].default_value = v
    if atur:
        atur(m.node_tree, p)
    _mat[nama] = m
    return m


def bintik(skala, kuat, jarak=0.02, rinci=3.0, jenis="noise"):
    def f(t, p):
        c = t.nodes.new("ShaderNodeTexCoord")
        x = t.nodes.new("ShaderNodeTexNoise" if jenis == "noise" else "ShaderNodeTexVoronoi")
        x.inputs["Scale"].default_value = skala
        if jenis == "noise":
            x.inputs["Detail"].default_value = rinci
        b = t.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = kuat
        b.inputs["Distance"].default_value = jarak
        t.links.new(c.outputs["Object"], x.inputs["Vector"])
        t.links.new(x.outputs[0], b.inputs["Height"])
        t.links.new(b.outputs["Normal"], p.inputs["Normal"])

    return f


class Benda:
    """Sekumpulan jala di bawah satu pegangan, supaya mudah dipindah dan diputar."""

    def __init__(s, nama):
        s.o = bpy.data.objects.new(nama, None)
        bpy.context.scene.collection.objects.link(s.o)
        s.nama = nama

    def tambah(s, nama, bm, mat, halus=True, bevel=0.0, seg=3, letak=None):
        me = bpy.data.meshes.new(f"{s.nama}.{nama}")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        for x in (mat if isinstance(mat, (list, tuple)) else [mat]):
            me.materials.append(x)
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = s.o
        if letak:
            ob.matrix_local = letak
        if halus:
            for f in me.polygons:
                f.use_smooth = True
        if bevel:
            b = ob.modifiers.new("b", "BEVEL")
            b.width = bevel
            b.segments = seg
            b.limit_method = "ANGLE"
            b.angle_limit = radians(38)
            b.harden_normals = False
        return ob

    def salin(s, x=0, y=0, z=0, putar=0, skala=1):
        s.o.location = (x, y, z)
        s.o.rotation_euler = (0, 0, radians(putar))
        s.o.scale = (skala,) * 3
        return s


def bubut(profil, sumbu="z", langkah=96, bahan_ke=None, bentuk=None):
    """Benda putar dari pasangan (jari-jari, tinggi). bahan_ke: nomor bahan tiap ruas."""
    bm = bmesh.new()
    cincin = []
    for i, (r, h) in enumerate(profil):
        if r < 1e-6:
            cincin.append([bm.verts.new((0, 0, h))])
            continue
        cincin.append(
            [
                bm.verts.new(
                    (
                        (r * (bentuk(i, 2 * pi * k / langkah) if bentuk else 1)) * cos(2 * pi * k / langkah),
                        (r * (bentuk(i, 2 * pi * k / langkah) if bentuk else 1)) * sin(2 * pi * k / langkah),
                        h,
                    )
                )
                for k in range(langkah)
            ]
        )
    for i, (a, b) in enumerate(zip(cincin, cincin[1:])):
        for k in range(langkah):
            l = (k + 1) % langkah
            v = (
                [a[k % len(a)], a[l % len(a)], b[l % len(b)], b[k % len(b)]]
                if len(a) > 1 and len(b) > 1
                else ([a[0], b[l], b[k]] if len(a) == 1 else [a[k], a[l], b[0]])
            )
            f = bm.faces.new(v)
            if bahan_ke:
                f.material_index = bahan_ke[i]
    if sumbu == "y":
        bmesh.ops.rotate(
            bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(radians(-90), 3, "X")
        )  # z -> y
    return bm


def catmull(p, m):
    """m titik merata di kurva licin lewat semua titik p (tuple apa pun panjangnya)."""
    p = [Vector(x) if len(x) in (2, 3, 4) else x for x in p]
    N = len(p) - 1
    out = []
    for i in range(m):
        u = i / (m - 1) * N
        k = min(int(u), N - 1)
        t = u - k
        a, b, c, d = p[max(k - 1, 0)], p[k], p[k + 1], p[min(k + 2, N)]
        out.append(
            0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3)
        )
    return out


def sapu(titik, jari, sisi=20, pipih=1.0, tutup=True, datar=False, bulat=True):
    """Pipa sepanjang titik 3D; jari(t) jari-jari; pipih = tinggi/lebar; bulat = ujung membulat."""
    P = [Vector(p) for p in titik]
    m = len(P)
    bm = bmesh.new()
    ring = []
    tan = [(P[min(i + 1, m - 1)] - P[max(i - 1, 0)]).normalized() for i in range(m)]

    def cincin(c, T, r):
        S = Vector((T.y, -T.x, 0)).normalized() if hypot(T.x, T.y) > 1e-6 else Vector((1, 0, 0))
        U = S.cross(T).normalized()
        if U.z < 0:
            U = -U
        v = []
        for k in range(sisi):
            a = 2 * pi * k / sisi
            z = sin(a)
            if datar and z < 0:
                z *= 0.02
            v.append(bm.verts.new(c + S * r * cos(a) + U * r * pipih * z))
        return v

    if bulat:
        r0 = jari(0)
        for a in (80, 60, 40, 20):
            ring.append(cincin(P[0] - tan[0] * r0 * sin(radians(a)), tan[0], max(r0 * cos(radians(a)), 1e-4)))
    for i in range(m):
        ring.append(cincin(P[i], tan[i], jari(i / (m - 1))))
    if bulat:
        r1 = jari(1)
        for a in (20, 40, 60, 80):
            ring.append(cincin(P[-1] + tan[-1] * r1 * sin(radians(a)), tan[-1], max(r1 * cos(radians(a)), 1e-4)))
    for a, b in zip(ring, ring[1:]):
        for k in range(sisi):
            bm.faces.new([a[k], a[(k + 1) % sisi], b[(k + 1) % sisi], b[k]])
    if tutup:
        bm.faces.new(ring[0][::-1])
        bm.faces.new(ring[-1])
    return bm


def lempeng(garis, tebal, z=0.0, lubang=()):
    """Bidang datar bertepi garis (daftar titik) setebal `tebal`, boleh berlubang."""
    bm = bmesh.new()
    tepi = []
    for g in (garis, *lubang):
        v = [bm.verts.new((x, y, z)) for x, y in g]
        tepi += [bm.edges.new((v[i], v[(i + 1) % len(v)])) for i in range(len(v))]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=tepi)
    bmesh.ops.dissolve_limit(bm, angle_limit=radians(1), verts=bm.verts, edges=bm.edges)
    r = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
    bmesh.ops.translate(bm, verts=[e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)], vec=(0, 0, tebal))
    return bm


def kotak(x0, y0, x1, y1, r, m=8):
    out = []
    for cx, cy, a in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        out += [
            (cx + r * cos(radians(a + 90 * i / m)), cy + r * sin(radians(a + 90 * i / m))) for i in range(m + 1)
        ]
    return out


def busur(cx, cy, r, a0, a1, m):
    return [
        (cx + r * cos(radians(a0 + (a1 - a0) * i / m)), cy + r * sin(radians(a0 + (a1 - a0) * i / m)))
        for i in range(m + 1)
    ]


def sapuan(titik, lebar, benih=0, ekor=0.16, tinggi=0.05, m=260, n=64, kepala=0.05):
    """Sapuan kuas cat kental di kertas: alur bulu kuas memanjang dan ujung yang terburai."""
    P = catmull([(*p, 0) for p in titik], m)
    bm = bmesh.new()
    lap = bm.verts.layers.float_color.new("cat")
    g = []
    pj = [0]
    for a, b in zip(P, P[1:]):
        pj.append(pj[-1] + (b - a).length)
    L = pj[-1]
    N = lambda *v: noise.noise(Vector((*v, benih * 7.3))[:3] if len(v) == 3 else Vector((v[0], v[1], benih * 7.3)))
    c0, c1, c2 = (Vector(warna(h)[:3]) for h in ("#E8452B", "#FF7A5C", "#C9341D"))
    for i, p in enumerate(P):
        s = pj[i] / L
        T = (P[min(i + 1, m - 1)] - P[max(i - 1, 0)]).normalized()
        S = Vector((-T.y, T.x, 0))
        kol = []
        w = (
            lebar
            / 2
            * (1 + 0.05 * N(s * 5, 1.5) + 0.03 * N(s * 17, 4))
            * min(1, (max(s, 0) / kepala) ** 0.5 * 0.35 + 0.65)
        )
        for j in range(n + 1):
            v = 2 * j / n - 1
            alur = N(v * 13, s * L * 0.35) + 0.5 * N(v * 31, s * L * 0.6 + 9)
            h = (
                tinggi * (1 - abs(v) ** 8) ** 0.5
                + 0.020 * alur
                + 0.022 * math_exp(-(((abs(v) - 0.86) / 0.075) ** 2)) * (1 + 0.5 * N(s * 9, v))
            )
            akhir = 1 - ekor * (0.5 + 0.9 * N(v * 9, 3.3) + 0.5 * N(v * 27, 8.1) + 0.35 * v * v)
            mula = kepala * 0.5 * (0.6 + 1.2 * abs(v) ** 2 + 0.6 * N(v * 10, 6.6))
            x = min((akhir - s) / 0.05, (s - mula) / 0.02)
            h = h * min(max(x, 0), 1) ** 0.45 if x > 0 else -0.012
            q = bm.verts.new(
                p + S * w * v * (1 + 0.02 * N(s * L * 7, v * 2 + 20)) + Vector((0, 0, max(h, -0.012)))
            )
            t = min(max(0.5 + 1.15 * N(v * 19, s * L * 0.3 + 30), 0), 1)
            c = c0.lerp(c1, t) if t > 0.5 else c2.lerp(c0, t * 2) if t < 0.22 else c0
            q[lap] = (*c, 1)
            kol.append(q)
        g.append(kol)
    for a, b in zip(g, g[1:]):
        for j in range(n):
            bm.faces.new([a[j], b[j], b[j + 1], a[j + 1]])
    return bm


def cat_basah():
    def f(t, p):
        c = t.nodes.new("ShaderNodeVertexColor")
        c.layer_name = "cat"
        t.links.new(c.outputs["Color"], p.inputs["Base Color"])

    return bahan("cat kuas", "coral", 0.22, lapis=0.9, sss=0.04, atur=f)


# ---------------------------------------------------------------- huruf


def pena():
    """k: pena layar dan garis tebal yang baru digambarnya."""
    b = Benda("pena")
    putih = bahan("satin putih", "shell", 0.28, lapis=0.6)
    emas = bahan("kuningan", "#F2BC55", 0.24, logam=0.85)
    tinta = bahan("karet tinta", "ink", 0.45)
    garis = bahan("cat koral", "coral", 0.22, lapis=1.0, sss=0.05)
    p = [
        (0, 0),
        (0.022, 0.006),
        (0.034, 0.025),
        (0.05, 0.1),
        (0.082, 0.24),
        (0.09, 0.25),
        (0.092, 0.27),
        (0.262, 0.64),
        (0.27, 0.665),
        (0.27, 0.70),
        (0.262, 0.71),
        (0.262, 0.72),
        (0.27, 0.73),
        (0.27, 2.45),
        (0.262, 2.46),
        (0.262, 2.58),
        (0.27, 2.59),
        (0.27, 2.9),
        (0.255, 2.955),
        (0.21, 2.99),
        (0.12, 3.0),
        (0, 3.0),
    ]
    ke = [
        2 if y < 0.245 else 1 if y < 0.7 else 3 if (0.7 <= y < 0.72 or 2.45 <= y < 2.585) else 0 for _, y in p[1:]
    ]
    b.tambah(
        "badan", bubut(p, "y", 72, ke), [putih, emas, garis, tinta], letak=Matrix.Translation((0.28, 0, 0.27))
    )
    b.tambah("garis bawah", sapuan([(0.62, 1.02), (0.98, 0.86), (1.26, 0.6), (1.6, 0.06)], 0.46, 1), cat_basah())
    b.tambah(
        "garis atas",
        sapuan([(0.36, 0.84), (0.74, 0.94), (1.12, 1.2), (1.62, 1.84)], 0.46, 2, kepala=0.02),
        cat_basah(),
        letak=Matrix.Translation((0, 0, 0.02)),
    )
    return b, 1.8


def kabel():
    """h: kabel pita empat warna dengan dua konektor."""
    b = Benda("kabel")
    R = 0.069
    kawat = [bahan(f"kabel {w}", w, 0.32, lapis=0.25) for w in ("gold", "coral", "lilac", "sky")]
    tembaga = bahan("tembaga", "#F0995E", 0.28, logam=0.75)
    plastik = bahan("plastik konektor", "shell", 0.3, lapis=0.3)
    gelap = bahan("lubang", "#0B1222", 0.6)
    emas = bahan("kuningan", "#F2BC55", 0.24, logam=0.85)
    puncak = (2.86, 2.7, 2.78, 2.6)
    lem = lambda y: R + 0.15 * (lambda u: u * u * (3 - 2 * u))(min(max((y - 0.3) / 0.4, 0), 1))
    for j, m in enumerate(kawat):
        r = 0.68 - 0.14 * j
        P = (
            [(0.75 - r, 0.62, R), (0.75 - r, 0.85, R)]
            + [(x, y, R) for x, y in busur(0.75, 1.05, r, 180, 0, 30)]
            + [(0.75 + r, 0.9 - 0.1 * i, R) for i in range(8)]
        )
        b.tambah(f"lengkung {j}", sapu(P, lambda t: R, 20, bulat=False), m)
        x = 0.07 + 0.14 * j
        Y = [0.2 + (puncak[j] - 0.2) * i / 40 for i in range(41)]
        b.tambah(f"tegak {j}", sapu([(x, y, lem(y)) for y in Y], lambda t: R, 20, bulat=False), m, bevel=0.012)
        b.tambah(
            f"tembaga {j}",
            sapu([(x, puncak[j] - 0.02 + 0.16 * i / 8, lem(3)) for i in range(9)], lambda t: 0.036, 14),
            tembaga,
        )
    for x in (0.28, 1.22):
        b.tambah(
            f"konektor {x}",
            lempeng(kotak(x - 0.325, 0, x + 0.325, 0.33, 0.035), 0.3),
            plastik,
            halus=False,
            bevel=0.02,
        )
        b.tambah(f"alur {x}", lempeng(kotak(x - 0.325, 0.235, x + 0.325, 0.262, 0.005), 0.304), gelap, halus=False)
        for j in range(4):
            u = x - 0.21 + 0.14 * j
            b.tambah(
                f"lubang {x}{j}",
                lempeng(kotak(u - 0.042, 0.06, u + 0.042, 0.19, 0.012), 0.305),
                gelap,
                halus=False,
            )
            b.tambah(
                f"pin {x}{j}",
                lempeng(kotak(u - 0.018, 0.075, u + 0.018, 0.175, 0.006), 0.312),
                emas,
                halus=False,
                bevel=0.004,
            )
    return b, 1.5


def kamera():
    """a: lensa dan pegangan kamera."""
    b = Benda("kamera")
    kulit = bahan("kulit koral", "coral", 0.5, atur=bintik(26, 0.35, 0.02, jenis="voronoi"))
    hitam = bahan("anodis hitam", "#15171C", 0.38, logam=0.55)
    perak = bahan("perak", "#AEB4BC", 0.32, logam=1, atur=bintik(120, 0.12, 0.004))
    emas = bahan("kuningan", "#F2BC55", 0.24, logam=0.85)
    dalam = bahan("hitam dalam", "#07090D", 0.6)
    huruf = bahan("cat putih", "#F4F1EA", 0.6)

    # pegangan dicekungkan mengikuti laras lensa
    def lekuk(y0, y1, R=0.872):
        K = kotak(1.36, 0, 1.96, 1.8, 0.11)
        g = [p for p in K if y0 <= p[1] <= y1 and hypot(p[0] - 0.9, p[1] - 0.9) > R]
        a0 = atan2(min(y1, 1.638) - 0.9, 1)
        xs = lambda y: 0.9 + (R * R - (y - 0.9) ** 2) ** 0.5
        atas = (1.36, 1.638) if y1 > 1.638 else (xs(y1), y1)
        bawah = (1.36, 0.162) if y0 < 0.162 else (xs(y0), y0)
        A0, A1 = atan2(atas[1] - 0.9, atas[0] - 0.9), atan2(bawah[1] - 0.9, bawah[0] - 0.9)
        cekung = [
            (0.9 + R * cos(A0 + (A1 - A0) * i / 30), 0.9 + R * sin(A0 + (A1 - A0) * i / 30)) for i in range(31)
        ]
        kanan = sorted((p for p in g if p[0] > 1.66), key=lambda p: (p[1], p[0] if p[1] < 0.9 else -p[0]))
        kiri_b = [p for p in g if p[0] <= 1.66 and p[1] < 0.9]
        kiri_a = [p for p in g if p[0] <= 1.66 and p[1] >= 0.9]
        if y1 < 1.8:
            kanan.append((1.96, y1))
        if y0 > 0:
            kanan.insert(0, (1.96, y0))
        kiri_a.sort(key=lambda p: (p[1], p[0]), reverse=True)
        kiri_b.sort(key=lambda p: (-p[1], p[0]))
        return kanan + kiri_a + cekung + kiri_b

    krem = bahan("satin putih", "shell", 0.28, lapis=0.6)
    b.tambah("badan", lempeng(lekuk(0, 1.5), 0.40), kulit, halus=False, bevel=0.04, seg=4)
    b.tambah("pelat atas", lempeng(lekuk(1.51, 1.8), 0.42), krem, halus=False, bevel=0.03, seg=4)
    gerigi = lambda i, a: 1 + (0.03 * (1 if (a * 26 / pi) % 2 < 1 else 0) if i in (2, 3) else 0)
    b.tambah(
        "tombol",
        bubut(
            [(0, 0), (0.13, 0), (0.14, 0.01), (0.14, 0.1), (0.12, 0.115), (0.1, 0.11), (0, 0.105)],
            "y",
            156,
            bentuk=gerigi,
        ),
        perak,
        letak=Matrix.Translation((1.66, 1.8, 0.2)),
    )
    L = Matrix.Translation((0.9, 0.9, 0))
    # laras luar beralur; dilihat dari atas alurnya tampak di tepi
    ulir = lambda i, a: 1 + (0.022 * (1 if (a * 40 / pi) % 2 < 1 else -0.4) if i in (1, 2, 3) else 0)
    b.tambah(
        "laras",
        bubut(
            [
                (0.86, 0),
                (0.885, 0.02),
                (0.885, 0.30),
                (0.86, 0.33),
                (0.845, 0.335),
                (0.845, 0.40),
                (0.83, 0.43),
                (0.80, 0.44),
                (0.745, 0.435),
                (0.735, 0.42),
                (0.70, 0.385),
                (0.66, 0.37),
                (0.655, 0.36),
                (0.615, 0.33),
                (0.61, 0.22),
            ],
            "z",
            320,
            bentuk=ulir,
        ),
        hitam,
        letak=L,
    )
    b.tambah(
        "cincin", bubut([(0.70, 0.386), (0.692, 0.395), (0.672, 0.392), (0.665, 0.375)], "z", 160), emas, letak=L
    )
    for k in range(60):
        a = 2 * pi * k / 60
        besar = k % 5 == 0
        r0, r1 = (0.757, 0.808) if besar else (0.782, 0.808)
        M = L @ Matrix.Rotation(a, 4, "Z")
        b.tambah(
            f"skala {k}",
            lempeng(
                kotak(r0, -0.0075 if besar else -0.0045, r1, 0.0075 if besar else 0.0045, 0.002), 0.005, 0.4385
            ),
            huruf,
            halus=False,
            letak=M,
        )
    b.tambah("dasar", bubut([(0, 0.05), (0.62, 0.05)], "z", 64), dalam, letak=L)
    # enam bilah diafragma, tiap bilah sedikit lebih tinggi supaya berbayang
    Rb, rb = 0.6, 0.235
    H = [(rb * cos(pi * i / 3), rb * sin(pi * i / 3)) for i in range(6)]

    def terus(p, q):
        dx, dy = q[0] - p[0], q[1] - p[1]
        l = hypot(dx, dy)
        dx, dy = dx / l, dy / l
        B = p[0] * dx + p[1] * dy
        C = p[0] ** 2 + p[1] ** 2 - Rb**2
        s = -B + (B * B - C) ** 0.5
        return p[0] + dx * s, p[1] + dy * s

    for i in range(6):
        p, q, o = H[i], H[(i + 1) % 6], H[i - 1]
        e0, e1 = terus(o, p), terus(p, q)
        a0, a1 = atan2(e0[1], e0[0]), atan2(e1[1], e1[0])
        if a1 < a0:
            a1 += 2 * pi
        B = bahan(f"bilah {i % 3}", ("#6FA8E8", "#5C93D6", "#84B8F2")[i % 3], 0.42, logam=0.35)
        ob = b.tambah(
            f"bilah {i}",
            lempeng(
                [p, e0]
                + [(Rb * cos(a0 + (a1 - a0) * k / 10), Rb * sin(a0 + (a1 - a0) * k / 10)) for k in range(1, 10)]
                + [e1],
                0.006,
                0,
            ),
            B,
            halus=False,
        )
        # miringkan bilah sedikit pada sisi dalamnya
        ob.matrix_local = (
            L
            @ Matrix.Translation((0, 0, 0.17))
            @ Matrix.Rotation(radians(2.6), 4, Vector((cos(pi / 3 * i + 0.5), sin(pi / 3 * i + 0.5), 0)))
        )
    kaca = bahan("kaca lensa", "#FFFFFF", 0.0, tembus=1.0, ior=1.45, Thin_Film_Thickness=380.0, Thin_Film_IOR=1.6)
    b.tambah(
        "kaca",
        bubut(
            [(0, 0.435)]
            + [
                (
                    0.615 * sin(radians(6 * i)) / sin(radians(66)),
                    0.435 - 0.115 * (1 - cos(radians(6 * i))) / (1 - cos(radians(66))),
                )
                for i in range(1, 12)
            ],
            "z",
            128,
        ),
        kaca,
        letak=L,
    )
    return b, 1.96


def cabai():
    """i: cabai, titiknya telur ceplok."""
    b = Benda("cabai")
    merah = bahan("kulit cabai", "red", 0.16, lapis=1.0, sss=0.12, atur=bintik(3.2, 0.25, 0.03, 2))
    hijau = bahan("tangkai", "#4C9A2E", 0.42, sss=0.1, atur=bintik(14, 0.3, 0.012))
    C = catmull([(0.27, 1.56), (0.26, 1.25), (0.25, 0.9), (0.28, 0.5), (0.38, 0.16), (0.53, 0.005)], 80)
    jr = [(0, 0.235), (0.08, 0.262), (0.25, 0.262), (0.5, 0.215), (0.75, 0.13), (0.92, 0.055), (1, 0.014)]

    def jari(t):
        for (a, u), (c, v) in zip(jr, jr[1:]):
            if t <= c:
                k = (t - a) / (c - a)
                k = k * k * (3 - 2 * k)
                return u + (v - u) * k
        return jr[-1][1]

    P = [Vector((v[0], v[1], jari(i / 79) * 0.96)) for i, v in enumerate(C)]
    bm = sapu(P, jari, 48, 0.96)
    for v in bm.verts:  # lekuk memanjang halus
        t = 1 - v.co.y / 1.7
        v.co += Vector((0.012 * noise.noise(v.co * 2.6), 0.0, 0.014 * noise.noise(v.co * 2.2 + Vector((5, 0, 0)))))
    b.tambah("badan", bm, merah)
    # kelopak: kubah yang tepinya berombak menutupi pangkal
    bm = bmesh.new()
    m, s = 90, 14
    ring = []
    for i in range(s + 1):
        u = i / s
        v = []
        for k in range(m):
            a = 2 * pi * k / m
            pj = 0.30 + 0.075 * cos(5 * a + 0.6)
            r = 0.285 * sin(min(u * 1.5, 1) * pi / 2) ** 0.8 * (1 - 0.02 * u)
            y = 1.79 - (0.07 * u + (pj) * max(0, u - 0.35) / 0.65)
            v.append(bm.verts.new((0.27 + r * cos(a), y, 0.25 + r * 0.97 * sin(a))))
        ring.append(v)
    for p, q in zip(ring, ring[1:]):
        for k in range(m):
            bm.faces.new([p[k], p[(k + 1) % m], q[(k + 1) % m], q[k]])
    bm.faces.new(ring[0])
    ob = b.tambah("kelopak", bm, hijau)
    x = ob.modifiers.new("t", "SOLIDIFY")
    x.thickness = 0.02
    x.offset = 1
    b.tambah(
        "tangkai",
        sapu(
            catmull([(0.27, 1.72, 0.25), (0.265, 1.86, 0.25), (0.3, 1.97, 0.24), (0.4, 2.05, 0.2)], 24),
            lambda t: 0.062 - 0.012 * sin(t * pi) + 0.018 * t**6,
            20,
        ),
        hijau,
    )
    b2 = telur()
    b2.o.parent = b.o
    b2.o.location = (0.28, 2.48, 0)
    return b, 0.56


def telur():
    b = Benda("telur")
    bm = bmesh.new()
    m, s = 160, 40
    ring = []
    tepi = lambda a: 0.36 + 0.03 * sin(3 * a + 0.5) + 0.022 * sin(5 * a + 2) + 0.012 * sin(8 * a)
    for i in range(1, s + 1):
        u = i / s
        v = []
        for k in range(m):
            a = 2 * pi * k / m
            r = tepi(a) * u
            x, y = r * cos(a), r * sin(a)
            z = (
                0.07 * (1 - u**7) ** 0.5
                + 0.012 * noise.noise(Vector((x * 7, y * 7, 1))) * (1 - u**4)
                + 0.02 * (u**6) * (1 - u**14)
            )
            v.append(bm.verts.new((x, y, max(z, 0) + 0.001)))
        ring.append(v)
    c = bm.verts.new((0, 0, 0.07))
    for k in range(m):
        bm.faces.new([c, ring[0][k], ring[0][(k + 1) % m]])
    for p, q in zip(ring, ring[1:]):
        for k in range(m):
            bm.faces.new([p[k], q[k], q[(k + 1) % m], p[(k + 1) % m]])
    b.tambah("putih", bm, bahan("putih telur", "#FFFBF2", 0.2, lapis=0.7, sss=0.35))
    b.tambah(
        "kuning",
        bubut(
            [(0.178, 0.045)]
            + [(0.178 * cos(radians(a)) ** 0.7, 0.05 + 0.135 * sin(radians(a))) for a in range(6, 90, 6)]
            + [(0, 0.187)],
            "z",
            80,
        ),
        bahan("kuning telur", "#FF9A0A", 0.1, lapis=1.0, sss=0.3),
        letak=Matrix.Translation((0.01, 0.005, 0)),
    )
    return b


def dalam_poligon(p, g):
    x, y = p
    k = False
    for (x0, y0), (x1, y1) in zip(g, g[1:] + g[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            k = not k
    return k


BELANG = (
    (
        ((0.075, -9), (0.07, 8), (0.12, 15), (0.19, 11), (0.2, -6), (0.14, -14)),
        ((0.29, 40), (0.31, 6), (0.36, -9), (0.44, -4), (0.47, 12), (0.53, 18), (0.55, 40), (0.4, 46)),
        ((0.52, -40), (0.56, -8), (0.63, 3), (0.7, -4), (0.73, -40), (0.6, -44)),
        ((0.78, 30), (0.8, 0), (0.85, -7), (0.9, 0), (0.92, 30)),
    ),
    (
        ((0.1, -40), (0.12, -4), (0.2, 8), (0.28, 2), (0.33, -12), (0.36, -40), (0.2, -46)),
        ((0.42, 40), (0.45, -4), (0.55, -10), (0.63, 2), (0.66, 40), (0.55, 46)),
        ((0.76, -30), (0.78, 4), (0.86, 6), (0.88, -30)),
    ),
)


def koi(R=0.62, a0=30, a1=316, gemuk=1.0, belang=0, nama="koi"):
    """c: ikan koi melingkar. Sudut naik berlawanan jarum jam (y ke atas)."""
    b = Benda(nama)
    W = (
        (0, 15),
        (0.02, 26),
        (0.045, 36),
        (0.08, 45),
        (0.14, 52),
        (0.24, 57),
        (0.36, 56),
        (0.5, 48),
        (0.65, 37),
        (0.8, 25),
        (0.92, 16),
        (1, 12),
    )

    def lebar(t):
        for (u, p), (v, q) in zip(W, W[1:]):
            if t <= v:
                k = (t - u) / (v - u)
                return (p + (q - p) * k) * gemuk / 200
        return W[-1][1] * gemuk / 200

    ar = 1 if a1 > a0 else -1
    sud = lambda t: radians(a0 + (a1 - a0) * t)

    def titik(t, off, z=0):
        a = sud(t)
        r = R + off * gemuk / 100
        return Vector((r * cos(a), r * sin(a), z))

    n, m = 300, 96
    bm = bmesh.new()
    lap = bm.verts.layers.float_color.new("belang")
    ring = []
    poli = [[(t * 400, o) for t, o in g] for g in BELANG[belang]]
    poli = [[tuple(v) for v in catmull([*g, g[0]], 60)][:-1] for g in poli]
    putih, kor = Vector(warna("#FFF8EE")[:3]), Vector(warna("#F0441F")[:3])
    for i in range(n + 1):
        t = i / n
        w = lebar(t)
        h = w * (0.86 + 0.16 * sin(min(t * 2.2, 1) * pi / 2))
        a = sud(t)
        v = []
        for k in range(m):
            f = 2 * pi * k / m
            off = w * cos(f)
            q = bm.verts.new(((R + off) * cos(a), (R + off) * sin(a), h * 1.02 + h * sin(f)))
            kena = 0
            if sin(f) > -0.55:
                for ds, do in ((0, 0), (0.6, 0), (-0.6, 0), (0, 0.6), (0, -0.6)):
                    kena += any(dalam_poligon((t * 400 + ds, off / gemuk * 100 + do), g) for g in poli) / 5
            c = putih.lerp(kor, kena)
            q[lap] = (*c, 1)
            v.append(q)
        ring.append(v)
    for p, q in zip(ring, ring[1:]):
        for k in range(m):
            bm.faces.new([p[k], p[(k + 1) % m], q[(k + 1) % m], q[k]])
    # moncong membulat
    d = titik(0, 0) - titik(0.01, 0)
    d.normalize()
    w0 = lebar(0)
    prev = ring[0]
    cz = Vector((0, 0, w0 * 0.88))
    c0 = titik(0, 0) + cz
    for g in (25, 50, 72):
        now = []
        for k in range(m):
            q = bm.verts.new(c0 + d * w0 * 0.8 * sin(radians(g)) + (ring[0][k].co - c0) * cos(radians(g)))
            q[lap] = (*putih, 1)
            now.append(q)
        for k in range(m):
            bm.faces.new([prev[k], now[k], now[(k + 1) % m], prev[(k + 1) % m]])
        prev = now
    bm.faces.new(prev)
    bm.faces.new(ring[-1])

    def kulit(t, p):
        c = t.nodes.new("ShaderNodeVertexColor")
        c.layer_name = "belang"
        t.links.new(c.outputs["Color"], p.inputs["Base Color"])
        v = t.nodes.new("ShaderNodeTexVoronoi")
        v.inputs["Scale"].default_value = 26 / gemuk
        k = t.nodes.new("ShaderNodeTexCoord")
        u = t.nodes.new("ShaderNodeBump")
        u.inputs["Strength"].default_value = 0.10
        u.inputs["Distance"].default_value = 0.01
        t.links.new(k.outputs["Object"], v.inputs["Vector"])
        t.links.new(v.outputs["Distance"], u.inputs["Height"])
        t.links.new(u.outputs["Normal"], p.inputs["Normal"])

    b.tambah("badan", bm, bahan("kulit koi", "shell", 0.2, lapis=0.9, sss=0.08, atur=kulit))
    mata = bahan("mata", "#080A10", 0.05, lapis=1.0)
    w = lebar(0.075)
    for s in (1, -1):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.05 * gemuk)
        b.tambah(
            f"mata {s}", bm, mata, letak=Matrix.Translation(titik(0.078, s * w * 0.74 / gemuk * 100, w * 1.42))
        )
    sirip = bahan("sirip", "#F2562F", 0.3, lapis=0.4, tembus=0.0, sss=0.25)

    def kipas(asal, arah, luar, garis, z0, z1, jumlah, nama):
        """Sirip berusuk: garis = (sudut awal, sudut akhir, panjang(u)); arah dan luar vektor satuan."""
        M, N = 72, 18
        bm = bmesh.new()
        g = []
        s0, s1, pj = garis
        for i in range(M + 1):
            u = i / M
            a = radians(s0 + (s1 - s0) * u)
            L = pj(u) * gemuk
            col = []
            for j in range(N + 1):
                r = 0.05 * gemuk + L * j / N
                e = arah * cos(a) + luar * sin(a)
                q = asal + e * r
                q.z = z0 + (z1 - z0) * (j / N) + 0.010 * gemuk * cos(u * jumlah * 2 * pi) * (j / N) ** 0.6
                col.append(bm.verts.new(q))
            g.append(col)
        for p, q in zip(g, g[1:]):
            for j in range(N):
                bm.faces.new([p[j], q[j], q[j + 1], p[j + 1]])
        ob = b.tambah(nama, bm, sirip)
        x = ob.modifiers.new("t", "SOLIDIFY")
        x.thickness = 0.012 * gemuk

    for s, k in ((1, 1.0), (-1, 0.72)):
        a = sud(0.22)
        ek = Vector((-sin(a), cos(a), 0)) * ar
        lu = Vector((cos(a), sin(a), 0)) * s
        w = lebar(0.22)
        kipas(
            titik(0.215, s * w * 0.86 / gemuk * 100),
            ek,
            lu,
            (18, 92, lambda u, k=k: k * (0.30 + 0.10 * sin(u * pi) - 0.10 * u)),
            w * 0.55,
            0.03,
            8,
            f"sirip {s}",
        )
    a = sud(1)
    ek = Vector((-sin(a), cos(a), 0)) * ar
    lu = Vector((cos(a), sin(a), 0))
    w = lebar(1)
    kipas(
        titik(0.985, 0),
        ek,
        lu,
        (-44, 44, lambda u: 0.30 + 0.17 * abs(2 * u - 1) ** 1.3),
        w * 0.9,
        0.04,
        13,
        "ekor",
    )
    # sirip punggung rebah
    bm = sapu(
        [
            titik(0.27 + 0.34 * i / 30, 4, (lambda t: lebar(t) * (1.95 + 0.0 * t))(0.27 + 0.34 * i / 30))
            for i in range(31)
        ],
        lambda t: (0.034 * sin(t * pi) ** 0.5 + 0.004) * gemuk,
        12,
        1.5,
    )
    b.tambah("punggung", bm, bahan("sirip putih", "#FFEFE2", 0.25, lapis=0.6, sss=0.15))
    # sungut
    a = sud(0)
    ek = Vector((-sin(a), cos(a), 0)) * -ar
    lu = Vector((cos(a), sin(a), 0))
    hal = bahan("sungut", "#F6D9C8", 0.3)
    for s in (1, -1):
        P0 = titik(0.012, s * 9, w * 1.0)
        b.tambah(
            f"sungut {s}",
            sapu(
                catmull(
                    [
                        P0,
                        P0 + ek * 0.07 * gemuk + lu * s * 0.06 * gemuk,
                        P0 + ek * 0.10 * gemuk + lu * s * 0.13 * gemuk,
                    ],
                    14,
                ),
                lambda t: 0.012 * gemuk * (1 - 0.6 * t),
                10,
            ),
            hal,
        )
    return b


def huruf_koi():
    b = Benda("c")
    k = koi()
    k.o.parent = b.o
    k.o.location = (0.88, 0.88, 0)
    return b, 1.72


def ukur():
    """h: penggaris kuning dan busur akrilik."""
    b = Benda("ukur")
    tinta = bahan("cat tinta", "ink", 0.5)
    kuning = bahan("plastik kuning", "gold", 0.3, lapis=0.4)
    putih = bahan("cat putih", "#F4F1EA", 0.6)
    ak = bahan("plastik mint", "#3FD6B0", 0.16, lapis=1.0, sss=0.1)
    g = (
        [(0, 0.5), (0, 1.05)]
        + busur(0.75, 1.05, 0.75, 180, 0, 60)[1:]
        + [(1.5, 0), (0.94, 0)]
        + busur(0.75, 1.05, 0.19, 0, 180, 30)
        + [(0.56, 0.5)]
    )
    b.tambah("busur", lempeng(g, 0.085), ak, halus=False, bevel=0.018)
    for d in range(0, 181, 5):
        a = radians(180 - d)
        p = d % 45 == 0
        m = d % 15 == 0
        r0, r1 = 0.715, (0.56 if p else 0.62 if m else 0.655)
        M = Matrix.Translation((0.75, 1.05, 0)) @ Matrix.Rotation(a, 4, "Z")
        b.tambah(
            f"derajat {d}",
            lempeng(
                kotak(r1, -0.008, r0, 0.008, 0.003) if p or m else kotak(r1, -0.005, r0, 0.005, 0.002),
                0.004,
                0.0855,
            ),
            putih,
            halus=False,
            letak=M,
        )
    for i in range(1, 9):
        b.tambah(
            f"mili {i}",
            lempeng(
                kotak(1.33 if i % 4 else 1.25, 1.05 - 0.115 * i - 0.005, 1.465, 1.05 - 0.115 * i + 0.005, 0.002),
                0.004,
                0.0855,
            ),
            putih,
            halus=False,
        )
    lub = [(0.28 + 0.072 * cos(2 * pi * k / 40), 2.80 + 0.072 * sin(2 * pi * k / 40)) for k in range(40)]
    b.tambah(
        "penggaris", lempeng(kotak(0, 0, 0.56, 3, 0.06), 0.075, 0.088, [lub]), kuning, halus=False, bevel=0.014
    )
    z = 0.1635
    for i in range(1, 53):
        y = 0.05 * i + 0.03
        p = i % 10 == 0
        s = i % 5 == 0
        L = 0.24 if p else 0.17 if s else 0.11
        b.tambah(
            f"garis {i}",
            lempeng(
                kotak(0.02, y - (0.009 if p else 0.006), 0.02 + L, y + (0.009 if p else 0.006), 0.003), 0.003, z
            ),
            tinta,
            halus=False,
        )
        if p:
            c = bpy.data.curves.new(f"angka {i}", "FONT")
            c.body = str(i // 10)
            c.size = 0.20
            c.extrude = 0.0015
            c.align_x = "CENTER"
            c.align_y = "CENTER"
            c.font = fon()
            c.materials.append(tinta)
            o = bpy.data.objects.new(c.name, c)
            bpy.context.scene.collection.objects.link(o)
            o.parent = b.o
            o.location = (0.40, y, z + 0.002)
    return b, 1.5


_f = {}


def fon():
    if "p" not in _f:
        _f["p"] = bpy.data.fonts.load(str(Path(__file__).with_name("Poppins-SemiBold.ttf")))
    return _f["p"]


def daun(P, L, lebar, sudut, angkat, mat, b, nama, lipat=0.35):
    """Daun meruncing dengan tulang tengah; P pangkal, sudut arah di bidang, angkat tinggi ujungnya."""
    M, N = 28, 12
    bm = bmesh.new()
    g = []
    e = Vector((cos(radians(sudut)), sin(radians(sudut)), 0))
    s = Vector((-e.y, e.x, 0))
    for i in range(M + 1):
        u = i / M
        w = lebar * (sin(pi * u**0.72) ** 0.85) * (1 - 0.25 * u)
        z = P[2] + angkat * sin(u * pi * 0.62)
        col = []
        for j in range(-N, N + 1):
            v = j / N
            q = Vector(P) + e * L * u + s * w * v
            q += e * (-0.10 * L * (v * v) * (1 - u) * 0)
            q.z = (
                z
                + w * lipat * abs(v) ** 1.4
                - 0.05 * L * (abs(v) ** 3)
                + 0.006 * cos(u * 7 * 2 * pi - abs(v) * 5) * (1 - abs(v)) * abs(v) * 4
            )
            col.append(bm.verts.new(q))
        g.append(col)
    for p, q in zip(g, g[1:]):
        for j in range(2 * N):
            bm.faces.new([p[j], q[j], q[j + 1], p[j + 1]])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    ob = b.tambah(nama, bm, mat)
    x = ob.modifiers.new("t", "SOLIDIFY")
    x.thickness = 0.008
    if "daun" in nama or nama in ("pucuk", "helai"):
        b.tambah(
            nama + " tulang",
            sapu(
                [
                    Vector(P) + e * L * u + Vector((0, 0, angkat * sin(u * pi * 0.62) + 0.004))
                    for u in [k / 16 * 0.93 for k in range(17)]
                ],
                lambda t: 0.0095 * (1 - 0.75 * t),
                8,
            ),
            bahan("tulang daun", "#8FD08A", 0.4),
        )
    return ob


def bunga(b, x, y, z, ukuran=1.0, mat=None, inti=None, helai=6, nama="bunga"):
    mat = mat or bahan("kelopak lilac", "#A98BF7", 0.45, sss=0.25)
    mat2 = bahan("kelopak lilac tua", "#8D6BEA", 0.45, sss=0.25)
    inti = inti or bahan("putik", "#F9B61F", 0.5, sss=0.15, atur=bintik(40, 0.8, 0.012))
    for lapis_, ms, sk, zz, geser in ((0, mat2, 1.0, 0, 30), (1, mat, 0.93, 0.05, 0)):
        for i in range(helai // 2 if helai % 2 == 0 else helai):
            a = 360 / (helai // 2 if helai % 2 == 0 else helai) * i + (60 if lapis_ else 0) + 30
            bm = bmesh.new()
            M, N = 22, 12
            g = []
            e = Vector((cos(radians(a)), sin(radians(a)), 0))
            s = Vector((-e.y, e.x, 0))
            for u_ in range(M + 1):
                u = u_ / M
                w = 0.155 * ukuran * sk * (sin(pi * min(u * 0.93 + 0.04, 1) ** 0.8) ** 0.6)
                col = []
                for j in range(-N, N + 1):
                    v = j / N
                    q = (
                        Vector((x, y, z + zz * ukuran))
                        + e * (0.36 * ukuran * sk * u * (1 - 0.10 * v * v))
                        + s * w * v
                    )
                    q.z += ukuran * (
                        0.10 * u**1.6 + 0.045 * v * v * sin(pi * u) - 0.05 * u**6 + 0.006 * cos(v * 9) * u
                    )
                    col.append(bm.verts.new(q))
                g.append(col)
            for p, q in zip(g, g[1:]):
                for j in range(2 * N):
                    bm.faces.new([p[j], q[j], q[j + 1], p[j + 1]])
            ob = b.tambah(f"{nama} {lapis_}{i}", bm, ms)
            t = ob.modifiers.new("t", "SOLIDIFY")
            t.thickness = 0.01 * ukuran
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=0.105 * ukuran)
    bmesh.ops.scale(bm, verts=bm.verts, vec=(1, 1, 0.7))
    b.tambah(nama + " inti", bm, inti, letak=Matrix.Translation((x, y, z + 0.105 * ukuran)))


def tanaman():
    """i: tanaman di pot kecil, titiknya bunga."""
    b = Benda("tanaman")
    pot = bahan("keramik putih", "shell", 0.25, lapis=0.6)
    tera = bahan("terakota", "#E2694A", 0.62, atur=bintik(30, 0.15, 0.01))
    h1 = bahan("daun muda", "#37B06A", 0.34, lapis=0.3, sss=0.12)
    h2 = bahan("daun tua", "#1F8A55", 0.34, lapis=0.3, sss=0.12)
    bt = bahan("batang", "#2C8C50", 0.45)
    b.tambah(
        "pot",
        bubut([(0, 0), (0.17, 0), (0.19, 0.015), (0.235, 0.42), (0.236, 0.44)], "y", 80),
        pot,
        letak=Matrix.Translation((0.28, 0, 0.3)),
    )
    b.tambah(
        "bibir",
        bubut(
            [
                (0.236, 0.42),
                (0.285, 0.42),
                (0.295, 0.43),
                (0.295, 0.585),
                (0.285, 0.597),
                (0.25, 0.597),
                (0.24, 0.58),
                (0, 0.56),
            ],
            "y",
            80,
        ),
        tera,
        letak=Matrix.Translation((0.28, 0, 0.3)),
    )
    b.tambah(
        "batang",
        sapu(
            catmull([(0.28, 0.5, 0.3), (0.275, 0.9, 0.3), (0.29, 1.35, 0.3), (0.28, 1.75, 0.28)], 40),
            lambda t: 0.036 - 0.016 * t,
            14,
        ),
        bt,
    )
    for i, y in enumerate((0.66, 1.0, 1.34)):
        daun((0.27, y, 0.3), 0.46, 0.135, 141, 0.05, h1, b, f"daun kiri {i}")
        daun((0.29, y + 0.1, 0.3), 0.46, 0.135, 39, 0.05, h2, b, f"daun kanan {i}")
    daun((0.28, 1.70, 0.28), 0.2, 0.055, 92, 0.02, h1, b, "pucuk")
    bunga(b, 0.28, 2.46, 0.03, 1.02)
    return b, 0.56


URUT = (pena, kabel, kamera, cabai, huruf_koi, ukur, tanaman)


# ---------------------------------------------------------------- benda tambahan untuk kartu proyek


def tomat():
    b = Benda("tomat")
    m = 120
    prof = [
        (0, 0.02),
        (0.12, 0.0),
        (0.3, 0.03),
        (0.44, 0.14),
        (0.5, 0.32),
        (0.47, 0.5),
        (0.36, 0.63),
        (0.22, 0.665),
        (0.1, 0.63),
        (0, 0.60),
    ]
    P = [tuple(v) for v in catmull(prof, 46)]
    b.tambah(
        "badan",
        bubut([(max(r, 0), h) for r, h in P], "z", m, bentuk=lambda i, a: 1 + 0.022 * cos(5 * a) * (i / 45)),
        bahan("kulit tomat", "#E5301C", 0.14, lapis=1.0, sss=0.15),
    )
    h = bahan("tangkai", "#4C9A2E", 0.42)
    for i in range(6):
        daun((0, 0, 0.665), 0.30, 0.05, 60 * i + 12, -0.035, h, b, f"kelopak {i}", lipat=0.2)
    b.tambah(
        "gagang",
        sapu(catmull([(0, 0, 0.62), (0.01, 0.02, 0.74), (0.05, 0.06, 0.84)], 12), lambda t: 0.032 + 0.01 * t, 14),
        h,
    )
    return b


def jeruk_nipis():
    """Irisan jeruk nipis tampak depan."""
    b = Benda("nipis")
    L = Matrix.Identity(4)
    b.tambah(
        "kulit",
        bubut([(0, 0), (0.44, 0), (0.47, 0.03), (0.47, 0.11), (0.45, 0.135), (0.42, 0.135)], "z", 96),
        bahan("kulit nipis", "#4FA83A", 0.3, lapis=0.4, atur=bintik(40, 0.3, 0.01)),
    )
    b.tambah(
        "albedo",
        bubut([(0.425, 0.13), (0.40, 0.14), (0, 0.14)], "z", 96),
        bahan("albedo", "#F1F6D8", 0.5, sss=0.2),
    )
    dg = bahan("daging nipis", "#A9D94E", 0.1, lapis=1.0, sss=0.4)
    for i in range(9):
        a0, a1 = radians(40 * i + 3), radians(40 * i + 37)
        c = (a0 + a1) / 2
        o = (0.055 * cos(c), 0.055 * sin(c))
        q = [
            (o[0] + 0.315 * cos(a0 + (a1 - a0) * k / 12), o[1] + 0.315 * sin(a0 + (a1 - a0) * k / 12))
            for k in range(13)
        ]
        b.tambah(f"juring {i}", lempeng([o] + q, 0.03, 0.135), dg, halus=False, bevel=0.02, seg=4)
    return b


def koin(angka, r=0.19):
    """Penanda bernomor."""
    b = Benda(f"koin {angka}")
    b.tambah(
        "piring",
        bubut([(0, 0), (r * 0.96, 0), (r, 0.015), (r, 0.065), (r * 0.93, 0.085), (0, 0.085)], "z", 72),
        bahan("penanda", "ink", 0.3, lapis=0.7),
        letak=Matrix.Translation((0, 0, 0.0)),
    )
    c = bpy.data.curves.new("angka", "FONT")
    c.body = str(angka)
    c.size = r * 1.5
    c.extrude = 0.006
    c.align_x = "CENTER"
    c.align_y = "CENTER"
    c.font = fon()
    c.materials.append(bahan("cat putih", "#F4F1EA", 0.6))
    o = bpy.data.objects.new("angka", c)
    bpy.context.scene.collection.objects.link(o)
    o.parent = b.o
    o.location = (0, -0.005, 0.088)
    return b


def pil(teks, lebar=1.1, tinggi=0.34):
    b = Benda("pil")
    b.tambah(
        "badan",
        lempeng(kotak(-lebar / 2, -tinggi / 2, lebar / 2, tinggi / 2, tinggi / 2 - 0.001, 14), 0.09),
        bahan("penanda", "ink", 0.3, lapis=0.7),
        halus=False,
        bevel=0.02,
    )
    c = bpy.data.curves.new("teks", "FONT")
    c.body = teks
    c.size = tinggi * 0.72
    c.extrude = 0.005
    c.align_x = "CENTER"
    c.align_y = "CENTER"
    c.font = fon()
    c.materials.append(bahan("cat putih", "#F4F1EA", 0.6))
    o = bpy.data.objects.new("teks", c)
    bpy.context.scene.collection.objects.link(o)
    o.parent = b.o
    o.location = (0, 0.0, 0.092)
    return b


def bingkai(w, h, lengan=0.42, tebal=0.085):
    """Empat sudut jendela bidik."""
    b = Benda("bingkai")
    m = bahan("satin putih", "shell", 0.28, lapis=0.6)
    for sx in (1, -1):
        for sy in (1, -1):
            P = (
                [(sx * (w / 2 - lengan), sy * h / 2)]
                + [
                    (sx * (w / 2 - 0.14 + 0.14 * sin(radians(a))), sy * (h / 2 - 0.14 + 0.14 * cos(radians(a))))
                    for a in range(0, 91, 15)
                ]
                + [(sx * w / 2, sy * (h / 2 - lengan))]
            )
            b.tambah(f"sudut {sx}{sy}", sapu([(x, y, tebal / 2) for x, y in P], lambda t: tebal / 2, 16), m)
    return b


def lembar(w=1.75, h=2.35):
    """Lembar jawaban ujian."""
    b = Benda("lembar")
    k = bahan("kertas putih", "#FFFFFF", 0.8)
    t = bahan("cat tinta", "ink", 0.5)
    a = bahan("garis abu", "#B9C2D0", 0.7)
    z = 0.016
    b.tambah("kertas", lempeng(kotak(-w / 2, -h / 2, w / 2, h / 2, 0.05), 0.014), k, halus=False)
    b.tambah(
        "judul",
        lempeng(kotak(-w / 2 + 0.17, h / 2 - 0.3, -w / 2 + 0.85, h / 2 - 0.2, 0.03), 0.003, z),
        t,
        halus=False,
    )
    b.tambah(
        "nama",
        lempeng(kotak(-w / 2 + 0.17, h / 2 - 0.46, w / 2 - 0.17, h / 2 - 0.44, 0.004), 0.002, z),
        a,
        halus=False,
    )
    isi = (1, 3, 0, 2, 1, 2)
    n = 6
    for i in range(n):
        y = h / 2 - 0.70 - i * (h - 0.95) / (n - 1)
        b.tambah(
            f"soal {i}",
            lempeng(kotak(-w / 2 + 0.17, y - 0.03, -w / 2 + 0.31, y + 0.03, 0.02), 0.002, z),
            a,
            halus=False,
        )
        for j in range(4):
            x = -w / 2 + 0.56 + j * 0.32
            c = busur(0, 0, 0.098, 0, 360, 36)[:-1]
            d = busur(0, 0, 0.078, 0, 360, 36)[:-1]
            L = Matrix.Translation((x, y, 0))
            if isi[i] == j:
                b.tambah(f"b{i}{j}", lempeng(c, 0.004, z), t, halus=False, letak=L)
            else:
                b.tambah(f"b{i}{j}", lempeng(c, 0.003, z, [d]), t, halus=False, letak=L)
    return b


def gawai(w, h, r, layar, tebal=0.09, tepi=0.075, nama="gawai", kamera=None):
    """Lempeng berlayar: tablet, ponsel, atau layar laptop."""
    b = Benda(nama)
    b.tambah(
        "badan",
        lempeng(kotak(-w / 2, -h / 2, w / 2, h / 2, r, 12), tebal),
        bahan("aluminium", "#C9CED6", 0.3, logam=0.9),
        halus=False,
        bevel=0.025,
        seg=4,
    )
    b.tambah(
        "kaca",
        lempeng(kotak(-w / 2 + 0.022, -h / 2 + 0.022, w / 2 - 0.022, h / 2 - 0.022, r - 0.02, 12), 0.006, tebal),
        bahan("kaca hitam", "#0A0C11", 0.06, lapis=1.0),
        halus=False,
    )
    lw, lh = w - 2 * tepi, h - 2 * tepi
    z = tebal + 0.0065
    rr = max(r - tepi, 0.03)
    P = kotak(-lw / 2, -lh / 2, lw / 2, lh / 2, rr, 10)
    atas, bukit = layar[0], layar[1:]
    b.tambah("layar", lempeng(P, 0.001, z), nyala(atas), halus=False)
    for i, (hx, dasar, amp, fr, fase) in enumerate(bukit):  # lanskap sederhana buatan sendiri
        y = lambda x: -lh / 2 + lh * (dasar + amp * sin(x * fr + fase) + amp * 0.45 * sin(x * fr * 2.3 + fase * 2))
        X = sorted(
            {
                round(v, 5)
                for v in [-lw / 2 + lw * k / 80 for k in range(81)]
                + [sg * (lw / 2 - rr + rr * sin(radians(g))) for g in range(0, 91, 6) for sg in (1, -1)]
            }
        )

        def batas(x):  # ikut sudut membulat layar
            d = max(abs(x) - (lw / 2 - rr), 0)
            return -lh / 2 + rr - (max(rr * rr - d * d, 0)) ** 0.5

        b.tambah(
            f"bukit {i}",
            lempeng(
                [(x, y(x)) for x in reversed(X)] + [(x, min(batas(x), y(x))) for x in X],
                0.0006,
                z + 0.0012 * (i + 1),
            ),
            nyala(hx),
            halus=False,
        )
    if kamera:
        b.tambah(
            "kamera",
            bubut([(0, 0), (0.03, 0), (0.03, 0.001), (0, 0.001)], "z", 24),
            bahan("hitam dalam", "#07090D", 0.6),
            letak=Matrix.Translation((*kamera, z + 0.008)),
        )
    return b


def nyala(hx):
    def f(t, p):
        p.inputs["Emission Color"].default_value = warna(hx)
        p.inputs["Emission Strength"].default_value = 0.62

    return bahan(f"layar {hx}", hx, 0.12, lapis=0.6, atur=f)


def laptop(w=3.3, h=2.1, layar=None):
    """Laptop terbuka rata: layar di atas, papan ketik di bawah."""
    b = gawai(w, h, 0.13, layar, 0.08, 0.1, "laptop")
    al = bahan("aluminium", "#C9CED6", 0.3, logam=0.9)
    tk = bahan("tombol", "#1A1D24", 0.5)
    y0 = -h / 2 - 0.05
    d = 2.15
    b.tambah(
        "engsel",
        sapu([(-w * 0.36 + w * 0.72 * i / 10, y0 + 0.02, 0.05) for i in range(11)], lambda t: 0.045, 14),
        bahan("kaca hitam", "#0A0C11", 0.06, lapis=1.0),
    )
    b.tambah("dek", lempeng(kotak(-w / 2, y0 - d, w / 2, y0, 0.13, 12), 0.11), al, halus=False, bevel=0.03, seg=4)
    X0, X1 = -w / 2 + 0.22, w / 2 - 0.22
    ky = y0 - 0.2
    baris = ((14, 0.13), (14, 0.2), (14, 0.2), (13, 0.2), (12, 0.2))
    for r_, (n, t) in enumerate(baris):
        cw = (X1 - X0) / n
        for i in range(n):
            b.tambah(
                f"t{r_}.{i}",
                lempeng(
                    kotak(X0 + cw * i + 0.012, ky - t + 0.012, X0 + cw * (i + 1) - 0.012, ky - 0.012, 0.022, 3),
                    0.022,
                    0.11,
                ),
                tk,
                halus=False,
                bevel=0.006,
                seg=2,
            )
        ky -= t
    for a_, e in ((X0, -1.02), (-0.98, 0.98), (1.02, X1)):
        b.tambah(
            f"spasi {a_}",
            lempeng(kotak(a_ + 0.012, ky - 0.2 + 0.012, e - 0.012, ky - 0.012, 0.022, 3), 0.022, 0.11),
            tk,
            halus=False,
            bevel=0.006,
            seg=2,
        )
    return b


def butir(x, y, r, i):
    b = Benda(f"butir {i}")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r)
    for v in bm.verts:
        v.co *= 1 + 0.12 * noise.noise(v.co * 14 + Vector((i, 0, 0)))
    b.tambah("b", bm, bahan("pakan", "#F2A32C", 0.55, sss=0.1))
    return b.salin(x, y, r * 0.8)


def daun_besar(nama="daun besar"):
    b = Benda(nama)
    h1 = bahan("daun lebar", "#1F9A63", 0.3, lapis=0.5, sss=0.1)
    daun((0, 0, 0.06), 2.1, 0.62, 90, 0.16, h1, b, "helai", lipat=0.22)
    b.tambah(
        "tangkai",
        sapu(catmull([(0, 0.03, 0.06), (-0.01, -0.25, 0.05), (-0.05, -0.55, 0.04)], 14), lambda t: 0.032, 12),
        bahan("batang", "#2C8C50", 0.45),
    )
    return b


def bunga_matahari():
    b = Benda("matahari")
    k = bahan("mahkota", "#FFC21F", 0.45, sss=0.25)
    k2 = bahan("mahkota tua", "#F5A60F", 0.45, sss=0.25)
    for lp, (jm, m, pj, z) in enumerate(((15, k2, 0.60, 0.02), (15, k, 0.54, 0.06))):
        for i in range(jm):
            a = 360 / jm * (i + 0.5 * lp)
            daun(
                (0.20 * cos(radians(a)), 0.20 * sin(radians(a)), z),
                pj,
                0.095,
                a,
                0.07,
                m,
                b,
                f"helai {lp}{i}",
                lipat=0.3,
            )
    b.tambah(
        "inti",
        bubut([(0, 0.19), (0.1, 0.186), (0.2, 0.165), (0.27, 0.12), (0.29, 0.05), (0.28, 0.02)], "z", 90),
        bahan("inti cokelat", "#5B3216", 0.7, atur=bintik(46, 1.0, 0.03, jenis="voronoi")),
    )
    return b


def penggaris_panjang(L=9.0, W=0.56):
    """Penggaris mendatar; garis ukur di tepi atas, angka di bawahnya."""
    b = Benda("penggaris panjang")
    tinta = bahan("cat tinta", "ink", 0.5)
    b.tambah(
        "badan",
        lempeng(kotak(0, 0, L, W, 0.06), 0.075),
        bahan("plastik kuning", "gold", 0.3, lapis=0.4),
        halus=False,
        bevel=0.014,
    )
    for i in range(1, int(L / 0.06)):
        x = 0.06 * i
        p = i % 10 == 0
        h = 0.24 if p else 0.17 if i % 5 == 0 else 0.11
        b.tambah(
            f"g{i}",
            lempeng(
                kotak(x - (0.009 if p else 0.006), W - 0.02 - h, x + (0.009 if p else 0.006), W - 0.02, 0.003),
                0.003,
                0.0755,
            ),
            tinta,
            halus=False,
        )
        if p:
            c = bpy.data.curves.new("angka", "FONT")
            c.body = str(i // 10)
            c.size = 0.19
            c.extrude = 0.0015
            c.align_x = "CENTER"
            c.align_y = "CENTER"
            c.font = fon()
            c.materials.append(tinta)
            o = bpy.data.objects.new("angka", c)
            bpy.context.scene.collection.objects.link(o)
            o.parent = b.o
            o.location = (x, 0.17, 0.0765)
    return b


def kawat(jalur, warna_, i, R=0.069, ujung=True):
    """Satu kabel mengikuti jalur 2D dengan belokan membulat; ujungnya tembaga."""
    b = Benda(f"kawat {i}")
    P = []
    for a, c, d in zip(jalur, jalur[1:], jalur[2:]):
        a, c, d = (Vector((*q, 0)) for q in (a, c, d))
        r = 0.18
        u, v = (a - c).normalized(), (d - c).normalized()
        s0, s1 = c + u * r, c + v * r
        if not P:
            P += [a.lerp(s0, k / 14) for k in range(14)]
        P += [(s0 * (1 - t) ** 2 + c * 2 * t * (1 - t) + s1 * t * t) for t in [k / 12 for k in range(13)]]
    P += [P[-1].lerp(Vector((*jalur[-1], 0)), k / 6) for k in range(1, 7)]
    P = [Vector((p.x, p.y, R)) for p in P]
    b.tambah("selubung", sapu(P, lambda t: R, 20, bulat=False), bahan(f"kabel {warna_}", warna_, 0.32, lapis=0.25))
    if ujung:
        d = (P[-1] - P[-2]).normalized()
        b.tambah(
            "tembaga",
            sapu([P[-1] + d * (0.14 * k / 6 - 0.02) for k in range(7)], lambda t: R * 0.52, 14),
            bahan("tembaga", "#F0995E", 0.28, logam=0.75),
        )
    return b
