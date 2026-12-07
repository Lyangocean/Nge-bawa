"""Stage 7B static deformation test poses (definitions only; no bpy). Not animation clips.

Every operation is a rotation expressed in the REST-POSE frame of the armature (Blender: +X = his left,
-Y = his front, +Z = up) and carried by the bone's parent, so a knee bend stays a knee bend when the thigh
is raised. Operations on one bone compose in the order listed.

    ("rot",   bone, axis_xyz, deg)      rotate about a rest-frame axis. Signs: +Z turns to his left,
                                        +X bends the spine/head forward, +Y tilts the top to his left.
    ("swing", bone, toward_xyz, deg)    swing the bone's current direction toward a rest-frame direction.
    ("aim",   bone, target_xyz)         shortest-arc rotation from the bone's current direction to target.
    ("curl",  bone, deg)                rotate about the bone's own rest X axis (fingers: + curls, thumb: - curls).
    ("spread", bone, away_from_bone, deg)  swing a finger away from a neighbouring finger's root.

Bones with ".S" are expanded for the side given; mirror() swaps L/R and reflects every direction in X.
"""
import math

FRONT, BACK, UP, DOWN = (0.0, -1.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (0.0, 0.0, -1.0)
FINGERS = ("f_index", "f_middle", "f_ring", "f_pinky")


def _n(v):
    m = math.sqrt(sum(c * c for c in v))
    return tuple(c / m for c in v)


def side(ops, s):
    """expand '.S' bones for side s ('L' or 'R'); direction x is flipped for R (left-side definitions)."""
    out = []
    for op in ops:
        op = list(op)
        if isinstance(op[1], str) and op[1].endswith(".S"):
            op[1] = op[1][:-2] + "." + s
            if op[0] in ("swing", "aim") and s == "R":
                op[2] = (-op[2][0], op[2][1], op[2][2])
            if op[0] == "rot" and s == "R":   # mirrored rotation: axis (x, -y, -z)
                op[2] = (op[2][0], -op[2][1], -op[2][2])
            if op[0] == "spread":
                op[2] = op[2][:-2] + "." + s
        out.append(tuple(op))
    return out


def both(ops):
    return side(ops, "L") + side(ops, "R")


def mirror(ops):
    """the whole pose reflected left <-> right."""
    sw = {".L": ".R", ".R": ".L"}
    out = []
    for op in ops:
        op = list(op)
        b = op[1]
        if b[-2:] in sw:
            op[1] = b[:-2] + sw[b[-2:]]
        if op[0] in ("swing", "aim"):
            op[2] = (-op[2][0], op[2][1], op[2][2])
        if op[0] == "rot":
            op[2] = (op[2][0], -op[2][1], -op[2][2])
        if op[0] == "spread" and op[2][-2:] in sw:
            op[2] = op[2][:-2] + sw[op[2][-2:]]
        out.append(tuple(op))
    return out


# ---- building blocks (left-side definitions) ------------------------------------------------------
def relaxed_arm(out_deg=18.0, fwd_deg=6.0, elbow=12.0):
    """the A-pose arm (49 deg from vertical) brought down to a relaxed standing arm."""
    o, f = math.radians(out_deg), math.radians(fwd_deg)
    d = _n((math.sin(o), -math.sin(f), -math.cos(o) * math.cos(f)))
    return [("aim", "upper_arm.S", d), ("swing", "forearm.S", FRONT, elbow)]


def hand_curl(c1, c2, c3, t1=None, t2=None, t3=None):
    ops = []
    for f in FINGERS:
        ops += [("curl", f"{f}.01.S", c1), ("curl", f"{f}.02.S", c2), ("curl", f"{f}.03.S", c3)]
    t1 = c1 * 0.5 if t1 is None else t1
    t2 = c2 * 0.5 if t2 is None else t2
    t3 = c3 * 0.5 if t3 is None else t3
    ops += [("curl", "thumb.01.S", -t1), ("curl", "thumb.02.S", -t2), ("curl", "thumb.03.S", -t3)]
    return ops


RELAXED_HANDS = both(hand_curl(8, 14, 10, 6, 8, 8))
RELAXED = both(relaxed_arm()) + RELAXED_HANDS


def head_turn(yaw=0.0, tilt=0.0, nod=0.0, neck_share=0.4):
    ops = []
    for b, k in (("neck", neck_share), ("head", 1.0 - neck_share)):
        if yaw:
            ops.append(("rot", b, UP, yaw * k))
        if nod:
            ops.append(("rot", b, (1.0, 0.0, 0.0), nod * k))
        if tilt:
            ops.append(("rot", b, (0.0, 1.0, 0.0), tilt * k))
    return ops


def leg(s, thigh=0.0, knee=0.0, foot=0.0, toe=0.0, thigh_out=0.0):
    """thigh: + forward flexion, - extension; knee: flexion; foot: + toes up; toe: + toes bend up."""
    b = lambda n: f"{n}.{s}"  # noqa: E731
    lat = (1.0, 0.0, 0.0) if s == "L" else (-1.0, 0.0, 0.0)
    ops = []
    if thigh:
        ops.append(("swing", b("thigh"), FRONT if thigh > 0 else BACK, abs(thigh)))
    if thigh_out:
        ops.append(("swing", b("thigh"), lat, thigh_out))
    if knee:
        ops.append(("swing", b("shin"), BACK, knee))
    if foot:
        ops.append(("swing", b("foot"), UP if foot > 0 else DOWN, abs(foot)))
    if toe:
        ops.append(("swing", b("toe"), UP if toe > 0 else DOWN, abs(toe)))
    return ops


def arm(s, fwd=0.0, elbow=None, out_deg=18.0):
    """relaxed arm, then swung forward (+) or back (-) by fwd degrees; elbow flexion in degrees."""
    ops = side(relaxed_arm(out_deg=out_deg, elbow=12.0 if elbow is None else elbow), s)
    if fwd:
        ops.append(("swing", f"upper_arm.{s}", FRONT if fwd > 0 else BACK, abs(fwd)))
    return ops


def aim_arm(d, clav=0.0, elbow=10.0):
    """left-side definition (use with both() or side()): aim the upper arm along d."""
    ops = [("aim", "upper_arm.S", _n(d))]
    if clav:
        ops.insert(0, ("swing", "shoulder.S", UP, clav))
    if elbow:
        ops.append(("swing", "forearm.S", FRONT, elbow))
    return ops


def crouch(thigh, knee, lean=0.0):
    """both legs; the ankle takes knee - thigh so the soles stay level (the shin leans forward by that much)."""
    ops = [("rot", "hips", (1.0, 0.0, 0.0), lean)] if lean else []
    for s in "LR":
        ops += leg(s, thigh=thigh - lean, knee=knee, foot=knee - thigh)
    return ops


# ---- the test poses ---------------------------------------------------------------------------------
WALK_CONTACT = (leg("L", thigh=25, knee=5, foot=12) + leg("R", thigh=-18, knee=18, foot=-12, toe=20)
                + arm("L", fwd=-18, elbow=14) + arm("R", fwd=20, elbow=22) + RELAXED_HANDS
                + [("rot", "hips", UP, -5.0), ("rot", "chest", UP, 7.0), ("rot", "spine", (1.0, 0, 0), 3.0)])
WALK_PASSING = (leg("L", thigh=2, knee=4) + leg("R", thigh=22, knee=48, foot=8)
                + arm("L", fwd=4, elbow=14) + arm("R", fwd=-4, elbow=14) + RELAXED_HANDS)

POSES = [
    # ---------------- low-stress ----------------
    dict(id="L01", name="Neutral rest (the 7A bind pose)", tier="low", ops=[], focus=["shoulder.L", "neck"], legs=True),
    dict(id="L02", name="Relaxed standing (arms 18 deg from vertical, hands relaxed)", tier="low", ops=RELAXED,
         focus=["shoulder.L", "elbow.L", "hand.L"], legs=True),
    dict(id="L03", name="Idle weight shift (hips tilt 4 deg, right knee 14 deg)", tier="low",
         ops=RELAXED + [("rot", "hips", (0, 1.0, 0), -4.0), ("rot", "spine", (0, 1.0, 0), 2.5), ("rot", "chest", (0, 1.0, 0), 2.0),
                        ("rot", "thigh.L", (0, 1.0, 0), 4.0)] + leg("R", thigh=8, knee=14, foot=6)
         + [("rot", "thigh.R", (0, 1.0, 0), 4.0)] + head_turn(tilt=3),
         focus=["hip.L", "knee.R"], legs=True),
    dict(id="L04a", name="Head turn 35 deg to his left", tier="low", ops=RELAXED + head_turn(yaw=35), focus=["neck"], legs=False),
    dict(id="L04b", name="Head tilt 15 deg to his left", tier="low", ops=RELAXED + head_turn(tilt=15), focus=["neck"], legs=False),
    dict(id="L04c", name="Head nod down 20 deg", tier="low", ops=RELAXED + head_turn(nod=20), focus=["neck"], legs=False),
    dict(id="L04d", name="Head look up 20 deg", tier="low", ops=RELAXED + head_turn(nod=-20), focus=["neck"], legs=False),
    dict(id="L05", name="Natural arm swing (left 25 fwd, right 20 back)", tier="low",
         ops=arm("L", fwd=25, elbow=20) + arm("R", fwd=-20, elbow=10) + RELAXED_HANDS,
         focus=["shoulder.L", "shoulder.R", "elbow.L"], legs=False),
    dict(id="L06", name="Walk: contact (left foot forward)", tier="low", ops=WALK_CONTACT,
         focus=["knee.L", "knee.R", "hip.L", "ankle.R"], legs=True),
    dict(id="L07", name="Walk: passing (right leg swinging)", tier="low", ops=WALK_PASSING,
         focus=["knee.R", "hip.R"], legs=True),
    dict(id="L08", name="Walk: opposite contact (right foot forward)", tier="low", ops=mirror(WALK_CONTACT),
         focus=["knee.R", "knee.L", "ankle.L"], legs=True),
    dict(id="L09", name="Moderate flexion: elbows 60, left knee 60 (thigh 30)", tier="low",
         ops=arm("L", elbow=60) + arm("R", elbow=60) + RELAXED_HANDS + leg("L", thigh=30, knee=60, foot=-5),
         focus=["elbow.L", "knee.L"], legs=True),
    dict(id="L10", name="Hand open (fingers spread, extended)", tier="low",
         ops=RELAXED + both([("curl", f"{f}.0{k}.S", -8.0) for f in FINGERS for k in (1, 2, 3)]
                            + [("spread", "f_index.01.S", "f_middle.01.S", 10.0), ("spread", "f_ring.01.S", "f_middle.01.S", 8.0),
                               ("spread", "f_pinky.01.S", "f_ring.01.S", 14.0), ("spread", "thumb.01.S", "f_index.01.S", 15.0),
                               ("curl", "thumb.02.S", 5.0), ("curl", "thumb.03.S", 5.0)]),
         focus=["hand.L"], legs=False),
    dict(id="L11", name="Hand grip (parasol handle)", tier="low",
         ops=both(relaxed_arm(elbow=30)) + both(hand_curl(55, 70, 45, 20, 30, 25)), focus=["hand.L"], legs=False),
    # ---------------- higher-stress (only after the low-stress review) ----------------
    dict(id="H01", name="Wide walking stride (left 38 fwd, right 28 back)", tier="high",
         ops=leg("L", thigh=38, knee=8, foot=15) + leg("R", thigh=-28, knee=25, foot=-15, toe=30)
         + arm("L", fwd=-28, elbow=18) + arm("R", fwd=32, elbow=30) + RELAXED_HANDS
         + [("rot", "hips", UP, -8.0), ("rot", "chest", UP, 10.0)], focus=["knee.L", "hip.L", "knee.R"], legs=True),
    dict(id="H02", name="Run: stride (front thigh 50 / knee 70, back thigh -30 / knee 45)", tier="high",
         ops=leg("L", thigh=50, knee=70, foot=5) + leg("R", thigh=-30, knee=45, foot=-25, toe=25)
         + arm("L", fwd=-35, elbow=90) + arm("R", fwd=45, elbow=90) + both(hand_curl(40, 55, 35))
         + [("rot", "spine", (1.0, 0, 0), 6.0), ("rot", "chest", (1.0, 0, 0), 6.0), ("rot", "hips", UP, -8.0), ("rot", "chest", UP, 12.0)],
         focus=["knee.L", "hip.L", "elbow.L", "shoulder.R"], legs=True, ground=False),
    dict(id="H03", name="Raised knee (thigh 80, knee 100)", tier="high",
         ops=leg("L", thigh=80, knee=100, foot=-10) + arm("L", fwd=-25, elbow=80) + arm("R", fwd=35, elbow=80)
         + both(hand_curl(40, 55, 35)), focus=["knee.L", "hip.L"], legs=True),
    dict(id="H04", name="Moderate crouch (thighs 60, knees 90)", tier="high",
         ops=crouch(60, 90, lean=15) + both(aim_arm((0.35, -0.55, -0.75), elbow=20)) + RELAXED_HANDS,
         focus=["knee.L", "hip.L"], legs=True),
    dict(id="H05", name="Deep crouch (thighs 100, knees 130)", tier="high",
         ops=crouch(100, 130, lean=25) + both(aim_arm((0.3, -0.75, -0.6), elbow=20)) + RELAXED_HANDS,
         focus=["knee.L", "hip.L", "ankle.L"], legs=True),
    dict(id="H06", name="Arms raised forward to horizontal", tier="high",
         ops=both(aim_arm((0.25, -1.0, 0.0), clav=5, elbow=5)) + RELAXED_HANDS, focus=["shoulder.L", "elbow.L"], legs=False),
    dict(id="H07", name="Arms raised sideways to horizontal", tier="high",
         ops=both(aim_arm((1.0, -0.05, 0.0), clav=6, elbow=5)) + RELAXED_HANDS, focus=["shoulder.L", "neck"], legs=False),
    dict(id="H08", name="Arms raised overhead (about 150 deg)", tier="high",
         ops=both(aim_arm((0.45, -0.25, 0.86), clav=18, elbow=8)) + RELAXED_HANDS, focus=["shoulder.L", "neck"], legs=False),
    dict(id="H09", name="Elbows 90, left knee 90 (thigh 90)", tier="high",
         ops=arm("L", elbow=90) + arm("R", elbow=90) + RELAXED_HANDS + leg("L", thigh=90, knee=90, foot=-5),
         focus=["elbow.L", "knee.L", "hip.L"], legs=True),
    dict(id="H10", name="Elbows 120, left knee 120 (thigh 90)", tier="high",
         ops=arm("L", elbow=120) + arm("R", elbow=120) + RELAXED_HANDS + leg("L", thigh=90, knee=120, foot=-5),
         focus=["elbow.L", "knee.L", "hip.L"], legs=True),
    dict(id="H11", name="Torso twist (hips 25 left, spine and chest -12.5 each, feet kept)", tier="high",
         ops=RELAXED + [("rot", "hips", UP, 25.0), ("rot", "spine", UP, -12.5), ("rot", "chest", UP, -12.5),
                        ("rot", "thigh.L", UP, -25.0), ("rot", "thigh.R", UP, -25.0)], focus=["hip.L", "shoulder.L"], legs=True),
    dict(id="H12", name="Side bend 20 to his left (spine 10, chest 10)", tier="high",
         ops=RELAXED + [("rot", "spine", (0, 1.0, 0), 10.0), ("rot", "chest", (0, 1.0, 0), 10.0)], focus=["shoulder.L", "hip.L"], legs=True),
    dict(id="H13", name="Jump anticipation (crouch, arms back)", tier="high",
         ops=crouch(55, 80, lean=20) + both(aim_arm((0.25, 0.75, -0.6), elbow=20)) + both(hand_curl(20, 30, 20)),
         focus=["knee.L", "shoulder.L", "hip.L"], legs=True),
    dict(id="H14", name="Jump landing (knees 90, arms forward and out)", tier="high",
         ops=crouch(65, 90, lean=18) + both(aim_arm((0.75, -0.6, 0.1), clav=5, elbow=25)) + both(hand_curl(10, 15, 10)),
         focus=["knee.L", "shoulder.L", "hip.L"], legs=True),
    dict(id="H15", name="Tucked in the air (thighs 95, knees 110)", tier="high",
         ops=leg("L", thigh=95, knee=110, foot=-20) + leg("R", thigh=95, knee=110, foot=-20)
         + both(aim_arm((0.5, -0.6, -0.3), elbow=40)) + both(hand_curl(30, 40, 30)), focus=["knee.L", "hip.L"], legs=True, ground=False),
    dict(id="H16", name="Head down 35 and tilted 25 (collar)", tier="high",
         ops=RELAXED + head_turn(nod=35, tilt=25, yaw=20), focus=["neck"], legs=False),
    dict(id="H17", name="Hand fist (full curl)", tier="high",
         ops=both(relaxed_arm(elbow=30)) + both(hand_curl(85, 100, 70, 30, 45, 40)), focus=["hand.L"], legs=False),
]
for p in POSES:
    p.setdefault("ground", True)

# ---- analysis sweeps (tier "sweep"): measurement only, never stored in the test file ------------------
for _deg in (14, 18, 22, 26, 30, 34):
    POSES.append(dict(id=f"S_arm{_deg}", name=f"Sweep: relaxed arms {_deg} deg from vertical", tier="sweep",
                      ops=both(relaxed_arm(out_deg=_deg)) + RELAXED_HANDS, focus=[], legs=False, ground=True))
for _deg in (5, 10, 15, 20, 25, 30):
    POSES.append(dict(id=f"S_fwd{_deg}", name=f"Sweep: left thigh {_deg} forward, knee 5", tier="sweep",
                      ops=leg("L", thigh=_deg, knee=5), focus=[], legs=True, ground=True))
    POSES.append(dict(id=f"S_back{_deg}", name=f"Sweep: left thigh {_deg} back, knee 15", tier="sweep",
                      ops=leg("L", thigh=-_deg, knee=15), focus=[], legs=True, ground=True))

# ---- Stage 7B-F1 intermediate sweeps (tier "f1sweep", measurement only; arms stay in the rest A-pose) --------
# left-leg keys of the test walk (thigh, knee, foot, toe): contact front (L06), support (L07), back (L08), swing (L07 right)
_WALK_KEYS = [(0.0, (25.0, 5.0, 12.0, 0.0)), (0.25, (2.0, 4.0, 0.0, 0.0)), (0.5, (-18.0, 18.0, -12.0, 20.0)),
              (0.75, (22.0, 48.0, 8.0, 0.0)), (1.0, (25.0, 5.0, 12.0, 0.0))]


def _walk_leg(ph):
    ph %= 1.0
    for (a, ka), (b, kb) in zip(_WALK_KEYS, _WALK_KEYS[1:]):
        if a <= ph <= b:
            f = (ph - a) / (b - a)
            return tuple(x + (y - x) * f for x, y in zip(ka, kb))


for _k in range(8):
    _ph = _k / 8
    _l, _r = _walk_leg(_ph), _walk_leg(_ph + 0.5)
    POSES.append(dict(id=f"W{_k}", name=f"F1 sweep: walk phase {_ph:.3f} (legs only)", tier="f1sweep",
                      ops=leg("L", *_l) + leg("R", *_r), focus=[], legs=True, ground=True))
for _t, _kn in ((30, 0), (30, 15), (30, 30), (30, 45), (30, 60), (15, 30), (15, 45)):
    POSES.append(dict(id=f"K{_t}_{_kn}", name=f"F1 sweep: left thigh {_t}, knee {_kn}", tier="f1sweep",
                      ops=leg("L", thigh=_t, knee=_kn, foot=-5), focus=[], legs=True, ground=True))
POSES.append(dict(id="S_fwd35", name="F1 sweep: left thigh 35 forward, knee 5", tier="f1sweep",
                  ops=leg("L", thigh=35, knee=5), focus=[], legs=True, ground=True))
for _p in POSES:
    _p.setdefault("ground", True)
