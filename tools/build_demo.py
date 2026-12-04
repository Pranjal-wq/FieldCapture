import json, subprocess
ev = {}
ev.update(json.load(open("C:/tmp/ev_all.json"))); ev["d3"] = json.load(open("C:/tmp/ev_d3.json"))["d3"]; ev["d4"] = json.load(open("C:/tmp/ev_d4.json"))["d4"]
SP = 1.6
cap = {
 "d1": {"Start session": "Start session (Meta DAT, Mock Device Kit)", "START WALK": "START WALK - hands-free walk",
  "capture nameplate (good Lenovo plate)": "capture nameplate - saved, queued", "switch to dark photo": "Mock glasses now give a dark photo",
  "capture nameplate (dark)": "FAILURE caught: Too dark, not saved", "switch to sharp photo": "Light on - sharp photo",
  "capture nameplate (retake)": "RECOVERY: retake passes, saved"},
 "d2": {"switch to floor photo": "Next: kitchen floor", "capture damage kitchen floor": "capture damage kitchen floor - saved", "note": "note - voice note saved"},
 "d3": {"Start session": "New walk: offline queue test", "START WALK": "START WALK", "kill backend": "Backend killed - phone offline", "capture nameplate offline": "capture nameplate - queued (offline ok)",
  "restart backend": "Backend restarted", "upload now": "Upload now - 1st retry fails (stale link)", "PAUSE": "PAUSE - notes still work", "RESUME": "RESUME", "END WALK": "END WALK - session stopped"},
 "d4": {"upload now (2nd try)": "Upload now again - queue 0, nothing lost"}}
FONT = "C\:/Windows/Fonts/arial.ttf"
def esc(t): return t.replace("'", "").replace(":", "\:").replace("%", "\%")
def card(name, lines, secs):
    f = f"C:/tmp/{name}.mp4"
    vf = ",".join(f"drawtext=fontfile='{FONT}':text='{esc(l)}':fontcolor=white:fontsize={30 if i == 0 else 22}:x=(w-text_w)/2:y={380+i*64}" for i, l in enumerate(lines))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x101418:s=540x1200:d={secs}:r=30", "-vf", vf, "-pix_fmt", "yuv420p", f], check=True); return f
segs = [card("c_in", ["FieldCapture demo", "Hands-free field capture, Meta DAT", "Emulator + Mock Device Kit, own photos", "Commands typed - emulator has no mic"], 5)]
for k in ["d1", "d2", "d3", "d4"]:
    evs = ev[k]["events"]; texts = []
    for i in range(0, len(evs), 2):
        a, b, lab = evs[i][0], evs[i+1][0], evs[i][1]
        if lab in cap[k]: texts.append((a/SP, (b+2)/SP, cap[k][lab]))
    vf = f"setpts=PTS/{SP}," + ",".join(f"drawtext=fontfile='{FONT}':text='{esc(t)}':fontcolor=white:fontsize=22:box=1:boxcolor=0x000000@0.75:boxborderw=12:x=(w-text_w)/2:y=h-150:enable='between(t,{a:.2f},{b:.2f})'" for a, b, t in texts) + ",fps=30,format=yuv420p"
    out = f"C:/tmp/{k}_cap.mp4"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"C:/tmp/{k}.mp4", "-vf", vf, "-an", out], check=True); segs.append(out)
segs.append(card("c_out", ["Honest limits", "Reconnect not tested on real glasses", "Glasses mic and voice error not measured", "40-photo eval, serial 14 to 43 percent (noisy)", "Samples: samples/  Report: eval/REPORT.md"], 7))
open("C:/tmp/list.txt", "w").write("".join(f"file '{s}'\n" for s in segs))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "C:/tmp/list.txt", "-c:v", "libx264", "-crf", "26", "-pix_fmt", "yuv420p", "demo/FieldCapture_demo_silent.mp4"], check=True)
