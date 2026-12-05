"""
VOYAGE À TRAVERS LA FRANCE — prévisualisation 3D (Blender 4.2 → 5.x)
=====================================================================
Plan-séquence unique de 18 s (432 images à 24 i/s), caméra « drone » animée
en courbes de Bézier (poignées AUTO_CLAMPED) :

  0–3 s   PARIS      lever du soleil, boulevard, contournement de la tour Eiffel,
                     plongée vers les quais, accélération le long de la Seine
  3–6 s   LOIRE      jardins à la française, tours et toits de Chambord, allée d'arbres
  6–9 s   NORMANDIE  falaises et arches d'Étretat, rase-vagues, orbite du Mont-Saint-Michel
  9–12 s  PROVENCE   lavande du Luberon, Gordes, Colorado provençal, gorges du Verdon
 12–18 s  ALPES      lac d'Annecy, vallée, nuages, révélation et grande orbite du Mont-Blanc

UTILISATION
  Blender ▸ onglet Scripting ▸ Ouvrir ce fichier ▸ Exécuter (Alt+P).
  Construction ≈ 1 à 3 min. Une nouvelle scène « Voyage_France_Previz » est créée
  (les autres scènes ne sont pas touchées). Un rapport est écrit dans le texte
  « Rapport_construction ».

MODIFIER LA TRAJECTOIRE
  • Dans Blender : objet CAM_Drone (Graph Editor), repères CLE_xxx = points clés,
    courbe orange « Trajectoire_camera » = tracé, marqueurs de timeline = régions.
  • Dans ce script : fonction camera_keys() — chaque clé = image, position,
    point visé, focale, libellé. Relancer le script pour reconstruire.

ÉCHELLE : 1 unité ≈ 4,7 m (tour Eiffel = 72 u). Géographie compressée, non cartographique.
"""

# ---------------------------------------------------------------------------
#  MONDE PROCÉDURAL — pur Python (aucune dépendance à bpy)
#  Unités : 1 BU ≈ 4,7 m (tour Eiffel = 70 BU). Géographie compressée.
#  Axe X = progression du voyage (ouest → est), Y = nord.
# ---------------------------------------------------------------------------
import math

FPS = 24
FRAME_START, FRAME_END = 1, 432          # 18 s

# ---------------------------------------------------------------- utilitaires
def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v

def smooth(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)

def lerp(a, b, t):
    return a + (b - a) * t

def _hash(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 2246822519) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return n / 4294967295.0

_GRAD = [(math.cos(a * math.pi / 8.0), math.sin(a * math.pi / 8.0)) for a in range(16)]

def vnoise(x, y, seed=0):
    """Bruit de gradient (type Perlin) 2D, sortie ~[-1, 1]."""
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    def g(i, j, dx, dy):
        gx, gy = _GRAD[int(_hash(i, j, seed) * 16.0) & 15]
        return gx * dx + gy * dy
    n00 = g(ix, iy, fx, fy)
    n10 = g(ix + 1, iy, fx - 1, fy)
    n01 = g(ix, iy + 1, fx, fy - 1)
    n11 = g(ix + 1, iy + 1, fx - 1, fy - 1)
    ux = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
    uy = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    nx0 = n00 + (n10 - n00) * ux
    nx1 = n01 + (n11 - n01) * ux
    return (nx0 + (nx1 - nx0) * uy) * 1.41

_CR, _SR = math.cos(0.65), math.sin(0.65)

def fbm(x, y, octaves=4, seed=0):
    s, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        s += amp * vnoise(x, y, seed + o * 17)
        norm += amp
        amp *= 0.5
        x, y = (x * _CR - y * _SR) * 2.03 + 3.1, (x * _SR + y * _CR) * 2.03 + 1.7
    return s / norm

def ridged(x, y, octaves=5, seed=0):
    """Bruit « crêtes » dans [0, 1] (arêtes montagneuses)."""
    s, amp, norm, w = 0.0, 1.0, 0.0, 1.0
    for o in range(octaves):
        n = 1.0 - abs(vnoise(x, y, seed + o * 31))
        n = n * n * w
        w = clamp(n * 1.8)
        s += amp * n
        norm += amp
        amp *= 0.5
        x, y = (x * _CR - y * _SR) * 2.07 + 5.3, (x * _SR + y * _CR) * 2.07 + 2.9
    return s / norm

# ------------------------------------------------------------- lieux (layout)
EIFFEL = (60.0, -45.0)
EIFFEL_H = 72.0
BOULEVARD_Y, BOULEVARD_HALF = 70.0, 9.0
CHAMBORD = (620.0, 40.0)
ALLEE_A, ALLEE_B = (690.0, 100.0), (800.0, 210.0)   # allée diagonale vers le nord-est
ETRETAT_ARCHE_X, ETRETAT_AIGUILLE_X = 1010.0, 1040.0
MSM = (1270.0, 430.0)
LAVANDE_RECT = (1440.0, 1580.0, 225.0, 385.0)
GORDES = (1640.0, 320.0)
COLORADO = (1740.0, 245.0)
VERDON_X0, VERDON_X1 = 1780.0, 2075.0
ANNECY = (2230.0, 200.0); ANNECY_RX, ANNECY_RY = 105.0, 34.0
ANNECY_Z = 40.0
MONT_BLANC = (2720.0, 200.0)
SEA_Z = 0.0
VERDON_WATER_Z = 10.0
SEINE_WATER_Z = -1.0

# ------------------------------------------------------------------- la Seine
def seine_y(x):
    return 30.0 * math.sin((x + 100.0) / 140.0)

def seine_polyline():
    pts = [(x, seine_y(x)) for x in range(-1400, 401, 10)]
    bend = [(425, -20), (446, -38), (462, -62), (473, -95), (479, -140),
            (481, -200), (481, -300), (478, -450), (470, -650), (455, -900),
            (440, -1200), (430, -1600)]
    return [(float(a), float(b)) for a, b in pts] + [(float(a), float(b)) for a, b in bend]

_SEINE = seine_polyline()

def _dist_seg(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    t = clamp((wx * vx + wy * vy) / (vx * vx + vy * vy + 1e-9))
    dx, dy = wx - t * vx, wy - t * vy
    return math.sqrt(dx * dx + dy * dy)

def dist_seine(x, y):
    if x < 380:
        # rapide : la Seine est une fonction de x à Paris
        best = 1e9
        for k in range(-3, 4):
            xx = x + k * 6.0
            d = math.hypot(x - xx, y - seine_y(xx))
            best = min(best, d)
        if x > 300 or y < -60:
            best = min(best, _dist_poly(x, y))
        return best
    return _dist_poly(x, y)

def _dist_poly(x, y):
    best = 1e9
    for i in range(len(_SEINE) - 1):
        ax, ay = _SEINE[i]; bx, by = _SEINE[i + 1]
        if min(ax, bx) - 60 > x or max(ax, bx) + 60 < x:
            continue
        best = min(best, _dist_seg(x, y, ax, ay, bx, by))
    return best

# ---------------------------------------------------------- côte normande
def cliff_coast_y(x):
    return 175.0 + 10.0 * math.sin(x / 37.0) + 5.0 * math.sin(x / 13.0)

def coast_y(x):
    return lerp(cliff_coast_y(x), 252.0, smooth(1140.0, 1200.0, x))

def verdon_y(x):
    return 215.0 + 16.0 * math.sin((x - 1800.0) / 55.0)

def rect_dist(x, y, x0, x1, y0, y1):
    dx = max(x0 - x, 0.0, x - x1)
    dy = max(y0 - y, 0.0, y - y1)
    return math.hypot(dx, dy)

# ------------------------------------------------------- fonction de hauteur
def height(x, y):
    # campagne de base (collines douces, toujours > 0)
    h = 2.5 + 5.0 * (fbm(x / 260.0, y / 260.0, 3, 1) * 0.5 + 0.5) + 0.8 * vnoise(x / 40.0, y / 40.0, 9)

    # ---- Paris : ville plate
    if x < 560:
        wP = 1.0 - smooth(0.0, 100.0, rect_dist(x, y, -420, 380, -260, 260))
        if wP > 0:
            h = lerp(h, 1.0, wP)

    # ---- Chambord : domaine plat
    if 380 < x < 1000:
        wC = 1.0 - smooth(0.0, 70.0, rect_dist(x, y, 520, 880, -140, 120))
        wC = max(wC, 1.0 - smooth(25.0, 70.0, _dist_seg(x, y, ALLEE_A[0], ALLEE_A[1], ALLEE_B[0], ALLEE_B[1])))
        if wC > 0:
            h = lerp(h, 2.5, wC)

    # ---- Normandie : plateau crayeux, falaises, baie
    if 840 < x < 1480:
        wNx = smooth(870.0, 950.0, x) * (1.0 - smooth(1160.0, 1240.0, x))
        hl = lerp(h, 30.0 + 3.0 * fbm(x / 60.0, y / 60.0, 3, 4), wNx)
        sea_x = smooth(890.0, 920.0, x) * (1.0 - smooth(1420.0, 1460.0, x))
        if sea_x > 0 and y > 60:
            cliffness = 1.0 - smooth(1130.0, 1180.0, x)
            d = coast_y(x) - y + 2.0 * vnoise(x / 9.0, y / 9.0, 5)   # >0 à terre
            hbeach = 0.6 - 9.0 * smooth(8.0, 45.0, -d)
            hflat = -0.25 + 0.6 * fbm(x / 25.0, y / 25.0, 3, 6) - 6.0 * smooth(620.0, 900.0, y)
            hs = lerp(hflat, hbeach, cliffness)
            prof = lerp(smooth(-30.0, 12.0, d), smooth(-4.0, 0.5, d), cliffness)
            hc = lerp(hs, hl, prof)
            h = lerp(hl, hc, sea_x)
        else:
            h = hl
        # Mont-Saint-Michel
        r = math.hypot(x - MSM[0], y - MSM[1])
        if r < 90:
            h += 24.0 * math.exp(-(r / 20.0) ** 2.5) + 3.0 * math.exp(-(r / 36.0) ** 2)
        # digue d'accès
        if abs(x - MSM[0]) < 2.6 and 245 < y < 412:
            h = max(h, 0.9)

    # ---- Provence
    if 1380 < x < 2140:
        wPr = smooth(1400.0, 1460.0, x) * (1.0 - smooth(2040.0, 2100.0, x))
        hp = 12.0 + 2.0 * fbm(x / 80.0, y / 80.0, 3, 7)
        # champs de lavande : plat
        x0, x1, y0, y1 = LAVANDE_RECT
        wL = 1.0 - smooth(0.0, 20.0, rect_dist(x, y, x0, x1, y0, y1))
        hp = lerp(hp, 12.0, wL)
        # Gordes : colline
        rg = math.hypot(x - GORDES[0], y - GORDES[1])
        hp += 42.0 * math.exp(-(rg / 48.0) ** 2)
        # Colorado provençal : crêtes ocres
        rk = math.hypot(x - COLORADO[0], y - COLORADO[1])
        mk = math.exp(-(rk / 85.0) ** 2)
        if mk > 0.01:
            hp += mk * (6.0 + 30.0 * ridged(x / 32.0, y / 32.0, 4, 11))
        # plateau du Verdon et gorges
        wV = smooth(1790.0, 1840.0, x)
        if wV > 0:
            plat = 58.0 + 4.0 * fbm(x / 50.0, y / 50.0, 3, 12)
            hp = lerp(hp, plat, wV)
        gx = smooth(1770.0, 1800.0, x) * (1.0 - smooth(2110.0, 2140.0, x))
        if gx > 0:
            dg = abs(y - verdon_y(x)) + 2.5 * vnoise(x / 14.0, y / 14.0, 13)
            prof = smooth(13.0, 36.0, dg) ** 0.7
            hg = 8.0 + (hp - 8.0) * prof
            hp = lerp(hp, hg, gx)
        h = lerp(h, hp, wPr)

    # ---- Alpes : lac d'Annecy, vallée, massif du Mont-Blanc
    if x > 2030:
        wA = smooth(2040.0, 2110.0, x)
        dy = abs(y - 200.0)
        floor_z = 44.0 + 110.0 * smooth(2320.0, 2480.0, x)
        e = math.hypot((x - ANNECY[0]) / ANNECY_RX, (y - ANNECY[1]) / ANNECY_RY)
        hv = lerp(32.0, floor_z, smooth(0.9, 1.12, e)) + 1.5 * vnoise(x / 30, y / 30, 14)
        side = smooth(60.0, 150.0, dy)
        if side > 0:
            m = 60.0 + 150.0 * ridged(x / 90.0, y / 90.0, 5, 15)
            hv = lerp(hv, hv + m, side)
        tm = smooth(2440.0, 2560.0, x)
        if tm > 0:
            r = math.hypot(x - MONT_BLANC[0], y - MONT_BLANC[1])
            wx = x + 40.0 * vnoise(x / 200.0, y / 200.0, 21)
            wy = y + 40.0 * vnoise(x / 200.0, y / 200.0, 22)
            hm = 140.0 + ridged(wx / 140.0, wy / 140.0, 6, 16) * (55.0 + 95.0 * math.exp(-(r / 260.0) ** 2))
            hm += 300.0 * math.exp(-(r / 165.0) ** 1.8)          # dôme glaciaire du Mont-Blanc
            for ang, rr, hh, ww in ((30, 175, 110, 40), (110, 190, 95, 44),
                                    (205, 165, 120, 36), (300, 200, 90, 46), (250, 125, 85, 32)):
                px = MONT_BLANC[0] + rr * math.cos(math.radians(ang))
                py = MONT_BLANC[1] + rr * math.sin(math.radians(ang))
                dd = math.hypot(x - px, y - py)
                if dd < 4 * ww:
                    hm += hh * math.exp(-(dd / ww) ** 1.6)
            hv = lerp(hv, hm, tm)
        h = lerp(h, hv, wA)

    # ---- la Seine (creusée en dernier)
    if x < 560 and y < 120:
        d = dist_seine(x, y)
        if d < 45:
            wP = 1.0 - smooth(0.0, 100.0, rect_dist(x, y, -420, 380, -260, 260))
            bank = lerp(smooth(16.0, 42.0, d), smooth(15.0, 17.5, d), wP)
            h = lerp(-3.0, h, bank)
    return h


def region_of(x):
    if x < 380: return "Paris"
    if x < 880: return "Loire"
    if x < 1420: return "Normandie"
    if x < 2080: return "Provence"
    return "Alpes"


# ---------------------------------------------------------------------------
#  TRAJECTOIRE CAMÉRA — points clés (image, position, visée, focale, libellé)
#  Le roulis (inclinaison « drone ») est calculé automatiquement d'après les
#  virages ; on peut l'ajuster avec la clé optionnelle 'roll' (degrés).
# ---------------------------------------------------------------------------
def _orbit(c, r, ang, z):
    a = math.radians(ang)
    return (c[0] + r * math.cos(a), c[1] + r * math.sin(a), z)

MB_SUMMIT_Z = None  # rempli à l'import (hauteur du sommet)

def _mb_target(z_off=-25.0):
    return (MONT_BLANC[0], MONT_BLANC[1], height(*MONT_BLANC) + z_off)

def camera_keys():
    K = []
    def k(f, p, t, lens, label, roll=None):
        K.append(dict(f=f, p=tuple(float(v) for v in p), t=tuple(float(v) for v in t),
                      lens=float(lens), label=label, roll=roll))
    EX, EY = EIFFEL
    # ---- pré-roulage (avant l'image 1, pour démarrer déjà en mouvement)
    k(-10, (-380, 135, 132), (-110, 45, 12), 24, "pre_roll")
    # ================= 1. PARIS (0–3 s) =================
    k(1,   (-330, 115, 120), (-60, 30, 10), 24, "Paris_lever_du_soleil")
    k(11,  (-240, 80, 34),   (-120, 70, 7), 22, "Paris_descente_boulevard")
    k(20,  (-150, 70, 6.5),  (-40, 66, 7), 20, "Paris_entre_immeubles")
    k(27,  (-82, 60, 18),    (EX, EY, 36), 24, "Paris_sortie_boulevard")
    k(34,  _orbit(EIFFEL, 46, 160, 34), (EX, EY, 34), 24, "Eiffel_contournement_O")
    k(42,  _orbit(EIFFEL, 44, 208, 30), (EX, EY, 30), 24, "Eiffel_contournement_SO")
    k(50,  _orbit(EIFFEL, 44, 256, 26), (EX + 6, EY + 10, 26), 24, "Eiffel_contournement_S")
    k(57,  _orbit(EIFFEL, 47, 302, 21), (EX + 90, EY + 50, 14), 24, "Eiffel_sortie_SE")
    k(63,  (130, 8, 13),     (198, 30, 5), 22, "Plongee_quais")
    k(68,  (195, 26.5, 6.2), (290, 10, 5), 22, "Quais_de_Seine")
    k(76,  (330, -3, 6.5),   (440, -30, 6), 22, "Seine_acceleration")
    # ================= 2. CHÂTEAUX DE LA LOIRE (3–6 s) =================
    k(84,  (420, -22, 18),   (520, -55, 8), 24, "Seine_vers_campagne")
    k(92,  (500, -75, 16),   (610, -10, 6), 24, "Campagne_approche_Chambord")
    k(100, (575, -72, 6),    (625, 25, 9), 22, "Jardins_entree")
    k(107, (612, -32, 5.2),  (650, 25, 11), 22, "Jardins_a_la_francaise")
    k(113, (652, -14, 9),    (680, 30, 16), 22, "Chambord_facade_sud")
    k(119, (679, 7, 16),     (690, 60, 24), 22, "Chambord_tour_SE")
    k(125, (668, 54, 38),    (697, 104, 16), 24, "Chambord_au_dessus_des_toits")
    k(131, (692, 99, 12),   (760, 170, 8), 22, "Allee_entree")
    k(137, (735, 145, 7),    (805, 215, 8), 22, "Allee_arbres")
    k(143, (783, 193, 7.5),  (850, 250, 15), 22, "Allee_sortie")
    # ================= 3. NORMANDIE (6–9 s) =================
    k(150, (842, 242, 26),   (930, 245, 40), 24, "Vers_la_cote")
    k(156, (905, 240, 46),   (995, 200, 22), 24, "Etretat_au_dessus_de_la_mer")
    k(163, (965, 222, 18),   (1012, 196, 12), 22, "Etretat_plongee_falaises")
    k(170, (1035, cliff_coast_y(1035) + 46, 11), (1100, 235, 4), 22, "Etretat_arches_aiguille")
    k(177, (1120, 252, 3.0), (1250, 380, 6), 22, "Rase_vagues")
    k(183, (1268, 323, 5.0), (MSM[0], MSM[1], 14), 24, "Baie_Mont_Saint_Michel")
    msm_t = (MSM[0], MSM[1], 24)
    for i in range(10):                      # 285° autour de l'abbaye
        ang = -60 + i * (285.0 / 9)
        z = 9 + 21 * smooth(0, 9, i)
        tgt = msm_t if i < 9 else (1320, 340, 14)
        k(189 + 5 * i, _orbit(MSM, 84, ang, z), tgt, 28, "MSM_orbite_%d" % round(ang))
    # ================= 4. PROVENCE (9–12 s) =================
    k(240, (1338, 302, 24),  (1460, 300, 12), 24, "Transition_Provence")
    k(246, (1465, 302, 16),  (1565, 290, 13), 22, "Champs_de_lavande")
    k(252, (1560, 290, 24),  (GORDES[0], GORDES[1], 48), 24, "Approche_Gordes")
    k(257, (1628, 298, 68),  (1720, 280, 30), 24, "Gordes_survol")
    k(262, (1712, 262, 68),  (1790, 230, 24), 24, "Colorado_provencal")
    k(267, (1785, 224, 74),  (1850, 222, 22), 22, "Verdon_bord")
    k(272, (1842, verdon_y(1842), 32), (1905, verdon_y(1905), 22), 20, "Verdon_plongee")
    k(277, (1900, verdon_y(1900), 23), (1960, verdon_y(1960), 18), 20, "Gorges_du_Verdon")
    k(283, (1958, verdon_y(1958), 23), (2020, verdon_y(2020), 22), 20, "Gorges_du_Verdon_2")
    k(289, (2015, verdon_y(2015), 32), (2090, 202, 50), 20, "Verdon_sortie")
    # ================= 5. ALPES (12–18 s) =================
    k(295, (2085, 199, 62),  (2190, 190, 44), 22, "Lac_Annecy_entree")
    k(302, (2165, 184, 49),  (2270, 178, 47), 22, "Lac_Annecy_rase")
    k(309, (2260, 176, 54),  (2350, 185, 90), 22, "Lac_Annecy_montagnes")
    k(316, (2330, 182, 92),  (2420, 198, 170), 24, "Vallee_montee")
    k(323, (2382, 195, 172), (2450, 205, 250), 24, "Nuages")
    k(330, (2410, 205, 238), _mb_target(-60), 26, "Revelation_Mont_Blanc")
    zs = height(*MONT_BLANC)
    orbit = [(338, 174, 300, 300), (348, 142, 298, 312), (359, 110, 296, 322),
             (369, 80, 294, 330), (380, 50, 290, 338), (390, 20, 286, 344),
             (401, -10, 282, 350), (411, -40, 276, 356), (422, -70, 270, 362),
             (432, -100, 262, 368), (443, -122, 256, 372)]
    for f, ang, r, z in orbit:
        lab = "Mont_Blanc_orbite_%d" % ang if f <= 432 else "post_roll"
        lens = 26 + 12 * clamp((f - 338) / 94.0)
        k(f, _orbit(MONT_BLANC, r, ang, z), (MONT_BLANC[0], MONT_BLANC[1], zs - 35 + 0.15 * (f - 338)), lens, lab)
    return K


# ----------------------------- évaluation (même logique qu'AUTO_CLAMPED)
def _slopes(ts, vs):
    n = len(ts); m = [0.0] * n
    for i in range(1, n - 1):
        a, b, c = vs[i - 1], vs[i], vs[i + 1]
        if (b >= a and b >= c) or (b <= a and b <= c):
            m[i] = 0.0
        else:
            sa = (b - a) / (ts[i] - ts[i - 1]); sb = (c - b) / (ts[i + 1] - ts[i])
            m[i] = 0.5 * (sa + sb)
    return m

def eval_channel(ts, vs, f):
    m = _slopes(ts, vs)
    if f <= ts[0]: return vs[0]
    if f >= ts[-1]: return vs[-1]
    i = max(j for j in range(len(ts) - 1) if ts[j] <= f)
    h = ts[i + 1] - ts[i]; u = (f - ts[i]) / h
    h00 = 2*u**3 - 3*u**2 + 1; h10 = u**3 - 2*u**2 + u
    h01 = -2*u**3 + 3*u**2;     h11 = u**3 - u**2
    return h00 * vs[i] + h10 * h * m[i] + h01 * vs[i + 1] + h11 * h * m[i + 1]

def sample_path(keys=None, step=1.0):
    keys = keys or camera_keys()
    ts = [k['f'] for k in keys]
    ch = [[k['p'][a] for k in keys] for a in range(3)]
    out = []
    f = float(FRAME_START)
    while f <= FRAME_END + 1e-6:
        out.append((f, tuple(eval_channel(ts, c, f) for c in ch)))
        f += step
    return out


# ===========================================================================
#  PARTIE BLENDER
# ===========================================================================
import random, time, traceback

try:
    import bpy
    import bmesh
    from mathutils import Vector, Quaternion, Euler, Matrix
except ImportError:        # exécution hors Blender (tests)
    bpy = None

REPORT = []

def log(msg):
    print("[France previz] " + msg)
    REPORT.append(msg)

def stage(name):
    """Décorateur : une étape qui échoue n'interrompt pas la construction."""
    def deco(fn):
        def run(*a, **kw):
            t0 = time.time()
            try:
                r = fn(*a, **kw)
                log("OK  %-34s %.1fs" % (name, time.time() - t0))
                return r
            except Exception:
                log("ERREUR dans « %s » :\n%s" % (name, traceback.format_exc()))
                return None
        return run
    return deco

# --------------------------------------------------------------- collections
COLLS = {}

def coll(name, parent=None):
    """Collection propre à cette exécution (pas de réutilisation d'une ancienne)."""
    c = COLLS.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or SCENE.collection).children.link(c)
        COLLS[name] = c
    return c

def link(obj, c):
    for uc in list(obj.users_collection):
        uc.objects.unlink(obj)
    c.objects.link(obj)
    return obj

# ------------------------------------------------------------ mesh builder
class MB:
    """Accumulateur de géométrie (sommets, faces, matériaux, UV)."""
    def __init__(self):
        self.v, self.f, self.m, self.uv = [], [], [], []

    def vert(self, p):
        self.v.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.v) - 1

    def face(self, idx, mat=0, uv=None):
        self.f.append(list(idx)); self.m.append(mat)
        self.uv.append(uv if uv is not None else [(0.0, 0.0)] * len(idx))

    def quad_uv(self, pts, mat, uscale=1.0):
        """Quad vertical/quelconque avec UV « mur » (u le long, v = z)."""
        ids = [self.vert(p) for p in pts]
        L = math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
        z0 = pts[0][2]
        uv = [(0, (pts[0][2] - z0) * uscale), (L * uscale, (pts[1][2] - z0) * uscale),
              (L * uscale, (pts[2][2] - z0) * uscale), (0, (pts[3][2] - z0) * uscale)]
        self.face(ids, mat, uv)

    def box_rot(self, cx, cy, w, d, z0, z1, ang=0.0, mw=0, mt=None, bottom=False, uvs=1.0):
        mt = mw if mt is None else mt
        ca, sa = math.cos(ang), math.sin(ang)
        loc = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
        P = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in loc]
        for i in range(4):
            a, b = P[i], P[(i + 1) % 4]
            self.quad_uv([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], mw, uvs)
        self.face([self.vert((p[0], p[1], z1)) for p in P], mt)
        if bottom:
            self.face([self.vert((p[0], p[1], z0)) for p in reversed(P)], mt)
        return P

    def box(self, x0, x1, y0, y1, z0, z1, mw=0, mt=None, bottom=False, uvs=1.0):
        return self.box_rot((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, z0, z1, 0.0, mw, mt, bottom, uvs)

    def frustum_rot(self, cx, cy, w, d, z0, z1, inset, ang=0.0, mat=0, ridge=False):
        """Toit : tronc de pyramide (mansarde) ou toit à deux pans si ridge."""
        ca, sa = math.cos(ang), math.sin(ang)
        def T(x, y, z): return (cx + x * ca - y * sa, cy + x * sa + y * ca, z)
        lo = [T(-w / 2, -d / 2, z0), T(w / 2, -d / 2, z0), T(w / 2, d / 2, z0), T(-w / 2, d / 2, z0)]
        if ridge:
            iw = max(w / 2 - inset * 0.3, 0.05)
            hi = [T(-iw, 0, z1), T(iw, 0, z1), T(iw, 0, z1), T(-iw, 0, z1)]
        else:
            iw, idd = max(w / 2 - inset, 0.05), max(d / 2 - inset, 0.05)
            hi = [T(-iw, -idd, z1), T(iw, -idd, z1), T(iw, idd, z1), T(-iw, idd, z1)]
        L = [self.vert(p) for p in lo]; H = [self.vert(p) for p in hi]
        for i in range(4):
            j = (i + 1) % 4
            self.face([L[i], L[j], H[j], H[i]], mat)
        if not ridge:
            self.face(H, mat)

    def cyl(self, cx, cy, z0, z1, r0, r1, seg=12, mat=0, cap_top=True, cap_bot=False):
        lo, hi = [], []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            lo.append(self.vert((cx + r0 * math.cos(a), cy + r0 * math.sin(a), z0)))
            if r1 > 1e-4:
                hi.append(self.vert((cx + r1 * math.cos(a), cy + r1 * math.sin(a), z1)))
        if r1 <= 1e-4:
            tip = self.vert((cx, cy, z1))
            for i in range(seg):
                self.face([lo[i], lo[(i + 1) % seg], tip], mat)
        else:
            circ = 2 * math.pi * r0
            for i in range(seg):
                j = (i + 1) % seg
                u0, u1 = circ * i / seg, circ * (i + 1) / seg
                self.face([lo[i], lo[j], hi[j], hi[i]], mat, [(u0, 0), (u1, 0), (u1, z1 - z0), (u0, z1 - z0)])
            if cap_top:
                self.face(hi, mat)
        if cap_bot:
            self.face(list(reversed(lo)), mat)

    def build(self, name, mats, c, smooth=False):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in mats:
            me.materials.append(m)
        if self.f:
            me.polygons.foreach_set("material_index", self.m)
            if smooth:
                me.polygons.foreach_set("use_smooth", [True] * len(self.f))
            uvl = me.uv_layers.new(name="UVMap")
            flat = []
            for uv in self.uv:
                for u in uv:
                    flat.extend(u)
            if len(flat) == 2 * len(me.loops):
                uvl.data.foreach_set("uv", flat)
        me.update()
        ob = bpy.data.objects.new(name, me)
        c.objects.link(ob)
        return ob

# ----------------------------------------------------------------- matériaux
MAT = {}

def _set(node, names, val):
    for n in (names if isinstance(names, (list, tuple)) else [names]):
        if n in node.inputs:
            try:
                node.inputs[n].default_value = val
                return True
            except Exception:
                pass
    return False

def new_mat(name):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (600, 0)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled"); b.location = (300, 0)
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    MAT[name] = m
    return m, nt, b, out

def rgba(c):
    return (c[0], c[1], c[2], 1.0)

def _texcoord(nt, kind="Object"):
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-900, 0)
    return tc.outputs[kind]

def _ramp(nt, inp, stops, interp="LINEAR"):
    r = nt.nodes.new("ShaderNodeValToRGB"); r.location = (-200, 200)
    r.color_ramp.interpolation = interp
    els = r.color_ramp.elements
    els[0].position = stops[0][0]
    els[1].position = stops[-1][0]
    for pos, col in stops[1:-1]:
        els.new(pos).color = rgba(col)
    els[0].color = rgba(stops[0][1])
    els[len(els) - 1].color = rgba(stops[-1][1])
    nt.links.new(inp, r.inputs["Fac"])
    return r

def _noise(nt, vec, scale, detail=4.0, rough=0.55):
    n = nt.nodes.new("ShaderNodeTexNoise"); n.location = (-600, 100)
    nt.links.new(vec, n.inputs["Vector"])
    _set(n, "Scale", scale); _set(n, "Detail", detail); _set(n, "Roughness", rough)
    return n

def _bump(nt, b, height_out, strength=0.3, dist=1.0):
    bp = nt.nodes.new("ShaderNodeBump"); bp.location = (0, -300)
    _set(bp, "Strength", strength); _set(bp, "Distance", dist)
    nt.links.new(height_out, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return bp

def mat_var(name, c1, c2, scale=0.05, rough=0.6, bump=0.25, spec=0.3, c3=None, detail=5.0):
    m, nt, b, out = new_mat(name)
    vec = _texcoord(nt)
    n = _noise(nt, vec, scale, detail)
    stops = [(0.3, c1), (0.7, c2)] if c3 is None else [(0.25, c1), (0.55, c2), (0.8, c3)]
    r = _ramp(nt, n.outputs["Fac"], stops)
    nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    _set(b, "Roughness", rough); _set(b, ["Specular IOR Level", "Specular"], spec)
    if bump:
        n2 = _noise(nt, vec, scale * 12.0, 6.0)
        _bump(nt, b, n2.outputs["Fac"], bump)
    m.diffuse_color = rgba(c1)
    return m

def mat_fields(name):
    """Patchwork de champs (cellules de Voronoï) + variation fine."""
    m, nt, b, out = new_mat(name)
    vec = _texcoord(nt)
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.location = (-650, 250)
    nt.links.new(vec, vo.inputs["Vector"]); _set(vo, "Scale", 0.011); _set(vo, "Randomness", 0.9)
    sep = nt.nodes.new("ShaderNodeSeparateColor") if hasattr(bpy.types, "ShaderNodeSeparateColor") else nt.nodes.new("ShaderNodeSeparateRGB")
    sep.location = (-420, 250)
    nt.links.new(vo.outputs["Color"], sep.inputs[0])
    r = _ramp(nt, sep.outputs[0], [(0.0, (0.10, 0.22, 0.05)), (0.25, (0.20, 0.30, 0.07)),
                                   (0.45, (0.42, 0.38, 0.13)), (0.62, (0.15, 0.27, 0.06)),
                                   (0.8, (0.30, 0.22, 0.12)), (0.92, (0.55, 0.48, 0.2))], "CONSTANT")
    n = _noise(nt, vec, 0.35, 6.0)
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.location = (50, 200)
    _set(mix, "Factor", 0.35)
    nt.links.new(r.outputs["Color"], mix.inputs[6]); nt.links.new(n.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    _set(b, "Roughness", 0.85); _set(b, ["Specular IOR Level", "Specular"], 0.2)
    _bump(nt, b, n.outputs["Fac"], 0.15)
    m.diffuse_color = (0.18, 0.28, 0.07, 1)
    return m

def mat_strata(name, cols, band_scale, noise_scale, rough=0.8, bump=0.5, distortion=6.0):
    """Roche stratifiée (craie, ocre) : bandes horizontales + bruit."""
    m, nt, b, out = new_mat(name)
    vec = _texcoord(nt)
    n = _noise(nt, vec, noise_scale, 6.0)
    w = nt.nodes.new("ShaderNodeTexWave"); w.location = (-600, -200)
    w.wave_type = "BANDS"
    try: w.bands_direction = "Z"
    except Exception: pass
    nt.links.new(vec, w.inputs["Vector"]); _set(w, "Scale", band_scale); _set(w, "Distortion", distortion); _set(w, "Detail", 3.0)
    mix = nt.nodes.new("ShaderNodeMath"); mix.operation = "MULTIPLY_ADD"; mix.location = (-400, 0)
    nt.links.new(w.outputs["Fac"], mix.inputs[0]); mix.inputs[1].default_value = 0.35
    nt.links.new(n.outputs["Fac"], mix.inputs[2])
    r = _ramp(nt, mix.outputs[0], [(0.3, cols[0]), (0.6, cols[1]), (0.9, cols[2])])
    nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    _set(b, "Roughness", rough)
    _bump(nt, b, mix.outputs[0], bump)
    m.diffuse_color = rgba(cols[1])
    return m

def mat_facade(name):
    """Façade haussmannienne : pierre de taille + fenêtres (texture brique sur UV)."""
    m, nt, b, out = new_mat(name)
    uv = _texcoord(nt, "UV")
    br = nt.nodes.new("ShaderNodeTexBrick"); br.location = (-600, 0)
    br.offset = 0.0; br.squash = 1.0
    nt.links.new(uv, br.inputs["Vector"])
    _set(br, "Color1", (0.06, 0.07, 0.09, 1)); _set(br, "Color2", (0.10, 0.11, 0.13, 1))
    _set(br, "Mortar", (0.70, 0.63, 0.50, 1)); _set(br, "Scale", 2.0)
    # (le joint compte des deux côtés : 0.27 → fenêtres ≈ 0.22 x 0.38 u)
    _set(br, "Mortar Size", 0.27); _set(br, "Mortar Smooth", 0.0)
    _set(br, "Brick Width", 1.0); _set(br, "Row Height", 1.3)
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.location = (-200, -250)
    nt.links.new(br.outputs["Fac"], mr.inputs[0])
    _set(mr, "To Min", 0.15); _set(mr, "To Max", 0.75)
    mr.inputs[3].default_value = 0.15; mr.inputs[4].default_value = 0.75
    nt.links.new(mr.outputs[0], b.inputs["Roughness"])
    m.diffuse_color = (0.78, 0.72, 0.6, 1)
    return m

def mat_water(name, col, rough=0.03, bump=0.15, scale=0.4, transmission=0.0):
    m, nt, b, out = new_mat(name)
    vec = _texcoord(nt)
    n = nt.nodes.new("ShaderNodeTexNoise"); n.location = (-600, -200)
    try: n.noise_dimensions = "4D"
    except Exception: pass
    nt.links.new(vec, n.inputs["Vector"]); _set(n, "Scale", scale); _set(n, "Detail", 6.0)
    try:   # animation du clapotis : W = frame / 40 (expression simple, sans auto-run)
        drv = n.inputs["W"].driver_add("default_value").driver
        drv.type = "SCRIPTED"; drv.expression = "frame / 40"
    except Exception:
        pass
    _set(b, "Base Color", rgba(col)); _set(b, "Roughness", rough)
    _set(b, ["Specular IOR Level", "Specular"], 0.6)
    if transmission:
        _set(b, ["Transmission Weight", "Transmission"], transmission)
    _bump(nt, b, n.outputs["Fac"], bump, 0.3)
    m.diffuse_color = rgba(col)
    return m

def mat_simple(name, col, rough=0.5, metal=0.0, spec=0.5, emit=None):
    m, nt, b, out = new_mat(name)
    _set(b, "Base Color", rgba(col)); _set(b, "Roughness", rough); _set(b, "Metallic", metal)
    _set(b, ["Specular IOR Level", "Specular"], spec)
    m.diffuse_color = rgba(col)
    return m

def mat_volume(name, density, col=(1, 1, 1), anis=0.3, cloud=False, height_falloff=None):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (600, 0)
    pv = nt.nodes.new("ShaderNodeVolumePrincipled"); pv.location = (300, 0)
    nt.links.new(pv.outputs[0], out.inputs["Volume"])
    _set(pv, "Color", rgba(col)); _set(pv, "Anisotropy", anis)
    if cloud:
        vec = _texcoord(nt)
        n = _noise(nt, vec, 1.6, 8.0, 0.6)
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.location = (-350, 100)
        nt.links.new(n.outputs["Fac"], mr.inputs[0])
        mr.inputs[1].default_value = 0.42; mr.inputs[2].default_value = 0.68
        ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; ln.location = (-600, -200)
        nt.links.new(vec, ln.inputs[0])
        fo = nt.nodes.new("ShaderNodeMapRange"); fo.location = (-350, -200)
        nt.links.new(ln.outputs["Value"], fo.inputs[0])
        fo.inputs[1].default_value = 1.0; fo.inputs[2].default_value = 0.35
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.location = (-100, 0)
        nt.links.new(mr.outputs[0], mul.inputs[0]); nt.links.new(fo.outputs[0], mul.inputs[1])
        mul2 = nt.nodes.new("ShaderNodeMath"); mul2.operation = "MULTIPLY"; mul2.location = (100, 0)
        nt.links.new(mul.outputs[0], mul2.inputs[0]); mul2.inputs[1].default_value = density
        nt.links.new(mul2.outputs[0], pv.inputs["Density"])
    elif height_falloff:
        geo = nt.nodes.new("ShaderNodeNewGeometry"); geo.location = (-800, 0)
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-600, 0)
        nt.links.new(geo.outputs["Position"], sep.inputs[0])
        d = nt.nodes.new("ShaderNodeMath"); d.operation = "MULTIPLY"; d.location = (-400, 0)
        nt.links.new(sep.outputs["Z"], d.inputs[0]); d.inputs[1].default_value = -1.0 / height_falloff
        e = nt.nodes.new("ShaderNodeMath"); e.operation = "EXPONENT"; e.location = (-200, 0)
        nt.links.new(d.outputs[0], e.inputs[0])
        mm = nt.nodes.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.location = (0, 0)
        nt.links.new(e.outputs[0], mm.inputs[0]); mm.inputs[1].default_value = density
        nt.links.new(mm.outputs[0], pv.inputs["Density"])
    else:
        _set(pv, "Density", density)
    MAT[name] = m
    return m

def mat_alpes(name):
    """Montagne : prairie → roche → neige/glacier selon altitude et pente (transitions douces)."""
    m, nt, b, out = new_mat(name)
    N, L = nt.nodes, nt.links
    geo = N.new("ShaderNodeNewGeometry")
    sp = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sp.inputs[0])
    sn = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sn.inputs[0])
    vec = _texcoord(nt)
    n = _noise(nt, vec, 0.012, 6.0, 0.6)
    nf = _noise(nt, vec, 0.25, 8.0, 0.6)
    def math_(op, a, bb):
        mm = N.new("ShaderNodeMath"); mm.operation = op
        for i, v in enumerate((a, bb)):
            if isinstance(v, (int, float)): mm.inputs[i].default_value = v
            else: L.new(v, mm.inputs[i])
        return mm.outputs[0]
    def mr(v, a0, a1):
        r = N.new("ShaderNodeMapRange"); r.clamp = True
        L.new(v, r.inputs[0]); r.inputs[1].default_value = a0; r.inputs[2].default_value = a1
        r.inputs[3].default_value = 0.0; r.inputs[4].default_value = 1.0
        return r.outputs[0]
    zn = math_("MULTIPLY_ADD", n.outputs["Fac"], 70.0) if False else None
    zz = N.new("ShaderNodeMath"); zz.operation = "MULTIPLY_ADD"
    L.new(n.outputs["Fac"], zz.inputs[0]); zz.inputs[1].default_value = 70.0; L.new(sp.outputs["Z"], zz.inputs[2])
    z = zz.outputs[0]
    snow = math_("MULTIPLY", mr(z, 205.0, 255.0), mr(sn.outputs["Z"], 0.30, 0.55))
    grass = math_("MULTIPLY", mr(z, 205.0, 150.0), mr(sn.outputs["Z"], 0.70, 0.86))
    rock = _ramp(nt, nf.outputs["Fac"], [(0.3, (0.17, 0.16, 0.15)), (0.55, (0.30, 0.28, 0.26)), (0.8, (0.42, 0.40, 0.37))])
    gr = _ramp(nt, n.outputs["Fac"], [(0.35, (0.10, 0.19, 0.05)), (0.55, (0.20, 0.27, 0.08)), (0.75, (0.30, 0.30, 0.15))])
    def mixc(f, a, c):
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
        L.new(f, mx.inputs[0]); L.new(a, mx.inputs[6])
        if isinstance(c, tuple): mx.inputs[7].default_value = rgba(c)
        else: L.new(c, mx.inputs[7])
        return mx.outputs[2]
    c1 = mixc(grass, rock.outputs["Color"], gr.outputs["Color"])
    c2 = mixc(snow, c1, (0.86, 0.89, 0.95))
    L.new(c2, b.inputs["Base Color"])
    rough = N.new("ShaderNodeMapRange"); L.new(snow, rough.inputs[0])
    rough.inputs[3].default_value = 0.85; rough.inputs[4].default_value = 0.4
    L.new(rough.outputs[0], b.inputs["Roughness"])
    _set(b, ["Subsurface Weight"], 0.0)
    _bump(nt, b, nf.outputs["Fac"], 0.35)
    m.diffuse_color = (0.4, 0.4, 0.4, 1)
    return m

@stage("Matériaux")
def build_materials():
    MAT.clear()
    # --- terrain (l'ordre = index de matériau du terrain)
    mat_fields("T_Champs")
    mat_var("T_Foret_sol", (0.05, 0.11, 0.03), (0.09, 0.15, 0.04), 0.08, 0.9)
    mat_strata("T_Craie_falaise", [(0.40, 0.39, 0.35), (0.58, 0.56, 0.51), (0.70, 0.68, 0.63)], 0.35, 0.08, 0.85, 0.8)
    mat_var("T_Sable_humide", (0.30, 0.28, 0.23), (0.45, 0.41, 0.33), 0.06, 0.18, 0.08, 0.6)
    mat_strata("T_Ocre", [(0.55, 0.16, 0.06), (0.80, 0.38, 0.10), (0.92, 0.66, 0.25)], 0.25, 0.05, 0.9, 0.6)
    mat_strata("T_Calcaire", [(0.17, 0.15, 0.12), (0.29, 0.26, 0.21), (0.38, 0.34, 0.27)], 0.18, 0.05, 0.85, 0.15, 1.5)
    mat_var("T_Roche_alpine", (0.20, 0.20, 0.21), (0.38, 0.37, 0.36), 0.04, 0.8, 0.6, 0.3, (0.50, 0.48, 0.45))
    snow = mat_var("T_Neige_glacier", (0.80, 0.84, 0.92), (0.96, 0.97, 1.0), 0.03, 0.32, 0.15, 0.5)
    b = snow.node_tree.nodes.get("Principled BSDF")
    if b:
        _set(b, ["Subsurface Weight", "Subsurface"], 0.15); _set(b, "Subsurface Radius", (0.3, 0.5, 1.0))
    mat_var("T_Paves_Paris", (0.26, 0.25, 0.24), (0.36, 0.34, 0.31), 0.3, 0.7, 0.05)
    mat_var("T_Gravier_jardin", (0.70, 0.64, 0.52), (0.82, 0.77, 0.65), 0.5, 0.85, 0.1)
    mat_var("T_Garrigue", (0.40, 0.33, 0.20), (0.30, 0.32, 0.14), 0.07, 0.9, 0.3, 0.2, (0.52, 0.45, 0.30))
    mat_var("T_Pelouse", (0.09, 0.24, 0.04), (0.16, 0.33, 0.06), 0.12, 0.8, 0.05)
    mat_var("T_Quai_pierre", (0.52, 0.49, 0.43), (0.66, 0.62, 0.54), 0.2, 0.75, 0.2)
    mat_var("T_Galets", (0.62, 0.60, 0.56), (0.80, 0.78, 0.74), 1.2, 0.6, 0.6)
    mat_alpes("T_Alpage")
    # --- architecture
    mat_facade("A_Facade_haussmann")
    mat_simple("A_Toit_zinc", (0.33, 0.38, 0.42), 0.35, 0.6)
    mat_simple("A_Eiffel_fer_puddle", (0.28, 0.18, 0.11), 0.45, 0.7)
    mat_var("A_Tuffeau", (0.62, 0.58, 0.49), (0.72, 0.68, 0.58), 0.4, 0.7, 0.1)
    mat_simple("A_Ardoise", (0.14, 0.16, 0.20), 0.35, 0.0, 0.6)
    mat_var("A_Granit_MSM", (0.22, 0.21, 0.19), (0.33, 0.31, 0.28), 0.4, 0.8, 0.2)
    mat_var("A_Pierre_Provence", (0.70, 0.63, 0.50), (0.85, 0.79, 0.66), 0.5, 0.85, 0.15)
    mat_var("A_Tuiles", (0.52, 0.24, 0.13), (0.68, 0.36, 0.20), 0.8, 0.7, 0.1)
    mat_simple("A_Dore", (0.9, 0.7, 0.3), 0.25, 1.0)
    mat_var("A_Haie_buis", (0.03, 0.10, 0.03), (0.06, 0.16, 0.04), 2.0, 0.8, 0.3)
    # --- végétation
    mat_var("V_Feuillage", (0.06, 0.15, 0.03), (0.17, 0.30, 0.06), 0.6, 0.75, 0.4)
    mat_var("V_Feuillage_automne", (0.20, 0.25, 0.05), (0.42, 0.36, 0.08), 0.6, 0.75, 0.4)
    mat_var("V_Conifere", (0.02, 0.08, 0.04), (0.05, 0.14, 0.07), 0.8, 0.8, 0.4)
    mat_var("V_Pin_parasol", (0.08, 0.17, 0.06), (0.16, 0.25, 0.08), 0.8, 0.8, 0.4)
    mat_simple("V_Ecorce", (0.12, 0.09, 0.07), 0.9)
    mat_var("V_Lavande", (0.26, 0.14, 0.48), (0.48, 0.30, 0.72), 1.5, 0.7, 0.5, 0.3, (0.36, 0.22, 0.58))
    # --- eaux
    mat_water("W_Seine", (0.06, 0.09, 0.08), 0.05, 0.12, 0.5)
    mat_water("W_Manche", (0.02, 0.07, 0.09), 0.04, 0.05, 0.1)
    mat_water("W_Verdon_turquoise", (0.02, 0.38, 0.34), 0.03, 0.1, 0.6)
    mat_water("W_Lac_Annecy", (0.02, 0.17, 0.22), 0.02, 0.08, 0.3)
    # --- volumes
    mat_volume("VOL_Nuage", 0.9, (1, 1, 1), 0.35, cloud=True)
    mat_volume("VOL_Brume_atmospherique", 0.0008, (0.80, 0.88, 1.0), 0.55, height_falloff=260.0)

TMAT_NAMES = ["T_Champs", "T_Foret_sol", "T_Craie_falaise", "T_Sable_humide", "T_Ocre", "T_Calcaire",
              "T_Roche_alpine", "T_Neige_glacier", "T_Paves_Paris", "T_Gravier_jardin", "T_Garrigue",
              "T_Pelouse", "T_Quai_pierre", "T_Galets", "T_Alpage"]
TM = {n: i for i, n in enumerate(TMAT_NAMES)}

PARIS_LAWNS = [(35, 85, -210, -62), (28, 92, -78, -12), (30, 95, 52, 96)]
GARDEN_RECT = (582, 658, -72, 4)

def terrain_mat(x, y, z, nz):
    if x < 420 and rect_dist(x, y, -420, 380, -260, 260) < 6:
        if dist_seine(x, y) < 18.5:
            return TM["T_Quai_pierre"]
        for r in PARIS_LAWNS:
            if r[0] < x < r[1] and r[2] < y < r[3]:
                return TM["T_Pelouse"]
        return TM["T_Paves_Paris"]
    if x < 560 and y < 120 and dist_seine(x, y) < 20:
        return TM["T_Sable_humide"]
    if GARDEN_RECT[0] < x < GARDEN_RECT[1] and GARDEN_RECT[2] < y < GARDEN_RECT[3]:
        return TM["T_Gravier_jardin"]
    if 520 < x < 880 and -140 < y < 120:
        return TM["T_Pelouse"]
    if 860 < x < 1460:
        if math.hypot(x - MSM[0], y - MSM[1]) < 40 and z > 1.5:
            return TM["T_Calcaire"]
        if nz < 0.55 and z > 2.0:
            return TM["T_Craie_falaise"] if x < 1200 else TM["T_Calcaire"]
        if z < 1.4:
            return TM["T_Galets"] if (x < 1150 and y < 230) else TM["T_Sable_humide"]
        return TM["T_Champs"]
    if 1380 < x < 2110:
        x0, x1, y0, y1 = LAVANDE_RECT
        if x0 - 2 < x < x1 + 2 and y0 - 2 < y < y1 + 2:
            return TM["T_Garrigue"]
        rk = math.hypot(x - COLORADO[0], y - COLORADO[1])
        if rk < 105 and z > 15 and (nz < 0.9 or rk < 70):
            return TM["T_Ocre"]
        if nz < 0.72:
            return TM["T_Calcaire"]
        return TM["T_Garrigue"]
    if x >= 2110:
        if z < 41 and math.hypot((x - ANNECY[0]) / ANNECY_RX, (y - ANNECY[1]) / ANNECY_RY) < 1.1:
            return TM["T_Calcaire"]
        return TM["T_Alpage"]          # prairie / roche / neige gérées par le shader
    if nz < 0.75:
        return TM["T_Calcaire"]
    return TM["T_Champs"]

# ------------------------------------------------------------------- terrain
FINE_ZONES = [  # (x0, x1, y0, y1, pas)
    (-450, 500, -300, 300, 5.0), (500, 900, -200, 200, 5.0),
    (800, 1200, 100, 300, 2.5), (1100, 1460, 200, 620, 5.0), (1200, 1350, 350, 520, 2.5),
    (1400, 2150, 100, 450, 5.0), (1700, 2150, 150, 300, 2.5),
    (2100, 3150, -250, 650, 5.0),
]
WORLD = (-1500, 4300, -1500, 2500)

def tile_step(x0, y0):
    st = None
    for zx0, zx1, zy0, zy1, s in FINE_ZONES:
        if x0 < zx1 and x0 + 100 > zx0 and y0 < zy1 and y0 + 100 > zy0:
            st = s if st is None else min(st, s)
    if st is not None:
        return st
    if -750 <= x0 < 3400 and -550 <= y0 < 1050:
        return 10.0
    return 50.0

def terrain_tiles():
    """Génère les tuiles ; retourne {région: (verts, faces, mats)}."""
    regions = {}
    X0, X1, Y0, Y1 = WORLD
    for tx in range(X0, X1, 100):
        for ty in range(Y0, Y1, 100):
            step = tile_step(tx, ty)
            n = int(round(100 / step))
            reg = region_of(tx + 50)
            V, F, M = regions.setdefault(reg, ([], [], []))
            base = len(V)
            Z = [[height(tx + i * step, ty + j * step) for i in range(n + 1)] for j in range(n + 1)]
            for j in range(n + 1):
                for i in range(n + 1):
                    V.append((tx + i * step, ty + j * step, Z[j][i]))
            def vid(i, j): return base + j * (n + 1) + i
            for j in range(n):
                for i in range(n):
                    F.append((vid(i, j), vid(i + 1, j), vid(i + 1, j + 1), vid(i, j + 1)))
                    z00, z10, z11, z01 = Z[j][i], Z[j][i + 1], Z[j + 1][i + 1], Z[j + 1][i]
                    gx = ((z10 - z00) + (z11 - z01)) / (2 * step)
                    gy = ((z01 - z00) + (z11 - z10)) / (2 * step)
                    nz = 1.0 / math.sqrt(1 + gx * gx + gy * gy)
                    cx, cy = tx + (i + 0.5) * step, ty + (j + 0.5) * step
                    M.append(terrain_mat(cx, cy, (z00 + z10 + z11 + z01) / 4, nz))
            # jupes (cachent les fissures entre tuiles de résolutions différentes)
            ring = [(i, 0) for i in range(n)] + [(n, j) for j in range(n)] + \
                   [(i, n) for i in range(n, 0, -1)] + [(0, j) for j in range(n, 0, -1)]
            sk0 = len(V)
            for (i, j) in ring:
                V.append((tx + i * step, ty + j * step, Z[j][i] - 6.0))
            L = len(ring)
            for k in range(L):
                a, b = ring[k], ring[(k + 1) % L]
                F.append((vid(*b), vid(*a), sk0 + k, sk0 + (k + 1) % L))
                M.append(M[-1] if M else 0)
    return regions

@stage("Terrain (relief continu)")
def build_terrain():
    c = coll("07_Terrain")
    mats = [MAT[n] for n in TMAT_NAMES]
    regs = terrain_tiles()
    for reg, (V, F, M) in regs.items():
        me = bpy.data.meshes.new("Terrain_" + reg)
        me.from_pydata(V, [], F)
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", M)
        me.polygons.foreach_set("use_smooth", [True] * len(F))
        me.update()
        ob = bpy.data.objects.new("Terrain_" + reg, me)
        c.objects.link(ob)
        weld(ob, 0.01, False)  # sommets communs entre tuiles → ombrage continu, sans coutures
        log("   Terrain_%s : %d sommets" % (reg, len(V)))

# ------------------------------------------------------------ trajectoire
_PATH = None
_PATH_GRID = {}

def path_samples():
    global _PATH
    if _PATH is None:
        _PATH = sample_path(step=0.5)
        for f, (x, y, z) in _PATH:
            _PATH_GRID.setdefault((int(x // 25), int(y // 25)), []).append((x, y, z))
    return _PATH

def near_path(x, y, ztop, margin):
    """Vrai si la caméra passe à moins de `margin` (horiz.) sous l'altitude ztop+4."""
    path_samples()
    ix, iy = int(x // 25), int(y // 25)
    r = int(margin // 25) + 1
    for i in range(ix - r, ix + r + 1):
        for j in range(iy - r, iy + r + 1):
            for (px, py, pz) in _PATH_GRID.get((i, j), ()):
                if pz < ztop + 4.0 and math.hypot(px - x, py - y) < margin:
                    return True
    return False

# -------------------------------------------------------------------- PARIS
def paris_building_footprints(seed=3):
    rnd = random.Random(seed)
    out = []
    for gx in range(-330, 371, 24):
        for gy in range(-230, 231, 20):
            if ((gx - 20) / 360.0) ** 2 + (gy / 240.0) ** 2 > 1.0:
                continue
            bx0, bx1, by0, by1 = gx - 9, gx + 9, gy - 7, gy + 7
            if by1 > BOULEVARD_Y - BOULEVARD_HALF and by0 < BOULEVARD_Y + BOULEVARD_HALF and bx0 < -10:
                continue
            if rect_dist(gx, gy, 10, 110, -220, 18) < 6 or rect_dist(gx, gy, 25, 100, 48, 100) < 6:
                continue
            if -305 < gx < -275 and 55 < gy < 85:   # place de l'Étoile
                continue
            if min(dist_seine(cx, cy) for cx in (bx0, bx1) for cy in (by0, by1)) < 20.5:
                continue
            # découpage en 2–3 immeubles
            n = rnd.choice((2, 3, 3))
            xs = sorted([bx0, bx1] + [rnd.uniform(bx0 + 4, bx1 - 4) for _ in range(n - 1)])
            for a, b in zip(xs[:-1], xs[1:]):
                h = rnd.uniform(6.2, 8.4)
                if near_path((a + b) / 2, gy, 1 + h + 2.4, 7.0):
                    continue
                out.append((a, b, by0, by1, 1.0, 1.0 + h))
    return out

@stage("Paris : immeubles haussmanniens")
def build_paris_buildings():
    c = coll("01_Paris")
    mb = MB()
    for (x0, x1, y0, y1, z0, z1) in paris_building_footprints():
        mb.box(x0 + 0.15, x1 - 0.15, y0, y1, z0, z1, 0, 1, uvs=1.0)
        mb.frustum_rot((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 - 0.3, y1 - y0, z1, z1 + 2.3, 1.1, 0.0, 1)
    ob = mb.build("Paris_Immeubles_Haussmanniens", [MAT["A_Facade_haussmann"], MAT["A_Toit_zinc"]], c)
    log("   %d immeubles" % (len(mb.f) // 10))
    # Arc de Triomphe
    mb = MB()
    ax, ay = -290.0, BOULEVARD_Y
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.box(ax + sx * 3.4 - 1.4, ax + sx * 3.4 + 1.4, ay + sy * 1.6 - 0.9, ay + sy * 1.6 + 0.9, 1, 8.0, 0)
    mb.box(ax - 4.8, ax + 4.8, ay - 2.5, ay + 2.5, 8.0, 11.5, 0)
    mb.box(ax - 5.0, ax + 5.0, ay - 2.7, ay + 2.7, 11.5, 12.0, 0)
    mb.build("Paris_Arc_de_Triomphe", [MAT["A_Tuffeau"]], c)

@stage("Paris : ponts sur la Seine")
def build_bridges():
    c = coll("01_Paris")
    mb = MB()
    for bx in (-260, -150, -40, 115, 250, 345):
        dy = seine_y(bx + 1) - seine_y(bx - 1)
        ang = math.atan2(dy, 2.0) + math.pi / 2
        cy = seine_y(bx)
        mb.box_rot(bx, cy, 44, 5.0, 1.0, 2.0, ang, 0, 0, bottom=True)
        for t in (-9, 0, 9):
            px, py = bx + t * math.cos(ang), cy + t * math.sin(ang)
            mb.box_rot(px, py, 2.0, 5.4, -3.0, 1.0, ang, 0)
    mb.build("Paris_Ponts", [MAT["T_Quai_pierre"]], c)

def eiffel_W(z):
    return 13.5 * math.exp(-z / 21.0)

@stage("Paris : tour Eiffel")
def build_eiffel():
    c = coll("01_Paris")
    cx, cy = EIFFEL
    z0 = 1.0
    mb = MB()
    # 4 pieds (z 0 → 12.3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            rings = []
            for k in range(9):
                z = 12.3 * k / 8
                W = eiffel_W(z); lw = 0.40 * eiffel_W(0) * (1 - 0.35 * k / 8)
                ox, oy = cx + sx * (W - lw / 2), cy + sy * (W - lw / 2)
                rings.append([mb.vert((ox + a * lw / 2, oy + b * lw / 2, z0 + z))
                              for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            for k in range(8):
                for i in range(4):
                    j = (i + 1) % 4
                    mb.face([rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]], 0)
    # fût central (12.3 → 62), subdivisé pour un treillis
    zs = [12.3 + i * 1.6 for i in range(32)]
    cols = 6
    rings = []
    for z in zs:
        W = eiffel_W(z)
        pts = []
        for side in range(4):
            for t in range(cols):
                u = -1 + 2 * t / cols
                if side == 0: p = (u * W, -W)
                elif side == 1: p = (W, u * W)
                elif side == 2: p = (-u * W, W)
                else: p = (-W, -u * W)
                pts.append(mb.vert((cx + p[0], cy + p[1], z0 + z)))
        rings.append(pts)
    N = 4 * cols
    for k in range(len(rings) - 1):
        for i in range(N):
            j = (i + 1) % N
            mb.face([rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]], 0)
    # flèche
    top = zs[-1]
    mb.cyl(cx, cy, z0 + top, z0 + top + 9.5, eiffel_W(top), 0.0, 4, 0)
    # arches de base
    for side in range(4):
        a = side * math.pi / 2
        ux, uy = math.cos(a), math.sin(a)        # direction du côté
        nx, ny = -uy, ux                         # normale (vers l'extérieur)
        prev = None
        for i in range(13):
            t = math.pi * i / 12
            s = math.cos(t) * 8.2
            zz = z0 + 1.0 + math.sin(t) * 7.6
            W = eiffel_W(zz - z0)
            p = (cx + nx * W * 0.97 + ux * s, cy + ny * W * 0.97 + uy * s)
            q = [mb.vert((p[0], p[1], zz)), mb.vert((p[0], p[1], zz + 1.0))]
            if prev:
                mb.face([prev[0], q[0], q[1], prev[1]], 0)
            prev = q
    ob = mb.build("Paris_Tour_Eiffel_treillis", [MAT["A_Eiffel_fer_puddle"]], c)
    wf = ob.modifiers.new("Treillis", "WIREFRAME")
    wf.thickness = 0.22; wf.use_replace = True; wf.use_even_offset = True
    # plateformes
    mb = MB()
    for zp, ext in ((12.3, 1.2), (24.8, 0.9), (59.6, 0.6)):
        W = eiffel_W(zp) + ext
        mb.box(cx - W, cx + W, cy - W, cy + W, z0 + zp - 0.7, z0 + zp + 0.5, 0, bottom=True)
        mb.box(cx - W * 0.8, cx + W * 0.8, cy - W * 0.8, cy + W * 0.8, z0 + zp + 0.5, z0 + zp + 1.6, 0)
    mb.build("Paris_Tour_Eiffel_plateformes", [MAT["A_Eiffel_fer_puddle"]], c)

# ---------------------------------------------------------------- CHAMBORD
@stage("Loire : château de Chambord")
def build_chambord():
    c = coll("02_Loire")
    cx, cy = CHAMBORD
    z0 = 2.5
    mb = MB()
    T, S, G = 0, 1, 2          # tuffeau, ardoise, doré
    # enceinte : 4 ailes
    x0, x1, y0, y1 = cx - 40, cx + 40, cy - 30, cy + 30
    th, hw = 6.0, 9.0
    wings = [(x0, x1, y0, y0 + th), (x0, x1, y1 - th, y1), (x0, x0 + th, y0, y1), (x1 - th, x1, y0, y1)]
    for (a, b, c0, d) in wings:
        mb.box(a, b, c0, d, z0, z0 + hw, T, T)
        horiz = (b - a) > (d - c0)
        mb.frustum_rot((a + b) / 2, (c0 + d) / 2, (b - a) if horiz else (d - c0), (d - c0) if horiz else (b - a),
                       z0 + hw, z0 + hw + 4.0, 2.6, 0.0 if horiz else math.pi / 2, S, ridge=True)
    # tours d'angle
    for tx, ty in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        mb.cyl(tx, ty, z0, z0 + 11.0, 6.5, 6.5, 20, T)
        mb.cyl(tx, ty, z0 + 11.0, z0 + 18.5, 7.0, 0.0, 20, S)
        mb.cyl(tx, ty, z0 + 15.0, z0 + 20.0, 0.8, 0.8, 8, T)
        mb.cyl(tx, ty, z0 + 20.0, z0 + 22.0, 1.0, 0.0, 8, S)
    # donjon
    dx, dy = cx, cy + 22
    mb.box(dx - 15, dx + 15, dy - 15, dy + 15, z0, z0 + 16, T, T)
    mb.frustum_rot(dx, dy, 30, 30, z0 + 16, z0 + 20, 6.0, 0.0, S)
    for tx, ty in ((dx - 15, dy - 15), (dx + 15, dy - 15), (dx - 15, dy + 15), (dx + 15, dy + 15)):
        mb.cyl(tx, ty, z0, z0 + 16, 5.0, 5.0, 18, T)
        mb.cyl(tx, ty, z0 + 16, z0 + 23, 5.5, 0.0, 18, S)
        mb.cyl(tx, ty, z0 + 20, z0 + 25, 0.9, 0.9, 8, T)
        mb.cyl(tx, ty, z0 + 25, z0 + 27, 1.1, 0.0, 8, S)
    # lanterne centrale (escalier à double révolution)
    mb.cyl(dx, dy, z0 + 16, z0 + 27, 3.5, 3.2, 16, T)
    mb.cyl(dx, dy, z0 + 27, z0 + 31, 4.0, 1.4, 16, S)
    mb.cyl(dx, dy, z0 + 31, z0 + 34, 1.3, 1.1, 10, T)
    mb.cyl(dx, dy, z0 + 34, z0 + 37.5, 1.4, 0.0, 10, S)
    mb.cyl(dx, dy, z0 + 37.5, z0 + 38.3, 0.35, 0.35, 6, G)
    # forêt de cheminées et lucarnes
    rnd = random.Random(7)
    for i in range(26):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(6.5, 12.5)
        px, py = dx + r * math.cos(a), dy + r * math.sin(a)
        h = rnd.uniform(3.0, 7.0)
        mb.box(px - 0.6, px + 0.6, py - 0.6, py + 0.6, z0 + 17, z0 + 17 + h, T, T)
        mb.cyl(px, py, z0 + 17 + h, z0 + 18.6 + h, 0.8, 0.0, 6, S)
    for (a, b, c0, d) in wings[:2]:
        for k in range(8):
            px = a + 6 + k * (b - a - 12) / 7
            py = (c0 + d) / 2
            mb.box(px - 0.8, px + 0.8, py - 0.8, py + 0.8, z0 + hw, z0 + hw + 3.6, T, T)
            mb.cyl(px, py, z0 + hw + 3.6, z0 + hw + 5.2, 1.1, 0.0, 4, S)
    mb.build("Chambord_Chateau", [MAT["A_Tuffeau"], MAT["A_Ardoise"], MAT["A_Dore"]], c)
    # jardins à la française
    mb = MB()
    gx0, gx1, gy0, gy1 = GARDEN_RECT
    nx, ny = 4, 3
    w = (gx1 - gx0) / nx; d = (gy1 - gy0) / ny
    for i in range(nx):
        for j in range(ny):
            px0, px1 = gx0 + i * w + 2.0, gx0 + (i + 1) * w - 2.0
            py0, py1 = gy0 + j * d + 2.0, gy0 + (j + 1) * d - 2.0
            hh = z0 + 0.75
            for (a, b, c0, e) in ((px0, px1, py0, py0 + 0.7), (px0, px1, py1 - 0.7, py1),
                                  (px0, px0 + 0.7, py0, py1), (px1 - 0.7, px1, py0, py1)):
                mb.box(a, b, c0, e, z0 - 0.2, hh, 0, 0)
            mx, my = (px0 + px1) / 2, (py0 + py1) / 2
            mb.box(mx - 0.35, mx + 0.35, py0 + 2, py1 - 2, z0 - 0.2, hh, 0)
            mb.box(px0 + 2, px1 - 2, my - 0.35, my + 0.35, z0 - 0.2, hh, 0)
            mb.box(px0 + 1.2, px1 - 1.2, py0 + 1.2, py1 - 1.2, z0 - 0.3, z0 + 0.06, 1)
            mb.cyl(mx, my, z0, z0 + 2.4, 0.9, 0.0, 10, 0)
    mb.build("Chambord_Jardins_a_la_francaise", [MAT["A_Haie_buis"], MAT["T_Pelouse"]], c)
    # douves / canal du Cosson au nord
    mb = MB()
    mb.box(cx - 120, cx + 160, cy + 44, cy + 56, z0 - 0.4, z0 - 0.3, 0)
    mb.build("Chambord_Canal", [MAT["W_Seine"]], c)

# --------------------------------------------------------------- NORMANDIE
def get_dg():
    dg = SCENE.view_layers[0].depsgraph
    dg.update()
    return dg

def weld(ob, dist=0.001, recalc=True):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()

def apply_modifiers(ob):
    ev = ob.evaluated_get(get_dg())
    me = bpy.data.meshes.new_from_object(ev)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)

def rock_finish(ob, voxel=1.0, strength=1.4, tex_size=2.5):
    rm = ob.modifiers.new("Remesh", "REMESH")
    rm.mode = "VOXEL"; rm.voxel_size = voxel
    tex = bpy.data.textures.new(ob.name + "_bruit", "CLOUDS")
    tex.noise_scale = tex_size; tex.noise_depth = 3
    dp = ob.modifiers.new("Erosion", "DISPLACE")
    dp.texture = tex; dp.strength = strength; dp.mid_level = 0.5
    dp.texture_coords = "GLOBAL"
    sm = ob.modifiers.new("Lissage", "SMOOTH"); sm.factor = 0.5; sm.iterations = 2

@stage("Normandie : arches d'Étretat")
def build_etretat():
    c = coll("03_Normandie")
    craie = MAT["T_Craie_falaise"]
    def arch(name, x, w, depth, h, hole_r, hole_z):
        yc = cliff_coast_y(x)
        mb = MB()
        mb.box(x - w / 2, x + w / 2, yc - 8, yc + depth, -3.0, h, 0, 0, bottom=True)
        ob = mb.build(name, [craie], c)
        weld(ob)
        cutter = bpy.data.objects.new(name + "_cut", bpy.data.meshes.new(name + "_cut"))
        cm = MB(); cm.cyl(0, 0, -30, 30, hole_r, hole_r, 32, 0, True, True)
        cme = cutter.data; cme.from_pydata(cm.v, [], cm.f); cme.update()
        c.objects.link(cutter)
        cutter.location = (x, yc + depth * 0.55, hole_z)
        cutter.rotation_euler = (0, math.pi / 2, 0)      # axe parallèle à la côte
        cutter.scale = (1.25, 0.6, 1.0)                  # ouverture plus haute que large
        bo = ob.modifiers.new("Arche", "BOOLEAN"); bo.object = cutter; bo.operation = "DIFFERENCE"
        try: bo.solver = "EXACT"
        except Exception: pass
        apply_modifiers(ob)
        bpy.data.objects.remove(cutter)
        rock_finish(ob, 0.9, 4.0, 6.0)
        apply_modifiers(ob)
        ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
        return ob
    arch("Etretat_Porte_d_Aval", ETRETAT_ARCHE_X, 20.0, 18.0, 28.0, 8.0, 7.5)
    arch("Etretat_Manneporte", 935.0, 26.0, 20.0, 29.0, 10.0, 9.0)
    # l'Aiguille
    yc = cliff_coast_y(ETRETAT_AIGUILLE_X)
    mb = MB()
    mb.cyl(ETRETAT_AIGUILLE_X, yc + 27, -3.0, 26.0, 5.8, 0.6, 16, 0, True, True)
    ob = mb.build("Etretat_Aiguille", [craie], c)
    rock_finish(ob, 0.7, 2.2, 4.0)
    apply_modifiers(ob)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))

@stage("Normandie : la Manche (océan animé)")
def build_sea():
    c = coll("09_Eaux")
    me = bpy.data.meshes.new("Mer_Manche")
    me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("Mer_Manche", me)
    c.objects.link(ob)
    me.materials.append(MAT["W_Manche"])
    target = (1180.0, 950.0)
    try:
        oc = ob.modifiers.new("Ocean", "OCEAN")
        oc.geometry_mode = "GENERATE"
        oc.spatial_size = 160
        oc.repeat_x = 5; oc.repeat_y = 10
        oc.resolution = 7
        if hasattr(oc, "viewport_resolution"): oc.viewport_resolution = 5
        oc.wave_scale = 0.9; oc.choppiness = 0.9; oc.wind_velocity = 14.0
        oc.wave_alignment = 0.35; oc.wave_direction = math.radians(-60)
        oc.use_normals = True
        oc.time = 1.0; oc.keyframe_insert("time", frame=FRAME_START)
        oc.time = 1.0 + 18.0; oc.keyframe_insert("time", frame=FRAME_END)
        try:
            for fc in _fcurves(ob.animation_data.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
        except Exception:
            pass
        ev = ob.evaluated_get(get_dg())
        bb = [Vector(v) for v in ev.bound_box]
        cxl = sum(v.x for v in bb) / 8; cyl = sum(v.y for v in bb) / 8
        ob.location = (target[0] - cxl, target[1] - cyl, SEA_Z)
        log("   océan : %.0f x %.0f BU" % (max(v.x for v in bb) - min(v.x for v in bb),
                                          max(v.y for v in bb) - min(v.y for v in bb)))
    except Exception:
        log("   modificateur Ocean indisponible → plan + déplacement\n" + traceback.format_exc())
        ob.modifiers.clear()
        ob.location = (target[0], target[1], SEA_Z)
        ob.scale = (420, 820, 1)
        sub = ob.modifiers.new("Subdiv", "SUBSURF"); sub.subdivision_type = "SIMPLE"; sub.levels = 6; sub.render_levels = 6

@stage("Normandie : Mont-Saint-Michel")
def build_msm():
    c = coll("03_Normandie")
    mx, my = MSM
    G, A, Tu, D = 0, 1, 2, 3
    mb = MB()
    # remparts
    seg = 40
    for i in range(seg):
        a0 = 2 * math.pi * i / seg; a1 = 2 * math.pi * (i + 1) / seg
        if -0.9 < a0 - math.pi * 1.5 < 0.2:   # ouverture côté digue
            continue
        r = 31.0
        p0 = (mx + r * math.cos(a0), my + r * math.sin(a0)); p1 = (mx + r * math.cos(a1), my + r * math.sin(a1))
        zb = min(height(*p0), height(*p1)) - 1.5
        am = (a0 + a1) / 2
        mb.box_rot((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, 2 * math.pi * r / seg + 0.4, 1.6, zb, zb + 7.5,
                   am + math.pi / 2, G)
    for i in range(7):
        a = math.radians(-150 + i * 36)
        px, py = mx + 31.5 * math.cos(a), my + 31.5 * math.sin(a)
        zb = height(px, py) - 1.5
        mb.cyl(px, py, zb, zb + 9.5, 2.4, 2.4, 12, G)
        mb.cyl(px, py, zb + 9.5, zb + 12, 2.6, 0.0, 12, A)
    # village (versant sud-est)
    rnd = random.Random(11)
    for i in range(70):
        a = math.radians(rnd.uniform(-160, 20)); r = rnd.uniform(11, 28)
        px, py = mx + r * math.cos(a), my + r * math.sin(a)
        zg = height(px, py)
        w, d, h = rnd.uniform(2.5, 4.5), rnd.uniform(2.2, 3.5), rnd.uniform(3.0, 5.5)
        mb.box_rot(px, py, w, d, zg - 2.0, zg + h, a + math.pi / 2, G, G)
        mb.frustum_rot(px, py, w, d, zg + h, zg + h + 1.8, 0.0, a + math.pi / 2, A, ridge=True)
    # abbaye
    top = height(mx, my)
    mb.box(mx - 13, mx + 13, my - 3.6, my + 3.6, top - 6, top + 9, G, G)           # nef
    mb.frustum_rot(mx, my, 26, 7.2, top + 9, top + 12.5, 2.0, 0.0, A, ridge=True)
    mb.box(mx - 3.6, mx + 3.6, my - 10, my + 10, top - 6, top + 9, G, G)           # transept
    mb.frustum_rot(mx, my, 20, 7.2, top + 9, top + 12.5, 2.0, math.pi / 2, A, ridge=True)
    mb.box(mx - 12, mx + 10, my + 9, my + 17, top - 20, top + 5, G, G)             # la Merveille
    mb.frustum_rot(mx - 1, my + 13, 22, 8, top + 5, top + 8, 2.0, 0.0, A, ridge=True)
    mb.box(mx + 9, mx + 16, my - 6, my + 6, top - 8, top + 7, G, G)                 # chevet
    mb.box(mx - 2.3, mx + 2.3, my - 2.3, my + 2.3, top + 9, top + 17, G, G)         # tour
    mb.cyl(mx, my, top + 17, top + 32, 2.6, 0.15, 8, A)                             # flèche
    mb.cyl(mx, my, top + 32, top + 34, 0.5, 0.2, 6, D)                              # saint Michel
    mb.build("Mont_Saint_Michel_Abbaye_et_village", [MAT["A_Granit_MSM"], MAT["A_Ardoise"], MAT["A_Tuiles"], MAT["A_Dore"]], c)

# ---------------------------------------------------------------- PROVENCE
@stage("Provence : champs de lavande")
def build_lavender():
    c = coll("04_Provence")
    mb = MB()
    rnd = random.Random(5)
    x0, x1, y0, y1 = LAVANDE_RECT
    fields = [((x0, 1508, y0, 302), "x"), ((1514, x1, y0, 310), "y"), ((x0, x1, 316, y1), "x")]
    prof = [(-0.55, 0.0), (-0.45, 0.45), (-0.2, 0.8), (0.2, 0.8), (0.45, 0.45), (0.55, 0.0)]
    for (fx0, fx1, fy0, fy1), axis in fields:
        L0, L1, W0, W1 = (fx0, fx1, fy0, fy1) if axis == "x" else (fy0, fy1, fx0, fx1)
        w = W0 + 1.2
        while w < W1 - 1.0:
            segs = []
            s = L0 + 1.0
            while s <= L1 - 1.0:
                segs.append(s); s += 2.0
            loops = []
            for s in segs:
                k = 0.85 + 0.25 * vnoise(s / 5.0, w / 5.0, 3)
                X, Y = (s, w) if axis == "x" else (w, s)
                zg = height(X, Y)
                loop = []
                for (o, hgt) in prof:
                    px, py = (X, Y + o * k * 1.15) if axis == "x" else (X + o * k * 1.15, Y)
                    loop.append(mb.vert((px, py, zg - 0.1 + hgt * k)))
                loops.append(loop)
            for a, b in zip(loops[:-1], loops[1:]):
                for i in range(len(prof) - 1):
                    if axis == "x":
                        mb.face([a[i], b[i], b[i + 1], a[i + 1]], 0)
                    else:
                        mb.face([a[i], a[i + 1], b[i + 1], b[i]], 0)
            w += 2.1
    ob = mb.build("Provence_Lavande_Luberon", [MAT["V_Lavande"]], c, smooth=True)
    log("   lavande : %d faces" % len(mb.f))
    # mas provençal au milieu des champs
    mb = MB()
    zg = height(1511, 312)
    mb.box_rot(1511, 312, 7, 4.5, zg - 0.5, zg + 4.5, 0.1, 0, 0)
    mb.frustum_rot(1511, 312, 7.4, 4.9, zg + 4.5, zg + 6.0, 0.0, 0.1, 1, ridge=True)
    mb.build("Provence_Mas", [MAT["A_Pierre_Provence"], MAT["A_Tuiles"]], c)

@stage("Provence : village de Gordes")
def build_gordes():
    c = coll("04_Provence")
    gx, gy = GORDES
    mb = MB()
    rnd = random.Random(21)
    placed = []
    for ring in range(9):
        r = 7 + ring * 5.0
        n = int(2 * math.pi * r / 5.5)
        for i in range(n):
            a = 2 * math.pi * (i + rnd.random() * 0.5) / n
            rr = r + rnd.uniform(-1.2, 1.2)
            px, py = gx + rr * math.cos(a), gy + rr * math.sin(a)
            if rnd.random() < 0.18:
                continue
            w, d, h = rnd.uniform(3.0, 5.2), rnd.uniform(2.6, 4.0), rnd.uniform(3.0, 5.5)
            zg = min(height(px + dx, py + dy) for dx in (-2, 2) for dy in (-2, 2))
            if near_path(px, py, zg + h + 1.5, 7.0):
                continue
            ang = a + math.pi / 2 + rnd.uniform(-0.15, 0.15)
            mb.box_rot(px, py, w, d, zg - 2.5, zg + h, ang, 0, 0)
            mb.frustum_rot(px, py, w + 0.3, d + 0.3, zg + h, zg + h + 1.1, 0.0, ang, 1, ridge=True)
            placed.append((px, py))
    top = height(gx, gy)
    mb.box(gx - 7, gx + 7, gy - 5, gy + 5, top - 3, top + 10, 0, 0)                    # château
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.cyl(gx + sx * 7, gy + sy * 5, top - 3, top + 12, 1.8, 1.8, 10, 0)
    mb.box(gx + 9, gx + 21, gy - 3, gy + 3, top - 4, top + 7, 0, 0)                    # église
    mb.frustum_rot(gx + 15, gy, 12, 6, top + 7, top + 9, 0.0, 0.0, 1, ridge=True)
    mb.box(gx + 19, gx + 22, gy - 1.5, gy + 1.5, top + 7, top + 15, 0, 0)               # clocher
    mb.build("Provence_Gordes", [MAT["A_Pierre_Provence"], MAT["A_Tuiles"]], c)
    log("   Gordes : %d maisons" % len(placed))

@stage("Provence : rivière du Verdon")
def build_verdon_water():
    c = coll("09_Eaux")
    mb = MB()
    prev = None
    x = 1795.0
    while x <= 2054.0:
        yv = verdon_y(x)
        dyx = (verdon_y(x + 1) - verdon_y(x - 1)) / 2.0
        n = math.hypot(1, dyx)
        nx, ny = -dyx / n, 1 / n
        a = mb.vert((x + nx * 15, yv + ny * 15, VERDON_WATER_Z))
        b = mb.vert((x - nx * 15, yv - ny * 15, VERDON_WATER_Z))
        if prev:
            mb.face([prev[1], b, a, prev[0]], 0)
        prev = (a, b); x += 3.0
    mb.build("Riviere_Verdon", [MAT["W_Verdon_turquoise"]], c)

@stage("Paris : la Seine")
def build_seine_water():
    c = coll("09_Eaux")
    mb = MB()
    P = _SEINE
    prev = None
    for i in range(len(P)):
        a = P[max(i - 1, 0)]; b = P[min(i + 1, len(P) - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]; n = math.hypot(tx, ty) or 1
        nx, ny = -ty / n, tx / n
        x, y = P[i]
        w = 25.0
        p = (mb.vert((x + nx * w, y + ny * w, SEINE_WATER_Z)), mb.vert((x - nx * w, y - ny * w, SEINE_WATER_Z)))
        if prev:
            mb.face([prev[1], p[1], p[0], prev[0]], 0)
        prev = p
    mb.build("Seine", [MAT["W_Seine"]], c)

@stage("Alpes : lac d'Annecy")
def build_annecy():
    c = coll("09_Eaux")
    mb = MB()
    seg = 96
    ctr = mb.vert((ANNECY[0], ANNECY[1], ANNECY_Z))
    ring = [mb.vert((ANNECY[0] + 1.08 * ANNECY_RX * math.cos(2 * math.pi * i / seg),
                     ANNECY[1] + 1.10 * ANNECY_RY * math.sin(2 * math.pi * i / seg), ANNECY_Z)) for i in range(seg)]
    for i in range(seg):
        mb.face([ctr, ring[i], ring[(i + 1) % seg]], 0)
    mb.build("Lac_d_Annecy", [MAT["W_Lac_Annecy"]], c)

# -------------------------------------------------------------- VÉGÉTATION
def _icosphere_canopy(bm, r, sx, sy, sz, z, seed, mat):
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
    for v in res["verts"]:
        n = vnoise(v.co.x * 1.3 + seed, v.co.y * 1.3, int(seed)) * 0.25 + vnoise(v.co.z * 1.9, v.co.x * 1.9, 5) * 0.12
        v.co = Vector((v.co.x * sx * (1 + n), v.co.y * sy * (1 + n), v.co.z * sz * (1 + n) + z))
    for f in bm.faces:
        if f.verts[0] in res["verts"]:
            f.material_index = mat

def _cone(bm, r0, r1, z0, z1, seg, mat):
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                                radius1=r0, radius2=r1, depth=z1 - z0)
    for v in res["verts"]:
        v.co.z += (z0 + z1) / 2
    vs = set(res["verts"])
    for f in bm.faces:
        if f.verts[0] in vs:
            f.material_index = mat

def make_tree(name, kind, c, seed=0):
    bm = bmesh.new()
    if kind == "feuillu":
        _cone(bm, 0.35, 0.22, -0.5, 4.5, 6, 1)
        _icosphere_canopy(bm, 3.0, 1.0, 1.0, 0.85, 6.5, seed, 0)
    elif kind == "platane":
        _cone(bm, 0.35, 0.25, -0.5, 4.5, 6, 1)
        _icosphere_canopy(bm, 3.0, 1.0, 1.0, 1.05, 7.3, seed, 0)
    elif kind == "peuplier":
        _cone(bm, 0.3, 0.15, -0.5, 3.0, 6, 1)
        _icosphere_canopy(bm, 1.5, 1.0, 1.0, 3.6, 7.5, seed, 0)
    elif kind == "sapin":
        _cone(bm, 0.3, 0.2, -0.5, 2.0, 6, 1)
        for k, (r, z0, z1) in enumerate(((2.6, 1.5, 6.0), (2.0, 4.0, 8.5), (1.3, 6.5, 11.0))):
            _cone(bm, r, 0.05, z0, z1, 8, 0)
    elif kind == "pin_parasol":
        _cone(bm, 0.3, 0.2, -0.5, 6.0, 6, 1)
        _icosphere_canopy(bm, 3.2, 1.0, 1.0, 0.38, 6.6, seed, 0)
    elif kind == "cypres":
        _cone(bm, 0.25, 0.2, -0.5, 1.0, 5, 1)
        _icosphere_canopy(bm, 1.0, 1.0, 1.0, 4.2, 4.6, seed, 0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    leaf = {"feuillu": "V_Feuillage", "platane": "V_Feuillage", "peuplier": "V_Feuillage_automne",
            "sapin": "V_Conifere", "pin_parasol": "V_Pin_parasol", "cypres": "V_Conifere"}[kind]
    me.materials.append(MAT[leaf]); me.materials.append(MAT["V_Ecorce"])
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    c.objects.link(ob)
    ob.location = (0, 0, -4000)     # prototypes cachés sous le monde
    return ob

def scatter_points():
    """Retourne {type_de_jeu: [(x, y, z, échelle)]}."""
    rnd = random.Random(1234)
    S = {k: [] for k in ("feuillus", "peupliers", "platanes", "sapins", "pins", "cypres")}
    def ok(x, y, z, top=13.0, m=7.0):
        return not near_path(x, y, z + top, m)
    # 1) forêts de campagne (Île-de-France, Loire, Normandie)
    step = 9.0
    x = -750.0
    while x < 1460:
        y = -550.0
        while y < 1050:
            px, py = x + rnd.uniform(-3.5, 3.5), y + rnd.uniform(-3.5, 3.5)
            y += step
            if rect_dist(px, py, -420, 380, -260, 260) < 25: continue
            if rect_dist(px, py, 520, 880, -140, 120) < 15: continue
            if _dist_seg(px, py, ALLEE_A[0], ALLEE_A[1], ALLEE_B[0], ALLEE_B[1]) < 40: continue
            dens = fbm(px / 170.0, py / 170.0, 3, 41)
            thr = 0.18 if px < 880 else 0.32
            if dens < thr: continue
            if px < 560 and py < 120 and dist_seine(px, py) < 32: continue
            if 860 < px < 1460 and py > coast_y(px) - 22: continue
            z = height(px, py)
            if z < 1.5: continue
            if not ok(px, py, z): continue
            kind = "peupliers" if rnd.random() < 0.08 else "feuillus"
            S[kind].append((px, py, z, rnd.uniform(0.75, 1.25)))
        x += step
    # 2) Paris : arbres des quais et du Champ-de-Mars
    for xx in range(-400, 380, 8):
        for side in (-1, 1):
            yy = seine_y(xx) + side * 19.5
            if any(abs(xx - b) < 6 for b in (-260, -150, -40, 115, 250, 345)): continue
            if ok(xx, yy, 1.0, 9.0, 5.0):
                S["platanes"].append((xx, yy, 1.0, 0.62))
    for yy in range(-205, -64, 7):
        for xx in (38, 82):
            S["platanes"].append((xx, yy, 1.0, 0.7))
    # 3) allée de Chambord
    ax, ay = ALLEE_A; bx, by = ALLEE_B
    L = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / L, (by - ay) / L
    t = 4.0
    while t < L:
        for side in (-10.5, 10.5):
            xx, yy = ax + ux * t - uy * side, ay + uy * t + ux * side
            S["platanes"].append((xx, yy, height(xx, yy), 0.95))
        t += 7.0
    # bosquets du domaine
    for i in range(160):
        px, py = rnd.uniform(520, 880), rnd.uniform(-140, 120)
        if rect_dist(px, py, 570, 670, -80, 80) < 12: continue
        if _dist_seg(px, py, ALLEE_A[0], ALLEE_A[1], ALLEE_B[0], ALLEE_B[1]) < 18: continue
        z = height(px, py)
        if ok(px, py, z): S["feuillus"].append((px, py, z, rnd.uniform(0.8, 1.2)))
    # 4) Provence : pins, cyprès
    x = 1440.0
    while x < 2080:
        y = -300.0
        while y < 800:
            px, py = x + rnd.uniform(-5, 5), y + rnd.uniform(-5, 5)
            y += 11.0
            x0, x1, y0, y1 = LAVANDE_RECT
            if rect_dist(px, py, x0, x1, y0, y1) < 6: continue
            if math.hypot(px - GORDES[0], py - GORDES[1]) < 52: continue
            if VERDON_X0 < px < 2090 and abs(py - verdon_y(px)) < 40: continue
            if rnd.random() > 0.28 + 0.4 * max(0.0, fbm(px / 120, py / 120, 2, 44)): continue
            z = height(px, py)
            if z < 2.0 or not ok(px, py, z): continue
            S["pins"].append((px, py, z, rnd.uniform(0.7, 1.15)))
        x += 11.0
    for i in range(140):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(48, 90)
        px, py = GORDES[0] + r * math.cos(a), GORDES[1] + r * math.sin(a)
        z = height(px, py)
        if ok(px, py, z): S["cypres"].append((px, py, z, rnd.uniform(0.8, 1.2)))
    for k in range(40):   # haies de cyprès en bordure des champs
        px = LAVANDE_RECT[0] + k * 3.5
        z = height(px, LAVANDE_RECT[2] - 4)
        if ok(px, LAVANDE_RECT[2] - 4, z): S["cypres"].append((px, LAVANDE_RECT[2] - 4, z, 0.9))
    # 5) Alpes : forêts de sapins
    x = 2080.0
    while x < 3300:
        y = -350.0
        while y < 800:
            px, py = x + rnd.uniform(-4, 4), y + rnd.uniform(-4, 4)
            y += 10.0
            z = height(px, py)
            if not (44.5 < z < 185): continue
            gx = (height(px + 3, py) - height(px - 3, py)) / 6; gy = (height(px, py + 3) - height(px, py - 3)) / 6
            if gx * gx + gy * gy > 0.75: continue
            if fbm(px / 140, py / 140, 3, 47) < -0.05: continue
            if not ok(px, py, z, 12.0): continue
            S["sapins"].append((px, py, z, rnd.uniform(0.75, 1.35)))
        x += 10.0
    return S

def _gn_scatter_group(name, proto_coll, smin, smax):
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; Lk = ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    m2p = N.new("GeometryNodeMeshToPoints")
    iop = N.new("GeometryNodeInstanceOnPoints")
    ci = N.new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = proto_coll
    _set(ci, "Separate Children", True); _set(ci, "Reset Children", True)
    try: ci.transform_space = "ORIGINAL"
    except Exception: pass
    _set(iop, "Pick Instance", True)
    nproto = len(proto_coll.objects)
    ri = N.new("FunctionNodeRandomValue"); ri.data_type = "INT"
    for s in ri.inputs:
        if s.type == "INT" and s.name == "Min": s.default_value = 0
        if s.type == "INT" and s.name == "Max": s.default_value = max(nproto - 1, 0)
    rr = N.new("FunctionNodeRandomValue"); rr.data_type = "FLOAT_VECTOR"
    for s in rr.inputs:
        if s.type == "VECTOR" and s.name == "Min": s.default_value = (0, 0, 0)
        if s.type == "VECTOR" and s.name == "Max": s.default_value = (0.06, 0.06, 6.283)
    # l'échelle par point est stockée dans l'attribut « echelle » (≈ rayon des points)
    na = N.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT"
    na.inputs["Name"].default_value = "echelle"
    Lk.new(gi.outputs[0], m2p.inputs["Mesh"])
    Lk.new(m2p.outputs["Points"], iop.inputs["Points"])
    Lk.new(ci.outputs[0], iop.inputs["Instance"])
    Lk.new(ri.outputs[[o.type for o in ri.outputs].index("INT")], iop.inputs["Instance Index"])
    Lk.new(rr.outputs[[o.type for o in rr.outputs].index("VECTOR")], iop.inputs["Rotation"])
    Lk.new(na.outputs[[o.type for o in na.outputs].index("VALUE")], iop.inputs["Scale"])
    Lk.new(iop.outputs[0], go.inputs[0])
    return ng

@stage("Végétation (instances)")
def build_vegetation():
    cv = coll("08_Vegetation")
    protos = coll("Prototypes_vegetation", cv)
    sets = {
        "feuillus": [("feuillu", 0), ("feuillu", 3), ("feuillu", 7)],
        "peupliers": [("peuplier", 0), ("peuplier", 4)],
        "platanes": [("platane", 0), ("platane", 2)],
        "sapins": [("sapin", 0), ("sapin", 1)],
        "pins": [("pin_parasol", 0), ("pin_parasol", 5)],
        "cypres": [("cypres", 0), ("cypres", 2)],
    }
    pcolls = {}
    for key, kinds in sets.items():
        pc = coll("Proto_" + key, protos)
        for i, (kind, seed) in enumerate(kinds):
            make_tree("Proto_%s_%d" % (key, i), kind, pc, seed)
        pcolls[key] = pc
    S = scatter_points()
    total = 0
    for key, pts in S.items():
        if not pts:
            continue
        me = bpy.data.meshes.new("Semis_" + key)
        me.from_pydata([(x, y, z) for x, y, z, s in pts], [], [])
        attr = me.attributes.new("echelle", "FLOAT", "POINT")
        attr.data.foreach_set("value", [s for x, y, z, s in pts])
        me.update()
        ob = bpy.data.objects.new("Semis_" + key, me)
        cv.objects.link(ob)
        try:
            mod = ob.modifiers.new("Instances", "NODES")
            mod.node_group = _gn_scatter_group("GN_Semis_" + key, pcolls[key], 0.8, 1.2)
        except Exception:
            log("   Geometry Nodes indisponible → instanciation par sommets\n" + traceback.format_exc())
            ob.modifiers.clear()
            ob.instance_type = "VERTS"
            child = pcolls[key].objects[0]
            child.parent = ob
            child.location = (0, 0, 0)
        total += len(pts)
        log("   %-10s %6d arbres" % (key, len(pts)))
    log("   total végétation : %d instances" % total)

# ------------------------------------------------------------- ATMOSPHÈRE
CLOUDS = [  # (x, y, z, sx, sy, sz)
    (2382, 196, 176, 62, 44, 24), (2408, 214, 214, 52, 40, 20), (2355, 175, 150, 45, 34, 16),
    (2440, 160, 228, 60, 46, 18), (2300, 260, 170, 70, 50, 20),
    (2560, -60, 230, 150, 90, 30), (2900, -40, 240, 160, 110, 32), (3020, 260, 230, 140, 120, 28),
    (2860, 470, 235, 170, 100, 30), (2560, 470, 225, 150, 90, 26), (2700, 640, 250, 200, 120, 34),
    (3100, 100, 250, 150, 140, 30), (2650, -250, 260, 200, 110, 36),
    (2800, 150, 620, 300, 200, 50), (2500, 350, 580, 220, 160, 45),
    (400, 300, 700, 260, 150, 40), (-100, -250, 700, 300, 180, 40), (1000, -300, 700, 280, 170, 40),
    (1300, 800, 700, 350, 200, 40), (1700, 650, 700, 300, 180, 40), (1900, -150, 700, 260, 160, 40),
]

@stage("Nuages volumétriques")
def build_clouds():
    c = coll("06_Atmosphere")
    for i, (x, y, z, sx, sy, sz) in enumerate(CLOUDS):
        mb = MB(); mb.box(-1, 1, -1, 1, -1, 1, 0, bottom=True)
        ob = mb.build("Nuage_%02d" % i, [MAT["VOL_Nuage"]], c)
        ob.location = (x, y, z); ob.scale = (sx, sy, sz)
        ob.rotation_euler = (0, 0, random.Random(i).uniform(-0.6, 0.6))
        try: ob.visible_shadow = True
        except Exception: pass

@stage("Brume / perspective atmosphérique")
def build_haze():
    c = coll("06_Atmosphere")
    mb = MB(); mb.box(-1, 1, -1, 1, -1, 1, 0, bottom=True)
    ob = mb.build("Brume_atmospherique", [MAT["VOL_Brume_atmospherique"]], c)
    ob.location = (1400, 500, 430); ob.scale = (2900, 2000, 460)
    ob.display_type = "BOUNDS"
    ob.hide_select = True

SUN_KEYS = [  # image, élévation°, azimut° (0 = est, 90 = nord), couleur, intensité
    (1,   3.0,  15, (1.00, 0.50, 0.26), 3.0),
    (72,  8.0,   5, (1.00, 0.63, 0.40), 3.6),
    (144, 13.0, -10, (1.00, 0.72, 0.44), 4.2),
    (216, 18.0, -15, (1.00, 0.82, 0.62), 4.6),
    (288, 36.0, -40, (1.00, 0.95, 0.88), 5.0),
    (360, 24.0, -55, (1.00, 0.88, 0.72), 4.8),
    (432, 17.0, -62, (1.00, 0.78, 0.55), 4.4),
]

@stage("Soleil et ciel animés")
def build_sun_sky():
    c = coll("06_Atmosphere")
    ld = bpy.data.lights.new("Soleil", "SUN")
    ld.angle = math.radians(0.6)
    sun = bpy.data.objects.new("Soleil", ld); c.objects.link(sun)
    sun.rotation_mode = "XYZ"
    prev = None
    for f, el, az, col, st in SUN_KEYS:
        e, a = math.radians(el), math.radians(az)
        d = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
        eul = d.to_track_quat("Z", "Y").to_euler("XYZ", prev) if prev else d.to_track_quat("Z", "Y").to_euler("XYZ")
        prev = eul
        sun.rotation_euler = eul; sun.keyframe_insert("rotation_euler", frame=f)
        ld.color = col; ld.keyframe_insert("color", frame=f)
        ld.energy = st; ld.keyframe_insert("energy", frame=f)
    # monde
    w = bpy.data.worlds.new("Ciel_France")
    SCENE.world = w
    try: w.use_nodes = True
    except Exception: pass
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); out.location = (400, 0)
    bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (200, 0)
    sky = nt.nodes.new("ShaderNodeTexSky"); sky.location = (-100, 0)
    items = [i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items]
    for t in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "HOSEK_WILKIE", "PREETHAM"):
        if t in items:
            sky.sky_type = t; break
    log("   type de ciel : %s" % sky.sky_type)
    for attr, val in (("sun_disc", False), ("altitude", 300.0), ("air_density", 1.0),
                      ("dust_density", 2.2), ("aerosol_density", 2.2), ("ozone_density", 1.0)):
        if hasattr(sky, attr):
            try: setattr(sky, attr, val)
            except Exception: pass
    nt.links.new(sky.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs["Surface"])
    bg.inputs["Strength"].default_value = 0.3
    for f, el, az, col, st in SUN_KEYS:
        if hasattr(sky, "sun_elevation"):
            sky.sun_elevation = math.radians(el)
            sky.keyframe_insert("sun_elevation", frame=f)
        if hasattr(sky, "sun_rotation"):
            sky.sun_rotation = (math.radians(az) - math.pi / 2) % (2 * math.pi)
            sky.keyframe_insert("sun_rotation", frame=f)

# ------------------------------------------------------------------ CAMÉRA
def _wrap(a):
    while a > 180: a -= 360
    while a < -180: a += 360
    return a

@stage("Caméra drone (plan-séquence)")
def build_camera():
    c = coll("00_Camera")
    cd = bpy.data.cameras.new("CAM_Drone")
    cd.sensor_width = 36.0
    cd.clip_start = 0.3; cd.clip_end = 12000.0
    cam = bpy.data.objects.new("CAM_Drone", cd); c.objects.link(cam)
    SCENE.camera = cam
    cam.rotation_mode = "XYZ"
    K = camera_keys()
    yaws = [math.degrees(math.atan2(k["t"][1] - k["p"][1], k["t"][0] - k["p"][0])) for k in K]
    prev = None
    ck = coll("Points_cles_trajectoire", c)
    for i, k in enumerate(K):
        p, t = Vector(k["p"]), Vector(k["t"])
        if k["roll"] is None:
            i0, i1 = max(i - 1, 0), min(i + 1, len(K) - 1)
            rate = _wrap(yaws[i1] - yaws[i0]) / max(K[i1]["f"] - K[i0]["f"], 1)
            roll = clamp(rate * 1.8, -14.0, 14.0)
        else:
            roll = k["roll"]
        q = (t - p).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), math.radians(roll))
        eul = q.to_euler("XYZ", prev) if prev else q.to_euler("XYZ")
        prev = eul
        cam.location = p; cam.rotation_euler = eul
        cam.keyframe_insert("location", frame=k["f"])
        cam.keyframe_insert("rotation_euler", frame=k["f"])
        cd.lens = k["lens"]; cd.keyframe_insert("lens", frame=k["f"])
        # repère visuel du point clé
        e = bpy.data.objects.new("CLE_%03d_%s" % (max(k["f"], 0), k["label"]), None)
        e.empty_display_type = "SPHERE"; e.empty_display_size = 2.0
        e.location = p; ck.objects.link(e)
        e.hide_render = True
    # courbes de Bézier, poignées automatiques limitées
    for idb in (cam, cd):
        ad = idb.animation_data
        if ad and ad.action:
            for fc in _fcurves(ad.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"; kp.handle_right_type = "AUTO_CLAMPED"
                fc.update()
    # tracé de la trajectoire (courbe visible dans la vue 3D)
    pts = []
    for f in range(FRAME_START, FRAME_END + 1):
        pts.append(tuple(_eval_loc(cam, f)))
    cu = bpy.data.curves.new("Trajectoire_camera", "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for pt, (x, y, z) in zip(sp.points, pts):
        pt.co = (x, y, z, 1.0)
    cu.bevel_depth = 0.35
    tr = bpy.data.objects.new("Trajectoire_camera", cu); c.objects.link(tr)
    tr.hide_render = True
    m = mat_simple("UI_Trajectoire", (1.0, 0.25, 0.05), 0.5, emit=None)
    cu.materials.append(m)
    # marqueurs de la timeline
    for f, name in ((1, "1 PARIS"), (73, "2 LOIRE - Chambord"), (145, "3 NORMANDIE - Etretat / Mont-Saint-Michel"),
                    (217, "4 PROVENCE - Luberon / Gordes / Verdon"), (289, "5 ALPES - Annecy / Mont-Blanc")):
        SCENE.timeline_markers.new(name, frame=f)
    return cam

def _fcurves(action):
    """Compatible Blender 4.x (action.fcurves) et 4.4+/5.x (actions en couches)."""
    try:
        fcs = list(action.fcurves)
        if fcs:
            return fcs
    except Exception:
        pass
    out = []
    try:
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    except Exception:
        pass
    return out

def _eval_loc(ob, f):
    fcs = [fc for fc in _fcurves(ob.animation_data.action) if fc.data_path == "location"]
    v = [0.0, 0.0, 0.0]
    for fc in fcs:
        v[fc.array_index] = fc.evaluate(f)
    return v

# ----------------------------------------------------------------- rendu
@stage("Réglages de rendu")
def setup_render():
    s = SCENE
    s.frame_start, s.frame_end = FRAME_START, FRAME_END
    s.render.fps = FPS
    s.render.resolution_x, s.render.resolution_y = 1920, 1080
    s.render.resolution_percentage = 50
    engines = [e.identifier for e in s.render.bl_rna.properties["engine"].enum_items]
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        if eng in engines:
            s.render.engine = eng; break
    ee = s.eevee
    for attr, val in (("taa_render_samples", 16), ("taa_samples", 8), ("use_raytracing", True),
                      ("use_shadows", True), ("volumetric_end", 4500.0), ("volumetric_start", 0.5),
                      ("volumetric_tile_size", "8"), ("volumetric_samples", 64),
                      ("volumetric_sample_distribution", 0.9), ("use_volumetric_shadows", True),
                      ("shadow_ray_count", 1), ("use_gtao", True), ("use_bloom", True)):
        if hasattr(ee, attr):
            try: setattr(ee, attr, val)
            except Exception: pass
    try:
        s.render.use_motion_blur = True
        s.render.motion_blur_shutter = 0.2
    except Exception:
        pass
    vs = s.view_settings
    try:
        vs.view_transform = "AgX"
        try: vs.look = "AgX - Punchy"
        except Exception: pass
    except Exception:
        try: vs.view_transform = "Filmic"; vs.look = "Medium High Contrast"
        except Exception: pass
    vs.exposure = -0.4
    try:
        s.cycles.samples = 128
        s.cycles.use_denoising = True
    except Exception:
        pass
    s.render.filepath = "//rendu/voyage_france_"
    try:
        im = s.render.image_settings
        if hasattr(im, "media_type"):
            im.media_type = "VIDEO"
        im.file_format = "FFMPEG"
        s.render.ffmpeg.format = "MPEG4"
        s.render.ffmpeg.codec = "H264"
        s.render.ffmpeg.constant_rate_factor = "HIGH"
    except Exception:
        log("   sortie vidéo : gardée en images (" + s.render.image_settings.file_format + ")")
    # vues 3D : distance d'affichage + vue caméra
    try:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                if area.type == "VIEW_3D":
                    sp = area.spaces.active
                    sp.clip_end = 15000.0; sp.clip_start = 0.5
                    sp.shading.type = "SOLID"
                    sp.region_3d.view_perspective = "CAMERA"
    except Exception:
        pass
    s.frame_set(FRAME_START)

# ------------------------------------------------------------------- main
SCENE = None

def main():
    global SCENE
    t0 = time.time()
    REPORT.clear()
    COLLS.clear()
    name = "Voyage_France_Previz"
    old = bpy.data.scenes.get(name)
    if old is not None:
        old.name = name + "_ancienne"
    SCENE = bpy.data.scenes.new(name)
    try:
        bpy.context.window.scene = SCENE
    except Exception:
        pass
    if old is not None:
        try:
            bpy.data.scenes.remove(old)
        except Exception:
            pass
    path_samples()
    build_materials()
    build_terrain()
    build_seine_water()
    build_paris_buildings()
    build_bridges()
    build_eiffel()
    build_chambord()
    build_etretat()
    build_sea()
    build_msm()
    build_lavender()
    build_gordes()
    build_verdon_water()
    build_annecy()
    build_vegetation()
    build_clouds()
    build_haze()
    build_sun_sky()
    build_camera()
    setup_render()
    errs = [r for r in REPORT if r.startswith("ERREUR")]
    log("Terminé en %.0f s — %d erreur(s)." % (time.time() - t0, len(errs)))
    txt = bpy.data.texts.get("Rapport_construction") or bpy.data.texts.new("Rapport_construction")
    txt.clear(); txt.write("\n".join(REPORT))
    return errs

if __name__ == "__main__" and bpy is not None:
    main()
