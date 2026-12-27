"""Susunan benda untuk tiap kartu. ukuran = (lebar, y bawah, y atas, warna kertas); 1 satuan = 100 piksel kartu."""

import math

BARIS = dict(atas=("pena", "kabel", "kamera", "cabai"), bawah=("huruf_koi", "ukur", "tanaman"))


def ukuran(*u):
    def f(g):
        g.ukuran = u
        return g

    return f


def tanpa(benda, *kata):
    """Menyembunyikan bagian yang namanya memuat salah satu kata."""
    for o in [*benda.o.children_recursive]:
        if any(k in o.name for k in kata):
            o.hide_render = True
    return benda


def pensil(B, x, y, a, k, z=0.02):
    """Pena dengan ujung tepat di (x, y), badan mengarah ke sudut a dari atas."""
    p = tanpa(B.pena()[0], "garis")
    r = math.radians(a)
    return p.salin(x - k * 0.28 * math.cos(r), y - k * 0.28 * math.sin(r), z, a, k)


LANGIT = (
    "#BFE8E2",
    ("#7CC9BD", 0.46, 0.07, 2.1, 0.4),
    ("#3E9D92", 0.30, 0.07, 2.8, 2.0),
    ("#1D6B69", 0.13, 0.06, 3.4, 4.2),
)
SENJA = (
    "#FFD9A8",
    ("#FF9E7A", 0.48, 0.07, 2.3, 1.0),
    ("#D8607E", 0.30, 0.07, 3.0, 2.6),
    ("#6D3B78", 0.13, 0.06, 3.6, 5.0),
)
MALAM = (
    "#F7C65A",
    ("#F0914A", 0.50, 0.05, 5.0, 1.0),
    ("#D9573B", 0.32, 0.06, 6.0, 2.6),
    ("#7E2F3E", 0.14, 0.05, 7.0, 5.0),
)


@ukuran(8.04, 0, 4.36, "#7CCBF7")
def desk(B):
    B.laptop(3.25, 2.05, LANGIT).salin(3.72, 1.78)
    B.gawai(2.15, 1.55, 0.14, SENJA, nama="tablet").salin(6.62, 1.44)
    B.gawai(0.86, 1.78, 0.15, MALAM, nama="ponsel").salin(1.02, 1.48)
    P = [
        (7.05, 1.16),
        (6.62, 1.58),
        (6.2, 1.24),
        (5.62, 1.48),
        (4.98, 2.04),
        (4.35, 1.68),
        (3.85, 1.18),
        (3.25, 1.68),
        (2.65, 2.08),
        (1.98, 1.68),
        (1.45, 1.34),
        (0.82, 1.68),
    ]
    b = B.Benda("garis")
    b.tambah("cat", B.sapuan(P, 0.2, 5, ekor=0.05, tinggi=0.03, m=700, n=40, kepala=0.01), B.cat_basah())
    b.salin(0, 0, 0.098)
    pensil(B, 7.05, 1.16, -38, 0.62, 0.13)


@ukuran(3.94, 0, 4.9, "#7CCBF7")
def desk_narrow(B):
    k = 0.92
    B.laptop(3.25, 2.05, LANGIT).salin(1.97, 1.98, 0, 0, k)
    B.gawai(1.75, 1.26, 0.13, SENJA, nama="tablet").salin(2.86, 0.72, 0.13)
    B.gawai(0.74, 1.5, 0.13, MALAM, nama="ponsel").salin(0.68, 0.86, 0.13)
    P = [
        (3.22, 0.52),
        (2.92, 0.84),
        (2.55, 0.60),
        (2.24, 0.98),
        (2.52, 1.52),
        (2.78, 2.05),
        (2.34, 2.44),
        (1.78, 2.06),
        (1.24, 2.34),
        (0.76, 1.98),
        (0.60, 1.34),
        (0.68, 0.74),
    ]
    b = B.Benda("garis")
    b.tambah("cat", B.sapuan(P, 0.17, 5, ekor=0.05, tinggi=0.03, m=700, n=36, kepala=0.01), B.cat_basah())
    b.salin(0, 0, 0.232)
    pensil(B, 3.22, 0.52, -34, 0.52, 0.26)


@ukuran(3.94, 0, 3.8, "#3FC4A2")
def bowl(B):
    c = tanpa(B.cabai()[0], "telur")
    c.salin(0.22, 0.60, 0, -66, 0.92)
    B.telur().salin(0.98, 1.72, 0, 20, 1.32)
    B.tomat().salin(2.62, 1.52, 0, 0, 1.1)
    B.jeruk_nipis().salin(3.34, 0.56, 0, 10, 0.95)
    for i, (x, y) in enumerate(((1.18, 0.28), (1.66, 2.06), (3.30, 1.98), (2.72, 0.36)), 1):
        B.koin(i, 0.175).salin(x, y, 0.0)


@ukuran(3.94, 0, 3.8, "#FFC23D")
def exam(B):
    B.lembar(1.7, 2.3).salin(1.12, 1.02)
    pensil(B, 2.155, 0.20, 0, 0.62)
    B.kamera()[0].salin(2.40, 0.34, 0, 0, 0.92)


@ukuran(3.94, 0, 3.8, "#FF7F61")
def plants(B):
    B.tanaman()[0].salin(1.97 - 0.28 * 0.67, 0.15, 0, 0, 0.67)
    B.bingkai(1.42, 2.08).salin(1.97, 1.15)
    B.bunga_matahari().salin(0.60, 1.40, 0, 0, 0.90)
    B.daun_besar().salin(3.36, 0.66, 0, 0, 0.78)


@ukuran(3.94, 0, 3.8, "#1D4CC2")
def pond(B):
    B.koi(0.80, 14, 150, 1.0, 0, "k1").salin(1.97, 1.22)
    B.koi(0.80, 194, 330, 1.0, 1, "k2").salin(1.97, 1.22)
    for i, (x, y, r) in enumerate(
        (
            (1.86, 1.32, 0.055),
            (2.08, 1.26, 0.045),
            (1.95, 1.12, 0.05),
            (2.12, 1.09, 0.035),
            (1.78, 1.16, 0.04),
            (0.62, 1.79, 0.045),
            (0.85, 0.56, 0.05),
            (3.2, 1.94, 0.05),
            (3.42, 0.79, 0.045),
            (0.42, 1.06, 0.035),
            (3.12, 0.46, 0.035),
        )
    ):
        B.butir(x, y, r, i)


@ukuran(8.04, 0, 3.3, "#B7A2F8")
def ruler(B):
    B.penggaris_panjang(9.2).salin(-0.42, 0.22)


@ukuran(3.94, 0, 5.9, "#B7A2F8")
def ruler_narrow(B):
    B.penggaris_panjang(5.2).salin(-0.42, 0.22)


@ukuran(3.94, 0, 3.8, "#0A5F5B")
def wires(B):
    for i, (w, y) in enumerate(zip(("sky", "lilac", "coral", "gold"), (2.62, 1.94, 1.26, 0.58))):
        B.kawat([(0.15 + 0.122 * i, -0.6), (0.15 + 0.122 * i, y), (0.80, y)], w, i, 0.058)


@ukuran(3.94, 0, 3.8, "#FFF1DC")
def pencil(B):
    b = B.Benda("garis")
    b.tambah(
        "cat",
        B.sapuan(
            [(0.24, 3.09), (0.9, 3.12), (1.7, 3.08), (2.62, 3.13)],
            0.13,
            8,
            ekor=0.0,
            tinggi=0.022,
            m=300,
            n=30,
            kepala=0.05,
        ),
        B.cat_basah(),
    )
    pensil(B, 2.62, 3.13, -58, 0.56, 0.05)


@ukuran(3.94, 0, 1.16, "#FFC23D")
def camera(B):
    B.kamera()[0].salin(2.62, -0.22, 0, 0, 0.80)


@ukuran(3.94, 0, 1.16, "#14264D")
def cable(B):
    for j, w in enumerate(("gold", "coral", "lilac", "sky")):
        y = 0.37 + 0.14 * j
        B.kawat([(4.4, y), (3.6, y), (3.02, y)], w, j, ujung=False)
    k = tanpa(B.kabel()[0], "lengkung", "tegak", "tembaga", "1.22")
    k.salin(2.72 + 0.33, 0.58 - 0.28, 0, 90, 1.0)
    k.o.location = (3.03, 0.30, 0)
