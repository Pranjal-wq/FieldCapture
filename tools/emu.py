"""Tiny adb driver used to script the emulator demo (finds views by text via uiautomator, so taps survive layout shifts)."""
import re, subprocess, time
ADB = r"C:\Users\pipes\AppData\Local\Android\Sdk\platform-tools\adb.exe"
def sh(*a, out=False):
    r = subprocess.run([ADB, *a], capture_output=True)
    return r.stdout if out else None
def nodes():
    sh("shell", "uiautomator", "dump", "/sdcard/u.xml")
    x = sh("exec-out", "cat", "/sdcard/u.xml", out=True).decode("utf8", "ignore")
    res = []
    for m in re.finditer(r"<node [^>]*>", x):
        n = m.group(0); g = lambda k: (re.search(r'(?<![\w-])' + k + r'="([^"]*)"', n) or [0, ""])[1]
        b = list(map(int, re.findall(r"\d+", g("bounds")))) or [0, 0, 0, 0]
        res.append((g("text"), g("content-desc"), b))
    return res
def find(sub):
    for t, d, b in nodes():
        if sub.lower() in (t + " " + d).lower(): return b
def tap_xy(x, y): sh("shell", "input", "tap", str(x), str(y))
def tap(sub, wait=1.5, tries=3):
    for _ in range(tries):
        b = find(sub)
        if b: tap_xy((b[0] + b[2]) // 2, (b[1] + b[3]) // 2); time.sleep(wait); return True
        time.sleep(1)
    print("NOT FOUND", sub); return False
def say(cmd, wait=12):
    """Type a command into the debug field and press Enter."""
    b = find("type a command") or find("debug")
    if b: tap_xy((b[0] + b[2]) // 2, (b[1] + b[3]) // 2); time.sleep(.8)
    sh("shell", "input", "text", cmd.replace(" ", "%s")); time.sleep(.8)
    sh("shell", "input", "keyevent", "66"); time.sleep(wait)
def shot(p): open(p, "wb").write(sh("exec-out", "screencap", "-p", out=True))
def status():
    return [t for t, d, b in nodes() if t][:6]
SLOTS = {1: (180, 1450), 2: (540, 1450), 3: (900, 1450), 4: (180, 1810), 5: (540, 1810), 6: (900, 1810), 7: (180, 2170)}
def set_image(slot):
    tap_xy(1006, 1200); time.sleep(3)
    tap("Select image", wait=3); tap_xy(*SLOTS[slot]); time.sleep(2)
    if not tap("Done", wait=2): tap_xy(907, 2201); time.sleep(2)
    for _ in range(5):
        sh("shell", "input", "swipe", "540", "400", "540", "2300", "300"); time.sleep(2)
        if not find("Disable MockDeviceKit") and not find("Photos") and not find("Pair Ray-Ban"): break
def rec(name, secs=170):
    sh("shell", "rm", "-f", f"/sdcard/{name}.mp4")
    return subprocess.Popen([ADB, "shell", "screenrecord", "--time-limit", str(secs), "--bit-rate", "6000000", "--size", "540x1200", f"/sdcard/{name}.mp4"])
def stop_rec(p):
    sh("shell", "pkill", "-2", "screenrecord"); time.sleep(3)
