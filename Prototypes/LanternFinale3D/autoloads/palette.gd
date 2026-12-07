extends Node
## The 60-30-10 summer palette from the style kit (docs/StyleKit/01_ART_AND_COLOR_BIBLE.md),
## extended with Myanmar schoolyard tokens, plus the shared "juicy pop" tween helpers.
## Autoloaded as `Palette`. Never hard-code these colours anywhere else.

# --- 60% warm daylight foundations -------------------------------------------------
const MEADOW_BASE := Color("95c474")
const MEADOW_SUN := Color("cbe07e")
const SAND_CREAM := Color("efe0b8")
const SKY_ZENITH := Color("6ebdf0")
const WOOD_WARM := Color("b57c4a")

# --- 30% golden-hour sunlight & haze -----------------------------------------------
const SUN_AMBER := Color("f2ae52")
const SUN_AFTERNOON := Color("ffe0ad")
const SUN_GOLDEN := Color("ffb56b")
const PEACH_HAZE := Color("ffd3a8")
const HORIZON_MIST := Color("ffe6b8")

# --- Luminous cool shadows (only ever used in shading) -----------------------------
const SHADOW_LAVENDER := Color("8e84d6")
const PERIWINKLE := Color("7b8cde")
const AMBIENT_BOUNCE := Color("9aa6e8")

# --- 10% toybox hero & reward pops --------------------------------------------------
const HERO_RED := Color("e8524a")
const SCARF_TEAL := Color("37a69d")
const SUNSHINE_YELLOW := Color("ffd646")

# --- Myanmar schoolyard extensions (same warmth, local materials) -----------------
const LATERITE := Color("c8734a")       ## red-earth track, Shun Khwet Pauk clay
const THANAKA := Color("f3dfa2")        ## cheek-paste cream
const UNIFORM_GREEN := Color("2f8a5b")  ## pahso / htamein
const BOUGAINVILLEA := Color("e86aa6")
const PARASOL_VERMILION := Color("ee5a3c")  ## Pathein paper parasol glider
const LANTERN_GLOW := Color("ffb56b")

# --- Toybox UI materials ------------------------------------------------------------
const PAPER := Color("fff9eb")
const PAPER_EDGE := Color("f1e4c4")
const INK_BROWN := Color("5a3a22")
const WOOD_DARK := Color("8a5a32")

const CAP_COLORS: Array[Color] = [HERO_RED, SCARF_TEAL, SUNSHINE_YELLOW]


## Overshoot "juicy pop" (docs: 0.8 -> 1.06 -> 1.0, TRANS_BACK + EASE_OUT).
## Works for Control (Vector2 scale) and Node3D (Vector3 scale): pass the rest scale.
static func pop(target: Node, rest_scale: Variant, from: float = 0.8, peak: float = 1.06,
		time: float = 0.34) -> Tween:
	var tw: Tween = target.create_tween()
	target.set("scale", rest_scale * from)
	tw.tween_property(target, "scale", rest_scale * peak, time * 0.6) \
		.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(target, "scale", rest_scale, time * 0.4) \
		.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	return tw


## Small random pitch so repeated sounds never feel robotic.
static func pitch_jitter() -> float:
	return randf_range(0.92, 1.08)
