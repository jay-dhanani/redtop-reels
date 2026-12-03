# Red Top lottery Reel generator (for scheduled runs)

Files in this project:
- reel/make_reel.py  - generator (Python 3 + Pillow + numpy + ffmpeg; all preinstalled in the workspace)
- reel/badge_b64.txt - the Red TOP badge (1080x1080 JPEG, base64). Decode: base64 -d badge_b64.txt > badge.jpg

Setup in a fresh run:
  mkdir -p /tmp/reel && cd /tmp/reel
  (write make_reel.py from the project doc; decode badge_b64.txt to badge.jpg)
  Put "badge":"/tmp/reel/badge.jpg" in spec.json (or save it as /tmp/reel/badge.png).

Spec format (spec.json):
{"badge":"/tmp/reel/badge.jpg","date_label":"WED • DEC 2","title":"MIDDAY RESULTS","header":"MIDDAY • DEC 2",
 "games":[
  {"name":"CASH 3","balls":["2","3","4"],"max":9,"min":0,"color":"blue"},
  {"name":"CASH 4","balls":["6","1","4","8"],"max":9,"min":0,"color":"gold"}]}

Game presets:
- Cash 3:   balls 3, max 9,  min 0, color blue
- Cash 4:   balls 4, max 9,  min 0, color gold
- Fantasy 5: balls 5, max 42, min 1, color blue
- Mega Millions: 6 balls (5 + Mega Ball last), max 70, min 1, bonus true, bonus_max 25, color blue
- Powerball: 6 balls (5 + Powerball last), max 69, min 1, bonus true, bonus_max 26, color blue
Numbers are strings; two-digit numbers are fine (no zero padding needed, e.g. "7" or "07" both ok).

Run:  python3 -I /tmp/reel/make_reel.py spec.json out.mp4      (about 20-40 seconds)
Output: 1080x1920 H.264+AAC Reel, 10-14 seconds. Optional: add --preview 5.0,9.0 to dump PNG frames instead.
