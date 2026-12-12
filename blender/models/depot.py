# Dépôt (Open source) : un entrepôt de marchandises à toit en berceau, grande porte roulante entrouverte sur trois piles
# de caisses, une par projet publié. Enseigne et voyants d'état au-dessus de la porte ajoutés en direct par la scène.
import math

from mathutils import Matrix, Vector

from lib import area_light, bake_export, blob, box, cyl, mat, point_light, prism_y, windows


def _tilt(parts, pivot, angle):
    """Penche un ensemble de pièces autour d'un axe parallèle à x : un diable appuyé contre son chargement."""
    rot = Matrix.Rotation(angle, 3, "X")
    p = Vector(pivot)
    for o in parts:
        o.location = p + rot @ (o.location - p)
        o.rotation_euler[0] += angle


def build(out, atlas):
    # Tôle peinte ocre : chaude à côté du bleu canard de la poste, sans reprendre la brique de l'atelier
    tin = mat("tin", "#d39a4e", 0.75)
    tin_rib = mat("tin_rib", "#e3ad62", 0.7)
    brick = mat("brick", "#8d5550", 0.85)
    trim = mat("trim", "#2b2645", 0.6)
    roof = mat("roof", "#56607e", 0.65)
    steel = mat("steel", "#d6d3e6", 0.4)
    shutter = mat("shutter", "#c9c6d8", 0.5)
    groove = mat("groove", "#8c88a3", 0.6)
    skylight = mat("skylight", "#000000", 0.5, emit="#ffc98a", power=1.1)
    concrete = mat("concrete", "#b9adbf", 0.85)
    hazard = mat("hazard", "#ffd23c", 0.55)
    rubber = mat("rubber", "#26222f", 0.8)
    paving = mat("paving", "#6d6480", 0.8)
    plaster = mat("plaster", "#f0d9b5", 0.85)
    floor = mat("floor", "#a89080", 0.8)
    wood = mat("wood", "#c79763", 0.7)
    pallet = mat("pallet", "#a8794c", 0.8)
    crate = mat("crate", "#b98a5c", 0.8)
    slat = mat("slat", "#8a6440", 0.8)
    bulb = mat("bulb", "#000000", 0.5, emit="#ffd49a", power=12.0)
    tube = mat("tube", "#ffffff", 0.5, emit="#ffe2b8", power=10.0)
    # Une couleur par projet publié, reprise par les voyants de la scène
    accents = [mat("stack_a", "#ff8a3d", 0.6), mat("stack_b", "#5f9dff", 0.6), mat("stack_c", "#4fd39a", 0.6)]

    box("parvis", (5.5, 5.5, 0.04), (0, 0, 0.02), paving, 0)
    W, D, H = 5.0, 3.7, 2.3
    Y = 0.45
    F, B = Y - D / 2, Y + D / 2
    L, R = -W / 2, W / 2
    t = 0.12
    Z0 = 0.04
    FZ = 0.42  # plancher à hauteur de quai
    DW, DT = 2.3, FZ + 1.5  # largeur et haut de la baie
    RISE = 0.55

    # --- Enveloppe : des murs séparés, pour qu'on voie l'intérieur par la porte -------------------
    box("floor", (W - 2 * t, D - 2 * t, FZ - Z0), (0, Y, (Z0 + FZ) / 2), floor, 0)
    box("back", (W, t, H), (0, B - t / 2, Z0 + H / 2), tin, 0.012)
    # Les murs latéraux s'arrêtent derrière la façade : deux faces confondues noircissent à la cuisson
    box("left", (t, D - t, H), (L + t / 2, Y + t / 2, Z0 + H / 2), tin, 0.012)
    box("right", (t, D - t, H), (R - t / 2, Y + t / 2, Z0 + H / 2), tin, 0.012)
    side = (W - DW) / 2
    box("front_l", (side, t, H), (L + side / 2, F + t / 2, Z0 + H / 2), tin, 0.012)
    box("front_r", (side, t, H), (R - side / 2, F + t / 2, Z0 + H / 2), tin, 0.012)
    box("front_top", (DW, t, Z0 + H - DT), (0, F + t / 2, (DT + Z0 + H) / 2), tin, 0.012)

    # Pignons en arc et toit en berceau : la silhouette d'un dépôt de marchandises
    radius = (W * W / 4 + RISE * RISE) / (2 * RISE)

    def arc(half, r, z_base, n=18):
        c = z_base + RISE - radius
        return [(x, c + math.sqrt(r * r - x * x)) for x in (-half + 2 * half * i / n for i in range(n + 1))]

    top = Z0 + H
    # Le pignon mord dans la voûte : une face posée contre une autre noircirait à la cuisson
    gable = arc(W / 2, radius + 0.03, top)
    prism_y("gable_front", [(L, top)] + gable[1:-1] + [(R, top)], F, F + t, tin, 0)
    prism_y("gable_back", [(L, top)] + gable[1:-1] + [(R, top)], B - t, B, tin, 0)
    outer = arc(W / 2 + 0.12, radius + 0.07, top)
    inner = arc(W / 2 + 0.12, radius, top)
    prism_y("vault", outer + inner[::-1], F - 0.14, B + 0.14, roof, 0)
    box("ceiling", (W - 2 * t, D - 2 * t, 0.03), (0, Y, top - 0.015), plaster, 0)
    # Verrières de part et d'autre du faîte
    for s in (-1, 1):
        x = s * 0.62
        a = math.asin(x / radius)
        z = top + RISE - radius + math.sqrt(radius * radius - x * x) + 0.08
        for k, y in enumerate((F + 0.55, Y, B - 0.55)):
            frame = box(f"skyframe_{s}_{k}", (0.62, 0.95, 0.05), (x, y, z), trim, 0.006)
            frame.rotation_euler[1] = a
            glass = box(f"skylight_{s}_{k}", (0.52, 0.85, 0.03), (x + math.sin(a) * 0.02, y, z + math.cos(a) * 0.02), skylight, 0)
            glass.rotation_euler[1] = a
    for k, y in enumerate((F + 0.9, B - 0.9)):
        cyl(f"vent_{k}", 0.1, 0.18, (0, y, top + RISE + 0.15), steel, "z", 16)
        cyl(f"vent_cap_{k}", 0.13, 0.08, (0, y, top + RISE + 0.27), trim, "z", 16, radius2=0.04)

    # Soubassement de brique et nervures de la tôle, sur les deux façades vues depuis la rue
    PB = 0.5
    for name, (x0, x1) in (("l", (L, -DW / 2 - 0.06)), ("r", (DW / 2 + 0.06, R))):
        box(f"plinth_front_{name}", (x1 - x0, 0.04, PB), ((x0 + x1) / 2, F - 0.02, Z0 + PB / 2), brick, 0.008)
    box("plinth_left", (0.04, D, PB), (L - 0.02, Y, Z0 + PB / 2), brick, 0.008)
    box("plinth_right", (0.04, D, PB), (R + 0.02, Y, Z0 + PB / 2), brick, 0.008)
    def ribs(face, u0, u1, holes):
        """Nervures verticales, interrompues là où une fenêtre perce la tôle. holes : (centre, demi-largeur, bas, haut)."""
        u = u0
        while u < u1:
            spans = [(Z0 + PB, top - 0.02)]
            for c, half, z0, z1 in holes:
                if abs(u - c) < half + 0.04:
                    spans = [s for a, b in spans for s in ((a, min(b, z0 - 0.04)), (max(a, z1 + 0.04), b)) if s[1] - s[0] > 0.05]
            for k, (a, b) in enumerate(spans):
                if face == "front":
                    box(f"rib_f_{u:.2f}_{k}", (0.05, 0.025, b - a), (u, F - 0.0125, (a + b) / 2), tin_rib, 0)
                else:
                    box(f"rib_l_{u:.2f}_{k}", (0.025, 0.05, b - a), (L - 0.0125, u, (a + b) / 2), tin_rib, 0)
            u += 0.17

    ribs("front", L + 0.1, -DW / 2 - 0.12, [(-1.55, 0.05, 1.9, 2.06)])
    ribs("front", DW / 2 + 0.16, R - 0.05, [(1.9, 0.3, 1.2, 1.8), (1.55, 0.05, 1.9, 2.06)])
    du = (D - 0.8) / 4
    ribs("left", F + 0.12, B - 0.05, [(F + 0.4 + du * (c + 0.5), 0.26, 1.54, 1.96) for c in range(4)])
    # Chaînages d'angle et rive du toit
    for x in (L, R):
        box(f"corner_{x}", (0.1, 0.1, H), (x, F, Z0 + H / 2), trim, 0.01)
    box("eave_front", (W + 0.06, 0.06, 0.06), (0, F - 0.02, top), trim, 0.006)
    box("eave_left", (0.06, D + 0.06, 0.06), (L - 0.02, Y, top), trim, 0.006)
    cyl("downpipe", 0.035, H - 0.1, (L - 0.05, F + 0.12, Z0 + (H - 0.1) / 2), trim, "z", 10)

    # --- Baie de chargement : encadrement, rideau roulant à moitié levé ---------------------
    for x in (-DW / 2 - 0.05, DW / 2 + 0.05):
        box(f"jamb_{x}", (0.1, 0.16, DT - FZ + 0.05), (x, F - 0.02, (FZ + DT) / 2), trim, 0.008)
    box("lintel", (DW + 0.2, 0.16, 0.1), (0, F - 0.02, DT + 0.05), trim, 0.01)
    box("roll_box", (DW + 0.1, 0.2, 0.16), (0, F - 0.07, DT + 0.18), shutter, 0.02)
    # Trois douilles au-dessus du caisson : la scène y allume un voyant par projet
    for k, x in enumerate((-0.36, 0, 0.36)):
        cyl(f"lamp_socket_{k}", 0.055, 0.05, (x, F - 0.025, DT + 0.32), trim, "y", 18)
    SH = 0.68
    box("shutter", (DW, 0.03, SH), (0, F + 0.03, DT - SH / 2), shutter, 0)
    for k in range(6):
        box(f"shutter_groove_{k}", (DW, 0.034, 0.014), (0, F + 0.03, DT - 0.06 - k * 0.11), groove, 0)
    box("shutter_bar", (DW, 0.06, 0.05), (0, F + 0.02, DT - SH), trim, 0.006)
    box("shutter_grip", (0.24, 0.04, 0.03), (0, F - 0.01, DT - SH - 0.04), steel, 0.004)

    # --- Intérieur, vu par la baie : enduits clairs et lumière franche --------------------
    IL, IR, IB, IF = L + t, R - t, B - t, F + t
    box("lining_back", (IR - IL, 0.03, top - FZ), (0, IB + 0.005, (FZ + top) / 2), plaster, 0)
    for xw, sgn in ((IL, 1), (IR, -1)):
        box(f"lining_{sgn}", (0.03, IB - IF, top - FZ), (xw - sgn * 0.005, (IB + IF) / 2, (FZ + top) / 2), plaster, 0)
    for k, x in enumerate((-1.2, 0, 1.2)):
        box(f"tube_{k}", (0.07, 2.2, 0.03), (x, Y + 0.2, top - 0.05), tube, 0)
    # Rayonnage du fond : du stock neutre, pour que les trois piles de devant ressortent
    for z in (FZ + 0.02, FZ + 0.62, FZ + 1.22):
        box(f"rack_{z:.2f}", (IR - IL - 0.3, 0.42, 0.04), (0, IB - 0.24, z), wood, 0)
    for x in (IL + 0.2, -0.75, 0.75, IR - 0.2):
        for y in (IB - 0.42, IB - 0.06):
            box(f"upright_{x:.2f}_{y:.2f}", (0.04, 0.04, 1.3), (x, y, FZ + 0.65), trim, 0)
    for z in (FZ + 0.04, FZ + 0.64, FZ + 1.24):
        x = IL + 0.3
        k = 0
        while x < IR - 0.3:
            w = 0.3 + (k * 7 % 3) * 0.06
            h = 0.28 + (k * 5 % 4) * 0.05
            box(f"stock_{z:.2f}_{k}", (w, 0.34, h), (x + w / 2, IB - 0.24, z + 0.02 + h / 2), crate if k % 3 else slat, 0)
            x += w + 0.06
            k += 1

    def crate_at(name, size, at, material):
        """Caisse à claire-voie : le volume et deux lattes sur chaque face vue."""
        sx, sy, sz = size
        x, y, z = at
        parts = [box(name, size, at, material, 0.012)]
        for k, dz in enumerate((-sz * 0.28, sz * 0.28)):
            parts.append(box(f"{name}_lf{k}", (sx + 0.012, 0.012, sz * 0.14), (x, y - sy / 2 - 0.004, z + dz), slat, 0))
            parts.append(box(f"{name}_ll{k}", (0.012, sy + 0.012, sz * 0.14), (x - sx / 2 - 0.004, y, z + dz), slat, 0))
        return parts

    def pallet_at(name, at, w=0.62, d=0.5):
        x, y, z = at
        box(f"{name}_deck", (w, d, 0.035), (x, y, z + 0.085), pallet, 0.004)
        for k, yy in enumerate((-d / 2 + 0.05, 0, d / 2 - 0.05)):
            box(f"{name}_runner_{k}", (w, 0.07, 0.07), (x, y + yy, z + 0.035), slat, 0)
        return z + 0.1

    # Les trois piles, une par projet. La rue regarde la baie de biais, depuis la gauche : décalées vers la droite,
    # elles se partagent la largeur de l'ouverture au lieu de se cacher derrière le jambage gauche
    for i, (x, y) in enumerate(((-0.28, F + 0.65), (0.52, F + 0.85), (1.08, F + 0.65))):
        m = accents[i]
        z = pallet_at(f"stack_{i}", (x, y, FZ))
        s = 0.27
        crate_at(f"stack_{i}_a", (s, s, s), (x - 0.15, y, z + s / 2), m)
        crate_at(f"stack_{i}_b", (s, s, s), (x + 0.15, y, z + s / 2), m)
        crate_at(f"stack_{i}_c", (s, s, s), (x - 0.02 + i * 0.03, y + 0.02, z + 1.5 * s + 0.005), m)
        if i != 1:
            crate_at(f"stack_{i}_d", (0.2, 0.2, 0.2), (x + 0.15, y - 0.02, z + s + 0.105), m)

    # --- Quai de chargement devant la baie ------------------------------------------
    QX0, QX1 = -2.0, 1.6
    QD = 0.82
    # Le quai traverse le mur jusqu'au plancher : il sert aussi de seuil à la baie
    box("dock", (QX1 - QX0, QD + t, FZ - Z0), ((QX0 + QX1) / 2, F - (QD - t) / 2, (Z0 + FZ) / 2), concrete, 0.012)
    n = 18
    for k in range(n):
        w = (QX1 - QX0) / n
        box(f"dock_edge_{k}", (w, 0.02, 0.07), (QX0 + w * (k + 0.5), F - QD - 0.01, FZ - 0.045), hazard if k % 2 == 0 else rubber, 0)
    for x in (-0.85, 0.85):
        box(f"bumper_{x}", (0.16, 0.08, 0.2), (x, F - QD - 0.04, FZ - 0.2), rubber, 0.012)
    for x in (QX0 - 0.15, QX1 + 0.15):
        cyl(f"bollard_{x}", 0.06, 0.5, (x, F - QD + 0.08, Z0 + 0.25), hazard, "z", 14)
        cyl(f"bollard_cap_{x}", 0.065, 0.06, (x, F - QD + 0.08, Z0 + 0.52), rubber, "z", 14)
    # Sur le quai : une palette chargée à droite et une caisse seule contre le mur à gauche.
    # Tout ce qui est posé devant reste hors de la ligne entre la caméra de rue et les trois piles.
    z = pallet_at("dock_pallet", (1.15, F - 0.4, FZ))
    crate_at("dock_crate_a", (0.3, 0.3, 0.3), (1.0, F - 0.4, z + 0.15), crate)
    crate_at("dock_crate_b", (0.24, 0.24, 0.24), (1.32, F - 0.38, z + 0.12), crate)
    crate_at("dock_crate_c", (0.22, 0.22, 0.22), (1.05, F - 0.42, z + 0.3 + 0.11), slat)
    crate_at("dock_crate_d", (0.24, 0.24, 0.24), (-1.82, F - 0.2, FZ + 0.12), crate)

    # Diable au pied du quai, appuyé contre sa caisse
    HX, HY = -2.36, F - 0.95
    parts = []
    for s in (-1, 1):
        parts.append(cyl(f"truck_rail_{s}", 0.014, 0.95, (HX + s * 0.13, HY + 0.12, Z0 + 0.53), trim, "z", 8))
        parts.append(cyl(f"truck_wheel_{s}", 0.075, 0.045, (HX + s * 0.17, HY + 0.12, Z0 + 0.075), rubber, "x", 16))
    parts.append(cyl("truck_handle", 0.016, 0.3, (HX, HY + 0.12, Z0 + 1.0), trim, "x", 8))
    parts.append(cyl("truck_axle", 0.012, 0.36, (HX, HY + 0.12, Z0 + 0.075), steel, "x", 8))
    parts.append(box("truck_nose", (0.3, 0.16, 0.02), (HX, HY + 0.02, Z0 + 0.06), steel, 0.004))
    parts += crate_at("truck_crate_a", (0.26, 0.2, 0.26), (HX, HY + 0.01, Z0 + 0.2), crate)
    parts += crate_at("truck_crate_b", (0.22, 0.18, 0.2), (HX, HY + 0.01, Z0 + 0.435), slat)
    _tilt(parts, (HX, HY + 0.12, Z0 + 0.075), -0.18)

    # --- Fenêtres de bureau et appliques ------------------------------------------
    windows("front", F, 1.45, 2.35, 1.15, 1.85, 1, 1, 0.6, 0.6, lit=1.0, seed=3)
    windows("left", L, F + 0.4, B - 0.4, 1.45, 2.05, 4, 1, 0.52, 0.42, lit=0.75, seed=11, glass="#2a2f5e")
    for x in (-1.55, 1.55):
        box(f"lamp_arm_{x}", (0.03, 0.22, 0.03), (x, F - 0.12, 1.98), trim, 0)
        box(f"lamp_plate_{x}", (0.1, 0.02, 0.14), (x, F - 0.035, 1.98), trim, 0.004)
        cyl(f"lamp_shade_{x}", 0.1, 0.09, (x, F - 0.24, 1.94), trim, "z", 16, radius2=0.03)
        blob(f"lamp_bulb_{x}", 0.04, (x, F - 0.24, 1.885), bulb)
        point_light((x, F - 0.26, 1.84), 6)

    # La lumière de l'entrepôt déborde sur le quai
    area_light((0, Y + 0.1, top - 0.12), 3.8, 2.6, 110, "#ffd0a0")
    point_light((0, IF + 0.3, FZ + 1.0), 28, "#ffc890", 0.3)
    bake_export("depot", out, atlas)
