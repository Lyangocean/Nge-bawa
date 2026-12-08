# Nge Bawa: School Day Story Review 05

Local Windows Godot prototype, separate from the main Game and other story chapters. It uses the temporary player character. This is not a standalone export.

Use the same Godot build as the recorded validation (4.7.2 stable). Import the project once in Godot, then run **Play Nge Bawa - Story Review.cmd** (Godot console executable on PATH). At home press E, follow the school-day prompts, and choose what to do for your friend at the morning greeting. At home the evening memory reflects that choice. Settings switches between English and Burmese. The launcher keeps its saves in this prototype's ignored StoryReviewSave folder.

From this project directory, with Godot closed, run the reusable QA on Windows PowerShell 7:

    .\tests\Invoke-Review05QA.ps1 -Mode Render
    .\tests\Invoke-Review05QA.ps1 -Mode Regression -BaselineScript res://tests/daily_school_life.gd -BaselinePassLine DAILY_SCHOOL_LIFE=PASS -BaselineUserArgs @('--school-blockout','--daily-sandbox','--compact-walking-hud')

The source candidate passed the original two-day flow, both story branches, save/reload and legacy-save compatibility. Both rendered routes passed with English/Burmese checks at 640 x 360, Settings open and closed. This Git snapshot leaves the existing Game project untouched. Test saves, captures, cache and unfinished art are not distributed. The Noto Sans Myanmar font notice is in assets/fonts/OFL.txt.
