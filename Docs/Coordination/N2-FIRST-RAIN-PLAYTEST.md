# First Rain · N2 playtest

## Scope

A new transfer student crosses the rainy school veranda and talks to a classmate, who invites them to practice Gaw Li under the banyan. Three settled shots lead to outcome feedback and a warm chapter line. Restart repeats the drill in place. The standalone greybox keeps N1's map, walk bounds, classmate hit area, and talk radius. The setting remains a Myanmar school in 2005–2015. Dialogue is draft. The June practice uses the banyan as a location. The supplied outline places *Turf War Under the Banyan Tree* in August/September.

## Controls

- Walk with the arrows or click/tap the ground. Talk within range with Enter or by clicking/tapping the classmate.
- Press on the marble, pull back opposite the intended shot, and release. The line shows direction and power. Pull farther for more power.
- Left/right rotate aim. Up/down adjust power. Enter fires once per press. The line and power readout update as you adjust.
- R or the on-screen Restart control resets the drill, including during a shot.

## Verified and placeholder rules

The supplied project design describes Gaw Li (ဂေါ်လီ) and names Kyin Htoe (ကျင်းထိုး, hole-in-ground) and See Pauk (စည်းချ / စည်းပစ်, chalk circle knockout). It specifies drag-back input and knuckle angle for the adaptation. This build uses a labelled practice drill with one fixed target, three attempts, and one point per hit. Target radius, straight-line travel, power, and scoring are prototype choices. The supplied extracts give no detailed match procedure. The documented white-and-green uniform applies to the school setting. N1's greybox markers stand in for characters.

## Open cultural decisions

Confirm the locally used variant and terminology, setup, shooting stance and knuckle technique, turn order, scoring, and how classmates would teach a beginner in this school and period. Review the use of the banyan in June against the later chapter and tune the drill after that review.

## Remaining Chapter 1 queue

1. Phone playtest for touch aim, release, restart, and legibility.
2. Integrate the production schoolyard via the agreed hero idle/walk handoff.
3. Review Gaw Li rules with the team and tune practice pacing.
4. Draft the next short story beat. The monsoon paper boats are an existing Chapter 1 thread.

## Verification

The supplied extracts were used for the design check. Godot 4.7.2 on Windows reported FIRST_RAIN_N2_TEST=PASS and exited cleanly. Initial import and normal headless scene smoke test also passed. Automated coverage includes walk/talk gating, hit/miss, shot gating, exactly three settled shots, and restart. Physical touch and visual readability are not yet verified. Run the standalone project with `godot --headless --path . -- --self-test` to get the status token and exit code.