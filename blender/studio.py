"""Mengatur cahaya, kamera, dan kertas, lalu merender. Pemakaian:
blender -b -P studio.py -- <huruf dipisah koma|semua> <keluaran.png> <px per satuan> <sampel>"""

import bpy
import sys
import os

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
import benda as B
from math import radians, atan, tan
from mathutils import Vector

arg = sys.argv[sys.argv.index("--") + 1 :]
nama, keluar, skala, sampel = arg[0], arg[1], float(arg[2]), int(arg[3])
sc = bpy.context.scene
PANEL = dict(
    pena=("#7CCBF7", 2.24),
    kabel=("#14264D", 1.96),
    kamera=("#FFC23D", 2.42),
    cabai=("#3FC4A2", 1.14),
    huruf_koi=("#2C66E3", 2.24),
    ukur=("#B7A2F8", 1.96),
    tanaman=("#FF7F61", 1.14),
)


def alas(x0, x1, y0, y1, hx, i=0):
    m = B.Benda(f"kertas {i}")
    m.tambah(
        "k",
        B.lempeng([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.02, -0.02),
        B.bahan(f"kertas {hx}", hx, 0.85, Specular_IOR_Level=0.2),
        halus=False,
    )


import adegan as A

if nama.startswith("adegan:"):
    f = getattr(A, nama[7:])
    x, T0, T1, hx = f.ukuran
    alas(-2, x + 2, T0 - 2, T1 + 2, hx)
    f(B)
else:
    pilih = [f for f in B.URUT if nama == "semua" or f.__name__ in nama.split(",")]
    if nama in A.BARIS:
        pilih = [f for f in B.URUT if f.__name__ in A.BARIS[nama]]
    T0, T1 = -0.45, 3.45
    x = 0
    LB = {"bawah": dict(huruf_koi=3.06, ukur=2.76, tanaman=1.94)}.get(nama, {})
    for f in pilih:
        o, w = f()
        hx, lebar = PANEL[f.__name__]
        lebar = LB.get(f.__name__, lebar)
        alas(x, x + lebar, T0, T1, hx, f.__name__)
        o.salin(x + (lebar - w) / 2)
        x += lebar


def area(nama, letak, tuju, ukuran, daya, warna_, ukuran_y=None):
    l = bpy.data.lights.new(nama, "AREA")
    l.shape = "RECTANGLE"
    l.size = ukuran
    l.size_y = ukuran_y or ukuran
    l.energy = daya
    l.color = warna_
    o = bpy.data.objects.new(nama, l)
    sc.collection.objects.link(o)
    o.location = letak
    o.rotation_euler = (Vector(tuju) - Vector(letak)).to_track_quat("-Z", "Y").to_euler()
    return o


c = x / 2
area("utama", (c - 6.5, 8.0, 7.5), (c, 1.4, 0), 4.2, 1500 * max(1, x / 9), (1, 0.965, 0.91), 4.2)
area("isi", (c + 8, -4, 7), (c, 1.4, 0), 6, 240 * max(1, x / 9), (0.86, 0.92, 1))
a = area("atas", (c, 1.5, 11), (c, 1.5, 0), max(x, 5), 230 * max(1, x / 9), (1, 1, 1), 3)
a.visible_glossy = False
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.9, 0.95, 1, 1)
bg.inputs[1].default_value = 0.42
cam = bpy.data.cameras.new("k")
ko = bpy.data.objects.new("k", cam)
sc.collection.objects.link(ko)
sc.camera = ko
jarak = max(26 * x / 13.1, 11)
ko.location = (c, (T0 + T1) / 2, jarak)
cam.sensor_fit = "HORIZONTAL"
cam.sensor_width = 36
cam.lens = 36 * jarak / x
sc.render.resolution_x = round(x * skala)
sc.render.resolution_y = round((T1 - T0) * skala)
sc.render.resolution_percentage = 100
sc.render.engine = "CYCLES"
cy = sc.cycles
cy.samples = sampel
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.02
cy.use_denoising = True
cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 10
cy.transmission_bounces = 10
cy.caustics_reflective = False
cy.caustics_refractive = False
pr = bpy.context.preferences.addons["cycles"].preferences
for k in ("OPTIX", "CUDA"):
    try:
        pr.compute_device_type = k
        pr.get_devices()
        d = [q for q in pr.devices if q.type == k]
        if d:
            for q in pr.devices:
                q.use = q.type == k
            cy.device = "GPU"
            cy.denoising_use_gpu = True
            break
    except Exception as e:
        print(e)
sc.view_settings.view_transform = "Khronos PBR Neutral"
sc.view_settings.exposure = 0
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = keluar
bpy.ops.render.render(write_still=True)
print("SELESAI", keluar, x)
