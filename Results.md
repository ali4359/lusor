# Google Maps on Android: choose a stop along a route (local draft)

**Android Emulator, not a real phone.** sdk_gphone64_arm64, 1080x2400, Android 15 (API 35), Google Maps 26.41.03.993332563, English, signed out, location denied. phone-cli 0.7.7. Run on 2027-01-01. AI-assisted. Navigation was never started.

| Task | Before, round 1 | Before, round 2 | After, round 1 | After, round 2 |
|---|---|---|---|---|
| 1. First gas station along the route rated 4.0 or more, with added minutes | Pass, 14 / 11.4 s | not run | Pass, 14 / 10.4 s | not run |
| 2. Gas station plus coffee near the start, in driving order | Fail, 33 / 24.7 s | Fail, 34 / 26.2 s | Pass, 33 / 25.1 s | Pass, 32 / 35.8 s |
| 3. Named stop added by hand, destination kept | Fail, 20 / 18.3 s | Fail, 21 / 18.5 s | Pass, 21 / 17.0 s | Pass, 22 / 19.0 s |

Cells show commands / seconds of CLI time. In task 2 the trip ended at 80 minutes before and 66 after.

## What the comparison is

Both sides are the same script, evaluate.py. The only difference is where the drag ends. "Before" ends on the target handle, as the published android-directions.md says. "After" ends a third of a row past it. An agent working live might notice the failure and try again; the script does not. Task 1 has no drag, so both sides do the same thing. The gas station's position in the list was chosen by reading a screenshot during exploration and is fixed in the script. Times are not evidence of a speedup.

## Drag check

drag-results.txt: nine swipes, alternating. Ending on the handle's centre changed nothing in 5 of 5. Ending 20 or 50 px past it reordered the stops in 4 of 4. Rows are 126 px high. phone-cli reported ok each time. This looks like how Maps decides a drop, not a phone-cli defect. Not checked on a real phone or another Maps version.

## Other findings

- Result cards expose only their buttons in the tree. Names, ratings and hours need a screenshot.
- The "Add stop" label matches every card. phone-cli correctly refuses it as ambiguous without an index.
- One hybrid read of the results list took 29.8 s on a busy Mac. A plain snapshot with a screenshot took about 0.5 s.

## Files

- skills/google-maps: one new reference, one link line in SKILL.md, and one corrected step in android-directions.md.
- before.log and after.log: every command with its time and exit code, both rounds. runs.txt: outcomes.
- Screenshots are from round 2, except task 1, which is from round 1.
- An earlier "before" run was thrown away because of a bug in the script (wrong field name for button positions).

To rerun: PHONE_CLI=<path> DEVICE=emulator-5554 python3 evaluate.py before out.log. Live places and traffic can change the results.
