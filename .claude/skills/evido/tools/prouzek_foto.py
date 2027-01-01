"""Odečet močového proužku z fotky – programově, bez AI (volá ho `prouzek.py foto`).

Na fotce je proužek na tmavém matném podkladu a vedle něj barevná stupnice výrobce (štítek dózy). Nástroj:
  1. najde proužek (dlouhý světlý pruh) a rozseká ho na políčka podle pravidelných rozestupů,
  2. ve zbytku fotky najde čtverečky stupnice a seskládá je do řad (i ve dvou sloupcích, fotka může být otočená),
  3. vyrovná barvy na bílou (podklad proužku, bílý štítek – každé políčko podle bílé kolem sebe),
  4. porovná každé políčko s řadou stupnice na téže fotce (CIEDE2000) a vybere nejbližší stupeň.
Výsledek je **návrh**: nejistá políčka označí a zápis udělá až `prouzek.py zapsat` po potvrzení uživatelem.
Barvy v PALETA slouží jen generátoru zkušebních fotek (testy) – odečet se řídí stupnicí na fotce.
"""
import math, os, sys
import numpy as np

# Profily: pořadí políček na proužku = pořadí řad na stupnici; u každého políčka možné řady stupnice (stupně zleva).
# Varianty = výrobci se liší počtem čtverečků v řadě. Hodnoty jsou ve tvaru pro `prouzek.py zapsat`.
STUPNE = {
    "leu": [["neg", "stopy", "1+", "2+", "3+"]],
    "nit": [["neg", "poz"], ["neg", "poz", "poz"]],
    "ubg": [["norm", "norm", "1+", "2+", "3+"], ["norm", "1+", "2+", "3+"]],
    "pro": [["neg", "stopy", "1+", "2+", "3+", "4+"], ["neg", "stopy", "1+", "2+", "3+"]],
    "ph": [["5", "6", "6.5", "7", "7.5", "8", "8.5"], ["5", "6", "7", "8", "9"]],
    "bld": [["neg", "stopy", "stopy", "1+", "2+", "3+"], ["neg", "stopy", "1+", "2+", "3+"]],
    "sg": [["1.000", "1.005", "1.010", "1.015", "1.020", "1.025", "1.030"]],
    "ket": [["neg", "stopy", "1+", "2+", "3+", "4+"], ["neg", "stopy", "1+", "2+", "3+"]],
    "bil": [["neg", "1+", "2+", "3+"]],
    "glu": [["neg", "stopy", "1+", "2+", "3+", "4+"], ["neg", "stopy", "1+", "2+", "3+"]],
    "vc": [["neg", "1+", "2+", "3+", "4+"], ["neg", "stopy", "1+", "2+", "3+"]],
    "mal": [["10", "30", "80", "150"]],
    "cre": [["0.9 mmol/l", "4.4 mmol/l", "8.8 mmol/l", "17.7 mmol/l", "26.5 mmol/l"]],
    "ca": [["1.0 mmol/l", "2.5 mmol/l", "5.0 mmol/l", "7.5 mmol/l", "10 mmol/l"]],
}
PROFILY = {
    "urs14": ["leu", "nit", "ubg", "pro", "ph", "bld", "sg", "ket", "bil", "glu", "vc", "mal", "cre", "ca"],
    "urs11": ["leu", "nit", "ubg", "pro", "ph", "bld", "sg", "ket", "bil", "glu", "vc"],
    "urs10": ["leu", "nit", "ubg", "pro", "ph", "bld", "sg", "ket", "bil", "glu"],
}
JISTE_DE, ROZDIL_DE = 10.0, 2.5   # políčko je jisté: nejbližší stupeň do ΔE 10 a druhý nejbližší o 2,5 dál
PRACOVNI = 1000                   # delší strana obrázku pro hledání (px)

# ---------- barvy ----------
_M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
_BILA = np.array([0.95047, 1.0, 1.08883])


def lin(rgb):
    c = np.asarray(rgb, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lab_z_lin(l):
    xyz = l @ _M.T / _BILA
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def lab(rgb, bila=None):
    """sRGB → CIELAB; s `bila` (sRGB naměřené bílé) nejdřív vyrovná barvy tak, aby ta bílá byla neutrální."""
    l = lin(rgb)
    if bila is not None:
        l = l * (0.85 / np.maximum(lin(bila), 1e-4))
    return lab_z_lin(np.clip(l, 0, 1.2))


def de2000(a, b):
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
    L1, a1, b1 = a[..., 0], a[..., 1], a[..., 2]
    L2, a2, b2 = b[..., 0], b[..., 1], b[..., 2]
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2)
    Cm = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cm ** 7 / (Cm ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p, h2p = np.degrees(np.arctan2(b1, a1p)) % 360, np.degrees(np.arctan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p
    dh = h2p - h1p
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dh = np.where(C1p * C2p == 0, 0, dh)
    dHp = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh / 2))
    Lpm, Cpm = (L1 + L2) / 2, (C1p + C2p) / 2
    hs = h1p + h2p
    hpm = np.where(C1p * C2p == 0, hs, np.where(np.abs(h1p - h2p) <= 180, hs / 2, np.where(hs < 360, (hs + 360) / 2, (hs - 360) / 2)))
    T = (1 - 0.17 * np.cos(np.radians(hpm - 30)) + 0.24 * np.cos(np.radians(2 * hpm))
         + 0.32 * np.cos(np.radians(3 * hpm + 6)) - 0.20 * np.cos(np.radians(4 * hpm - 63)))
    Sl = 1 + 0.015 * (Lpm - 50) ** 2 / np.sqrt(20 + (Lpm - 50) ** 2)
    Sc, Sh = 1 + 0.045 * Cpm, 1 + 0.015 * Cpm * T
    Rt = -2 * np.sqrt(Cpm ** 7 / (Cpm ** 7 + 25 ** 7)) * np.sin(np.radians(60 * np.exp(-((hpm - 275) / 25) ** 2)))
    return np.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh))


# ---------- obraz ----------
def komponenty(maska):
    """Souvislé oblasti masky (8-sousedství) → seznam polí běhů [y, x_od, x_do) pro každou oblast."""
    rodic = []

    def koren(i):
        while rodic[i] != i:
            rodic[i] = rodic[rodic[i]]
            i = rodic[i]
        return i
    behy, predchozi = [], []
    for y in range(maska.shape[0]):
        d = np.diff(np.concatenate(([0], maska[y].astype(np.int8), [0])))
        od, do = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
        aktualni, j = [], 0
        for s, e in zip(od, do):
            i = len(behy)
            behy.append((y, s, e))
            rodic.append(i)
            while j < len(predchozi) and predchozi[j][2] < s:
                j += 1
            k = j
            while k < len(predchozi) and predchozi[k][1] <= e:
                a, b = koren(i), koren(predchozi[k][0])
                if a != b:
                    rodic[max(a, b)] = min(a, b)
                k += 1
            aktualni.append((i, s, e))
        predchozi = aktualni
    skupiny = {}
    for i, b in enumerate(behy):
        skupiny.setdefault(koren(i), []).append(b)
    return [np.array(v) for v in skupiny.values()]


def body(behy):
    ys = np.repeat(behy[:, 0], behy[:, 2] - behy[:, 1])
    xs = np.concatenate([np.arange(s, e) for _, s, e in behy])
    return xs, ys


def eroze(m, r):
    if r <= 0:
        return m
    p = np.pad(m, r, constant_values=False)
    out = np.ones_like(m)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out &= p[r + dy:r + dy + m.shape[0], r + dx:r + dx + m.shape[1]]
    return out


def vzorek(img, xs, ys):
    h, w = img.shape[:2]
    return img[np.clip(np.rint(ys).astype(int), 0, h - 1), np.clip(np.rint(xs).astype(int), 0, w - 1)]


# ---------- proužek ----------
def najdi_prouzek(img, lab_img, popredi):
    """Nejprotáhlejší oblast popředí = proužek. Vrací slovník s osou, šířkou a polohou políček (t od jednoho konce)."""
    H, W = popredi.shape
    nej = None
    for behy in komponenty(popredi):
        plocha = int((behy[:, 2] - behy[:, 1]).sum())
        if plocha < 0.002 * H * W:
            continue
        xs, ys = body(behy)
        c = np.array([xs.mean(), ys.mean()])
        cov = np.cov(np.stack([xs - c[0], ys - c[1]]))
        vl, vv = np.linalg.eigh(cov)
        protazeni = math.sqrt(vl[1] / max(vl[0], 1e-6))
        u = vv[:, 1]
        t = (xs - c[0]) * u[0] + (ys - c[1]) * u[1]
        delka = t.max() - t.min()
        if protazeni < 5 or delka < 0.2 * max(H, W):
            continue
        if nej is None or protazeni > nej["protazeni"]:
            v = np.array([-u[1], u[0]])
            s = (xs - c[0]) * v[0] + (ys - c[1]) * v[1]
            sirka = np.percentile(s, 98) - np.percentile(s, 2)
            c = c + v * (np.percentile(s, 98) + np.percentile(s, 2)) / 2
            nej = dict(protazeni=protazeni, c=c, u=u, v=v, t0=t.min(), t1=t.max(), sirka=sirka, behy=behy)
    return nej


def profil_prouzku(img, P):
    t = np.arange(P["t0"], P["t1"] + 1)
    s = np.linspace(-0.3, 0.3, 7) * P["sirka"]
    xs = P["c"][0] + t[:, None] * P["u"][0] + s[None, :] * P["v"][0]
    ys = P["c"][1] + t[:, None] * P["u"][1] + s[None, :] * P["v"][1]
    return t, np.median(vzorek(img, xs, ys).astype(float), axis=1)


def bila_z(rgb):
    """Bílá z řady barev: světlé a málo barevné body (podklad proužku, štítek)."""
    L = lab(rgb)
    C = np.hypot(L[:, 1], L[:, 2])
    svetle = L[:, 0] >= np.percentile(L[:, 0], 70)
    vyber = svetle & (C < 14)
    return np.median(rgb[vyber if vyber.sum() >= 3 else svetle], axis=0)


def behy_1d(m):
    d = np.diff(np.concatenate(([0], m.astype(np.int8), [0])))
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


def policka(img, P, n):
    """Polohy n políček podél proužku (t-souřadnice středů), délka políčka, rozestup a co bylo doplněno."""
    t, prof = profil_prouzku(img, P)
    bila = bila_z(prof)
    d = de2000(lab(prof, bila), lab(bila, bila))
    d = np.convolve(d, np.ones(3) / 3, mode="same")
    behy = [(a, b) for a, b in behy_1d(d > 7) if b - a >= 3]
    sloucene = []
    for a, b in behy:   # slít běhy rozdělené šumem
        if sloucene and a - sloucene[-1][1] <= 2:
            sloucene[-1] = (sloucene[-1][0], b)
        else:
            sloucene.append((a, b))
    if len(sloucene) < 2:
        return None
    delky = np.array([b - a for a, b in sloucene], float)
    sloucene = [x for x, l in zip(sloucene, delky) if l >= 0.35 * np.median(delky)]
    stredy = np.array([(a + b) / 2 for a, b in sloucene]) + t[0]
    rozd = np.diff(stredy)
    p0 = np.median(np.sort(rozd)[:max(1, len(rozd) // 2 + 1)])
    ok = rozd[(rozd > 0.6 * p0) & (rozd < 1.4 * p0)]
    rozestup = float(np.median(ok)) if len(ok) else float(p0)
    idx = np.rint((stredy - stredy[0]) / rozestup).astype(int)
    if len(set(idx)) >= 2:
        b_, a_ = np.polyfit(idx, stredy, 1)
        rozestup, zacatek = float(b_), float(a_)
    else:
        zacatek = float(stredy[0])
    delka = float(min(np.median([b - a for a, b in sloucene]), 0.9 * rozestup))
    nalezene = set(idx.tolist())
    k0, k1 = 0, int(idx.max())
    doplneno = [k for k in range(k0, k1 + 1) if k not in nalezene]
    # chybí políčka na kraji (velmi světlá): přidat ke špičce, dokud tam je místo, jinak k držátku
    prazdno = lambda k: (zacatek + k * rozestup - delka / 2) - P["t0"] if k <= k0 else P["t1"] - (zacatek + k * rozestup + delka / 2)
    drzatko_vpravo = prazdno(k1 + 1) > prazdno(k0 - 1)
    while k1 - k0 + 1 < n:
        spicka = k0 - 1 if drzatko_vpravo else k1 + 1
        if prazdno(spicka) >= 0.3 * rozestup:
            k = spicka
        else:
            k = k1 + 1 if drzatko_vpravo else k0 - 1
            if prazdno(k) < 0.3 * rozestup:
                break
        k0, k1 = min(k0, k), max(k1, k)
        doplneno.append(k)
    rada = list(range(k0, k1 + 1))
    if len(rada) > n:   # víc kandidátů než políček (stín, nečistota): okno s nejvýraznějšími barvami
        ti = lambda k: int(np.clip(round(zacatek + k * rozestup - t[0]), 0, len(d) - 1))
        sily = [sum(d[ti(k)] for k in rada[i:i + n]) for i in range(len(rada) - n + 1)]
        i = int(np.argmax(sily))
        rada = rada[i:i + n]
    return dict(stredy=[zacatek + k * rozestup for k in rada], doplneno=[k in doplneno for k in rada],
                delka=delka, rozestup=rozestup, nalezeno=len(sloucene))


def barvy_policek(img, P, pol):
    """Barva každého políčka (Lab) vyrovnaná podle bílého podkladu v mezerách vedle něj."""
    w = P["sirka"]
    s = np.linspace(-0.3, 0.3, 5) * w
    bod = lambda tt: (P["c"][0] + tt[:, None] * P["u"][0] + s[None, :] * P["v"][0],
                      P["c"][1] + tt[:, None] * P["u"][1] + s[None, :] * P["v"][1])
    # bílá podkladu podél proužku: mezery mezi políčky + volné konce, hladce proložená (mezery jsou úzké a JPEG
    # do nich rozmazává barvy sousedů → jedna mezera sama nestačí)
    st, roz, dl = pol["stredy"], pol["rozestup"], pol["delka"]
    tb = [t_ + roz / 2 for t_ in st[:-1]]
    tb += list(np.arange(P["t0"] + 0.03 * (P["t1"] - P["t0"]), min(st) - dl, max(2.0, roz / 3)))
    tb += list(np.arange(max(st) + dl, P["t1"] - 0.03 * (P["t1"] - P["t0"]), max(2.0, roz / 3)))
    tb = np.array(tb, float)
    if tb.size < 3:
        tb = np.array([t_ + roz / 2 for t_ in st[:-1]])
    wb = np.array([np.median(vzorek(img, *bod(np.array([t_]))).reshape(-1, 3).astype(float), axis=0) for t_ in tb])
    Lw = lab(wb)[:, 0]
    ok = Lw >= np.median(Lw) - 6   # pryč s mezerami zabarvenými sousedním políčkem
    for _ in range(2):
        koef = [np.polyfit(tb[ok], wb[ok, i], 1) for i in range(3)]
        fit = np.stack([np.polyval(k, tb) for k in koef], 1)
        odch = np.abs(wb - fit).max(1)
        ok = ok & (odch <= max(4.0, 2.5 * np.median(odch[ok])))
    out = []
    for tc in st:
        X, Y = bod(tc + np.linspace(-0.3, 0.3, 5) * dl)
        barva = np.median(vzorek(img, X, Y).reshape(-1, 3).astype(float), axis=0)
        out.append((barva, np.array([np.polyval(k, tc) for k in koef])))
    return out


# ---------- stupnice ----------
def najdi_ctverecky(img, lab_img, maska):
    """Čtverečky stupnice uvnitř masky (štítek): barevné nebo tmavší než okolní bílá, plné, zhruba čtvercové."""
    H, W = maska.shape
    L = lab_img[..., 0]
    C = np.hypot(lab_img[..., 1], lab_img[..., 2])
    B = 24   # místní bílá: světlý percentil v blocích
    hb, wb = math.ceil(H / B), math.ceil(W / B)
    mistni = np.zeros((hb, wb))
    for i in range(hb):
        for j in range(wb):
            blok = L[i * B:(i + 1) * B, j * B:(j + 1) * B][maska[i * B:(i + 1) * B, j * B:(j + 1) * B]]
            mistni[i, j] = np.percentile(blok, 90) if blok.size > 20 else np.nan
    if np.all(np.isnan(mistni)):
        return [], 0
    mistni = np.where(np.isnan(mistni), np.nanmedian(mistni), mistni)
    Lb = np.kron(mistni, np.ones((B, B)))[:H, :W]
    bila_C = np.median(C[maska & (L >= Lb - 4)]) if (maska & (L >= Lb - 4)).any() else 0
    kand = maska & ((C > bila_C + 8) | (Lb - L > 10))
    r = 2
    kusy = []
    for behy in komponenty(eroze(kand, r)):
        xs, ys = body(behy)
        if xs.size < 40:
            continue
        x0, x1, y0, y1 = xs.min() - r, xs.max() + r + 1, ys.min() - r, ys.max() + r + 1
        bw, bh = x1 - x0, y1 - y0
        if not (0.5 <= bw / bh <= 2.0) or (xs.size / ((bw - 2 * r) * (bh - 2 * r))) < 0.6:
            continue
        stred = lab_img[ys, xs]
        if np.median(stred[:, 0]) < 40 and np.median(np.hypot(stred[:, 1], stred[:, 2])) < 8:
            continue   # černý text
        kusy.append((x0, y0, bw, bh))
    if not kusy:
        return [], 0
    vel = np.median([math.sqrt(bw * bh) for _, _, bw, bh in kusy])
    kusy = [k for k in kusy if 0.55 * vel <= k[2] <= 1.8 * vel and 0.55 * vel <= k[3] <= 1.8 * vel]
    return [dict(x=x0 + bw / 2, y=y0 + bh / 2, w=bw, h=bh, doplneno=False) for x0, y0, bw, bh in kusy], float(vel)


def rady(ctv, vel, otoceni):
    """Uspořádá čtverečky do řad v pořadí čtení (sloupce zleva, řady shora, v řadě zleva) pro dané otočení fotky."""
    rot = {0: lambda x, y: (x, y), 90: lambda x, y: (y, -x), 180: lambda x, y: (-x, -y), 270: lambda x, y: (-y, x)}[otoceni]
    body_ = sorted(((*rot(c["x"], c["y"]), c) for c in ctv), key=lambda b: b[1])
    radky = []
    for b in body_:
        if radky and abs(b[1] - np.mean([q[1] for q in radky[-1]])) <= 0.5 * vel:
            radky[-1].append(b)
        else:
            radky.append([b])
    rozd = [q[0] - p[0] for r in radky for p, q in zip(sorted(r)[:-1], sorted(r)[1:]) if q[0] - p[0] < 2.2 * vel]
    if not rozd:
        return [], 0
    roz = float(np.median(rozd))
    segmenty = []
    for r in radky:
        r = sorted(r, key=lambda b: b[0])
        seg = [r[0]]
        for b in r[1:]:
            pred = seg[-1]
            mezera = b[0] - pred[0]
            if mezera > 2.5 * roz:
                segmenty.append(seg)
                seg = [b]
                continue
            dopl = int(round(mezera / roz)) - 1   # světlý čtvereček uprostřed řady nenalezen → dopočítat polohu
            for k in range(1, dopl + 1):
                f = k / (dopl + 1)
                seg.append((pred[0] + (b[0] - pred[0]) * f, pred[1] + (b[1] - pred[1]) * f, None))
            seg.append(b)
        segmenty.append(seg)
    sloupce = []
    for sg in sorted(segmenty, key=lambda s: s[0][0]):
        for sl in sloupce:
            if abs(sl[0][0][0] - sg[0][0]) <= 3 * roz:
                sl.append(sg)
                break
        else:
            sloupce.append([sg])
    for sl in sloupce:   # mřížka: řady sdílejí polohy čtverečků → doplnit bledé čtverečky na začátku řady
        xs = sorted(b[0] for sg in sl for b in sg)
        mriz = []
        for x in xs:
            if mriz and x - mriz[-1][-1] <= 0.4 * roz:
                mriz[-1].append(x)
            else:
                mriz.append([x])
        mriz = [float(np.mean(m)) for m in mriz]
        for i, sg in enumerate(sl):
            idx = [int(np.argmin([abs(b[0] - m) for m in mriz])) for b in sg]
            if len(set(idx)) != len(idx) or idx != sorted(idx):
                continue
            y = float(np.mean([b[1] for b in sg]))
            podle = dict(zip(idx, sg))
            sl[i] = [podle.get(g, (mriz[g], y, None)) for g in range(0, max(idx) + 1)]
    poradi = [sg for sl in sloupce for sg in sorted(sl, key=lambda s: s[0][1])]
    zpet = {0: lambda x, y: (x, y), 90: lambda x, y: (-y, x), 180: lambda x, y: (-x, -y), 270: lambda x, y: (y, -x)}[otoceni]
    vysledek = []
    for sg in poradi:
        rada = []
        for x, y, c in sg:
            if c is None:
                X, Y = zpet(x, y)
                c = dict(x=X, y=Y, w=vel, h=vel, doplneno=True)
            rada.append(c)
        vysledek.append(dict(ctv=rada, krok=roz, rot=rot, zpet=zpet))
    return vysledek, roz


def varianta(klic, pocet):
    for v in STUPNE[klic]:
        if len(v) == pocet:
            return v
    return None


def usporadej_stupnici(ctv, vel, klice):
    """Vybere otočení, při kterém počty čtverečků v řadách odpovídají profilu. Vrací (řady, otočení) nebo (None, …)."""
    nej, nej_skore = None, -1
    for ot in (0, 90, 180, 270):
        r, roz = rady(ctv, vel, ot)
        if len(r) != len(klice):
            continue
        skore = 0.0
        for rada, k in zip(r, klice):
            n = len(rada["ctv"])
            if varianta(k, n):
                skore += 1
            elif varianta(k, n + 1):
                skore += 0.5
        if skore > nej_skore:
            nej, nej_skore = (r, ot), skore
    if not nej:
        return None, None
    r, ot = nej
    for rada, k in zip(r, klice):   # chybí první (světlý, negativní) čtvereček → doplnit před začátek řady
        n = len(rada["ctv"])
        if not varianta(k, n) and varianta(k, n + 1) and n >= 2:
            a = rada["rot"](rada["ctv"][0]["x"], rada["ctv"][0]["y"])
            b = rada["rot"](rada["ctv"][1]["x"], rada["ctv"][1]["y"])
            X, Y = rada["zpet"](2 * a[0] - b[0], 2 * a[1] - b[1])
            rada["ctv"].insert(0, dict(x=X, y=Y, w=vel, h=vel, doplneno=True))
    return r, ot


def barva_ctverecku(img, c):
    x0, y0 = c["x"] - c["w"] * 0.25, c["y"] - c["h"] * 0.25
    X, Y = np.meshgrid(np.linspace(x0, x0 + c["w"] * 0.5, 5), np.linspace(y0, y0 + c["h"] * 0.5, 5))
    barva = np.median(vzorek(img, X.ravel(), Y.ravel()).astype(float), axis=0)
    # místní bílá: prstenec kolem čtverečku
    uh = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    okoli = []
    for f in (0.85, 1.0):
        okoli.append(vzorek(img, c["x"] + np.cos(uh) * c["w"] * f, c["y"] + np.sin(uh) * c["h"] * f))
    return barva, bila_z(np.concatenate(okoli).astype(float))


# ---------- celek ----------
def nacti(cesta):
    from PIL import Image, ImageOps
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except ImportError:
        pass
    im = Image.open(cesta)
    datum = None
    try:
        dt = im.getexif().get_ifd(0x8769).get(36867) or im.getexif().get(306)
        if dt and len(dt) >= 10:
            datum = dt[:10].replace(":", "-")
    except Exception:
        pass
    im = ImageOps.exif_transpose(im).convert("RGB")
    im.thumbnail((PRACOVNI, PRACOVNI))
    return im, datum


def odecti(cesta, profil="urs14", poradi=None):
    """Hlavní funkce: vrací slovník s výsledky po políčkách nebo {'chyba': …}."""
    im, datum = nacti(cesta)
    img = np.asarray(im)
    lab_img = lab(img)
    klice = poradi or PROFILY[profil]
    n = len(klice)
    okraj = np.concatenate([lab_img[:8].reshape(-1, 3), lab_img[-8:].reshape(-1, 3),
                            lab_img[:, :8].reshape(-1, 3), lab_img[:, -8:].reshape(-1, 3)])
    pozadi = np.median(okraj, axis=0)
    if pozadi[0] > 60:
        return dict(chyba="Podklad je světlý. Položte proužek na tmavou matnou podložku (tmavý stůl, černý papír) a vyfoťte znovu.", obraz=im)
    popredi = np.sqrt(((lab_img - pozadi) ** 2).sum(-1)) > 18
    P = najdi_prouzek(img, lab_img, popredi)
    if not P:
        return dict(chyba="Proužek jsem na fotce nenašel. Má ležet celý na tmavé podložce, rovně a ostře.", obraz=im)
    pol = policka(img, P, n)
    if not pol or len(pol["stredy"]) != n:
        return dict(chyba=f"Na proužku jsem nerozeznal {n} políček (profil {profil}). Zkontrolujte profil a ostrost fotky.",
                    obraz=im, P=P)
    pady = barvy_policek(img, P, pol)
    # stupnice = popředí mimo proužek
    mimo = popredi.copy()
    xs, ys = body(P["behy"])
    mimo[ys, xs] = False
    mimo = eroze(mimo, 1)
    ctv, vel = najdi_ctverecky(img, lab_img, mimo)
    r, ot = usporadej_stupnici(ctv, vel, klice) if ctv else (None, None)
    if not r:
        return dict(chyba=f"Stupnici výrobce jsem nenašel nebo nesedí na profil {profil} ({n} políček; na proužku vidím "
                          f"{pol['nalezeno']} barevných, ve stupnici {len(ctv)} čtverečků). Zkuste jiný --profil, případně "
                          "vyfoťte proužek vedle štítku dózy se stupnicí – celý štítek ostře, bez odlesku.",
                    obraz=im, P=P, pol=pol, ctv=ctv)
    sw = [[barva_ctverecku(img, c) for c in rada["ctv"]] for rada in r]

    def porovnej(poradi_pad):
        res, soucet = [], 0.0
        for k, (klic, rada, barvy) in enumerate(zip(klice, r, sw)):
            pb, pw = pady[poradi_pad[k]]
            pl = lab(pb, pw)
            stupne = varianta(klic, len(barvy))
            if not stupne:
                res.append(dict(klic=klic, hodnota=None, jiste=False, duvod=f"řada stupnice má {len(barvy)} čtverečků"))
                soucet += 30
                continue
            d = np.array([float(de2000(pl, lab(b, w))) for b, w in barvy])
            j = int(np.argmin(d))
            jine = [(d[i], stupne[i]) for i in range(len(d)) if stupne[i] != stupne[j]]
            d2, h2 = min(jine) if jine else (99, None)
            jiste = d[j] <= JISTE_DE and d2 - d[j] >= ROZDIL_DE
            res.append(dict(klic=klic, hodnota=stupne[j], de=round(float(d[j]), 1), jiste=bool(jiste),
                            druha=h2 if not jiste else None, de2=round(float(d2), 1), pad=poradi_pad[k], vybrany=j,
                            pad_doplnen=pol["doplneno"][poradi_pad[k]]))
            soucet += d[j]
        return res, soucet
    a, sa = porovnej(list(range(n)))
    b, sb = porovnej(list(range(n - 1, -1, -1)))
    vysledky = a if sa <= sb else b
    varovani = []
    bile = [w for _, w in pady] + [w for rada in sw for _, w in rada]
    if np.mean([max(w) >= 250 for w in bile]) > 0.3:   # přesvětlená bílá → barvy vyrovnané podle ní nesedí
        varovani.append("Fotka je přesvětlená (bílá je „uříznutá“), barvy nemusí sedět. Vyfoťte bez blesku a přímého slunce.")
        for x in vysledky:
            x["jiste"] = False
    if abs(sa - sb) <= 2 * n:
        varovani.append("Nejde poznat, kterým koncem proužek odpovídá stupnici – zkontrolujte kontrolní obrázek.")
    return dict(datum=datum, profil=profil, vysledky=vysledky, otoceni=ot, obraz=im, P=P, pol=pol, rady=r, varovani=varovani)


def kontrolni_obrazek(v, cesta):
    """Fotka s vyznačenými políčky a stupnicí (k ověření okem, i pro Clauda)."""
    from PIL import ImageDraw
    im = v["obraz"].copy()
    dr = ImageDraw.Draw(im)
    P, pol = v.get("P"), v.get("pol")
    vyber = {x["pad"]: x for x in v.get("vysledky", []) if "pad" in x}
    if P and pol:
        u, w = P["u"], P["v"]
        for i, tc in enumerate(pol["stredy"]):
            h, s = pol["delka"] / 2, P["sirka"] * 0.42
            rohy = [tuple(P["c"] + u * (tc + a * h) + w * (b * s)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            x = vyber.get(i)
            barva = (0, 200, 0) if x and x["jiste"] else (255, 140, 0)
            dr.polygon(rohy, outline=barva, width=2)
            pop = P["c"] + u * tc + w * (P["sirka"] * 0.9)
            dr.text(tuple(pop), str(i + 1) if not x else f"{i + 1}", fill=(255, 255, 0))
    for k, rada in enumerate(v.get("rady") or []):
        x = v["vysledky"][k] if k < len(v.get("vysledky", [])) else None
        for j, c in enumerate(rada["ctv"]):
            box = [c["x"] - c["w"] / 2, c["y"] - c["h"] / 2, c["x"] + c["w"] / 2, c["y"] + c["h"] / 2]
            sirka = 3 if x and x.get("vybrany") == j else 1
            dr.rectangle(box, outline=(255, 140, 0) if c["doplneno"] else (0, 160, 255), width=sirka)
        c = rada["ctv"][0]
        dr.text((c["x"] - c["w"] * 1.4, c["y"] - 5), str(k + 1), fill=(255, 0, 255))
    for c in v.get("ctv") or []:
        dr.rectangle([c["x"] - c["w"] / 2, c["y"] - c["h"] / 2, c["x"] + c["w"] / 2, c["y"] + c["h"] / 2], outline=(0, 160, 255))
    # oříznout na proužek a stupnici (zbytek fotky je jen podložka)
    body_ = []
    if P:
        for t_ in (P["t0"], P["t1"]):
            for sg in (-1, 1):
                body_.append(P["c"] + P["u"] * t_ + P["v"] * sg * P["sirka"])
    for rada in v.get("rady") or []:
        body_ += [np.array([c["x"], c["y"]]) for c in rada["ctv"]]
    body_ += [np.array([c["x"], c["y"]]) for c in v.get("ctv") or []]
    if len(body_) >= 2:
        b = np.array(body_)
        okraj = 0.06 * max(im.size)
        x0, y0 = np.maximum(b.min(0) - okraj, 0)
        x1, y1 = np.minimum(b.max(0) + okraj, im.size)
        if (x1 - x0) * (y1 - y0) < 0.9 * im.size[0] * im.size[1]:
            im = im.crop((int(x0), int(y0), int(x1), int(y1)))
    os.makedirs(os.path.dirname(os.path.abspath(cesta)), exist_ok=True)
    im.save(cesta, "JPEG", quality=85)
    return cesta


# ---------- zkušební fotka (jen pro testy) ----------
PALETA = {   # vymyšlené barvy podobné běžným stupnicím – jen pro generátor, ne pro odečet
    "leu": [(238, 232, 200), (222, 212, 210), (205, 180, 205), (175, 140, 185), (140, 100, 160)],
    "nit": [(250, 246, 238), (240, 200, 210)],
    "ubg": [(245, 215, 180), (240, 192, 165), (235, 165, 150), (225, 140, 140), (210, 110, 120)],
    "pro": [(225, 235, 140), (200, 225, 140), (170, 210, 150), (140, 195, 160), (110, 175, 165), (80, 150, 150)],
    "ph": [(240, 150, 70), (235, 175, 70), (215, 192, 70), (180, 192, 75), (140, 175, 85), (100, 155, 100), (60, 130, 125)],
    "bld": [(240, 200, 90), (215, 200, 90), (190, 196, 95), (150, 178, 92), (100, 148, 90), (55, 108, 82)],
    "sg": [(25, 85, 95), (45, 98, 88), (72, 112, 80), (102, 122, 70), (132, 132, 60), (160, 142, 55), (188, 152, 50)],
    "ket": [(245, 215, 190), (240, 190, 180), (225, 150, 160), (200, 110, 140), (165, 75, 120), (130, 50, 100)],
    "bil": [(245, 238, 205), (232, 212, 185), (212, 186, 172), (190, 160, 160)],
    "glu": [(130, 200, 212), (140, 200, 170), (152, 182, 122), (155, 155, 90), (140, 120, 70), (110, 85, 55)],
    "vc": [(95, 150, 195), (130, 170, 172), (162, 186, 140), (192, 196, 110), (218, 206, 90)],
    "mal": [(232, 236, 222), (200, 225, 212), (165, 205, 210), (125, 180, 205)],
    "cre": [(245, 238, 196), (220, 225, 168), (185, 205, 150), (150, 180, 140), (115, 155, 130)],
    "ca": [(200, 220, 236), (190, 190, 226), (180, 160, 210), (170, 130, 195), (160, 100, 180)],
}


def vyrob_ukazku(cesta, stupne=None, seed=1, dva_sloupce=False, uhel=7.0, otoceni_stupnice=0, profil="urs14"):
    """Umělá fotka proužku vedle stupnice (osvětlení s přechodem a barevným nádechem, šum, JPEG).
    stupne = {klic: index stupně}; vrací použité indexy."""
    from PIL import Image, ImageDraw
    rng = np.random.default_rng(seed)
    klice = PROFILY[profil]
    stupne = dict(stupne or {})
    for k in klice:
        stupne.setdefault(k, int(rng.integers(0, len(PALETA[k]))))
    W, H = 2100, 1350
    bg = np.full((H, W, 3), (38, 40, 44), float)
    foto = Image.fromarray(bg.astype(np.uint8))
    # stupnice (štítek)
    sq, gap = 34, 14
    radku = (len(klice) + 1) // 2 if dva_sloupce else len(klice)
    sl_w = 110 + 7 * (sq + gap)
    stit = Image.new("RGB", (40 + sl_w * (2 if dva_sloupce else 1), 60 + radku * (sq + 26)), (246, 245, 240))
    d = ImageDraw.Draw(stit)
    for i, k in enumerate(klice):
        sl, ra = (i // radku, i % radku) if dva_sloupce else (0, i)
        x0, y0 = 20 + sl * sl_w, 30 + ra * (sq + 26)
        d.text((x0, y0 + 10), k.upper(), fill=(20, 20, 20))
        for j, barva in enumerate(PALETA[k]):
            xs = x0 + 70 + j * (sq + gap)
            d.rectangle([xs, y0, xs + sq, y0 + sq], fill=barva)
            d.text((xs + 2, y0 + sq + 3), STUPNE[k][0][j][:5] if j < len(STUPNE[k][0]) else "", fill=(60, 60, 60))
    stit = stit.rotate(otoceni_stupnice, expand=True)
    foto.paste(stit, (W - stit.width - 60, 60))
    # proužek
    pad, roz, sirka = 40, 62, 54
    delka = 18 + len(klice) * roz + 260
    pr = Image.new("RGB", (delka, sirka), (241, 241, 237))
    d = ImageDraw.Draw(pr)
    for i, k in enumerate(klice):
        b = np.array(PALETA[k][stupne[k]], float) + rng.normal(0, 3, 3)
        x = 18 + i * roz
        d.rectangle([x, 7, x + pad, 7 + pad], fill=tuple(np.clip(b, 0, 255).astype(int)))
    maska = Image.new("L", pr.size, 255)
    pr, maska = pr.rotate(uhel, expand=True), maska.rotate(uhel, expand=True)
    foto.paste(pr, (60, H - pr.height - 60), maska)
    a = np.asarray(foto).astype(float)
    xx = np.linspace(0.74, 0.98, W)[None, :, None]
    yy = np.linspace(1.0, 0.92, H)[:, None, None]
    a = a * xx * yy * np.array([1.04, 1.0, 0.9]) + rng.normal(0, 3.5, a.shape)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(cesta, "JPEG", quality=88)
    return stupne
