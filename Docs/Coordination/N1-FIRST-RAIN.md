# First Rain · Stage N1

**Premise.** On a rainy June morning in 2005–2015 Myanmar, a transfer student aged about 10–12 finds their first foothold at a new school when a classmate invites them to play Gaw Li under the banyan.

## Documented choices

The setting is 2005–2015 Myanmar. Gaw Li (ဂေါ်လီ) under the banyan is Chapter 1’s first featured mini-game. The documented production direction pairs a stylized 3D schoolyard and rigged characters with illustrated 2D storyboard panels and Myanmar and English UI. The N1 greybox uses an overhead map and markers to test the opening independently of production art. The five beats below come from the draft storyboard. The veranda staging, dialogue, controls, and settings are N1 proposals for Thant’s review.

## Five draft story beats

1. **June — First Rain.** A transfer student arrives in a crisp green longyi, gets through morning assembly, and starts making friends around the Mone Zay Tan snacks. An invitation to Gaw Li brings them out into the damp courtyard. Paper boats round out the chapter.
2. **August/September — Banyan rivals.** Older classmates claim the shade and take a friend’s heirloom wooden top. The school caretaker introduces the children to Shun Khwet Pauk and Gyin as the rivalry develops.
3. **October — School escape and lantern night.** After the final bell, the children sneak back for their confiscated toys and catch their strict teacher repairing torn notebooks. A teacher tribute and lantern walk close the chapter.
4. **December/January — Five Houses Sports Day.** The student joins a school house and plays Htote See Toe and Baw Pyit / Kyar Lu Pyit with classmates.
5. **February–April — Final bell and Thingyan promise.** Exams give way to signed Bala Sa-oke notebooks, Shwe Sun Nyo at dusk, and a Thingyan farewell. The draft closes with Golden Summer Free-Play for missed schoolyard activities.

## Playable opening proposal

Start under the veranda roof with the courtyard already wet. Show the classmate at the veranda’s edge and the banyan across the yard in the same view. The first instruction asks the player to go to the classmate. On a phone, tap the ground beside the classmate to walk there, then tap the classmate to talk. With a keyboard, walk with the arrow keys and press Enter within range. An early tap or Enter press gives proximity feedback and leaves the invitation available. A valid interaction accepts the invitation once and ends the scene with “Gaw Li is next, under the banyan.” Stop player movement at that point. Relaunching restores the opening for another pass. The greybox ends before the children reach the tree and contains no marble play.

The classmate is already testing how far a shoe can reach past the dry edge of the veranda. Keep the mischief small enough to belong to the first morning at a new school. Optional English draft lines, with no named characters or canon dialogue implied:

- Classmate — “Come play Gaw Li under the banyan. The ground’s still dry there.”
- Transfer student — “Wait. Let me get around this puddle.”

The greybox uses English prompts and visual rain. Review original-language copy with Myanmar speakers, school routines with people familiar with the chosen school context and era, and rain audio for the sound of rain on a veranda roof and its effect on dialogue clarity before production use.

## Proposed mobile gameplay and settings

- Start with a landscape 640 × 360 logical viewport, proportional stretch, and single-tap movement. The classmate has a 52 × 52 logical-pixel hit area and a 64-pixel talk radius. A new ground tap replaces the previous destination. Use a text prompt and a visible outline to signal talk range. No interaction countdown.
- For the later mobile slice, propose manual dialogue advance, system language where supported with English fallback, and a Myanmar/English selector once both copies are reviewed. Propose captions on, rain ambience on with its own level control, and a reduced-motion option that substitutes static wet-ground cues for rain motion or camera effects. The greybox needs no settings menu, audio, or animated weather.
- Defer marble rules and gameplay, paper boats, and later chapter mechanics. Keep the slice offline and asset-free. The hero handoff only needs **idle** when stationary and **walk** when moving. Clap, wave, and other gestures are optional. Preserve movement, proximity, and completion state when swapping the marker for the Stage 6B hero. Production camera, character work, rigs, shaders, and saves are outside N1.

## Playtest and integration criteria

1. **First-time phone playtest.** Without coaching, the player identifies a rainy school arrival, reaches the classmate, accepts the invitation, and can say that Gaw Li under the banyan comes next.
2. **Headless regression check.** From the mini-project directory run `godot --headless --path . -- --self-test`. Verify `FIRST_RAIN_TEST=PASS` and exit code 0. The check covers initial state, refusal outside range, acceptance within range, and a repeated call preserving completion. Verified on Windows with Godot 4.7.2: all four checks passed with exit code 0, and the normal scene started headlessly without errors. Physical phone controls and final hero integration have not been tested.
3. **Hero handoff smoke check.** On mobile, confirm that swapping in the Stage 6B hero preserves the spawn, talk distance, touch target, and completion behavior. Verify idle at spawn and completion and walk during movement. The opening must be playable without an optional gesture or any prototype asset dependency.