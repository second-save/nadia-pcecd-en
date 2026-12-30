"""capture.py: emulator runs for the release media, 8 at a time: work/cap/NAME, a picture every 2nd frame, script.txt and sound.txt.

usage: python3 -X utf8 tools/capture.py [NAME ...]"""
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def scene(at, frames, every=0, **more):
    mash = dict(TM2_MASH="i:600-90000:%d" % every) if every else {}
    return dict(WARP=at, TM2_FRAMES=frames, **mash, **more)


CLIPS = {
    "opening": scene("0:83B2", 7900), "title": dict(TM2_FRAMES=4400, TM2_KEYS="700-706:run;2500-2506:run"),
    "quiz": scene("1:8008", 760), "ch10": scene("10:8024", 5000, 170), "ruins": scene("11:8024", 1700, 170),
    "physis": scene("12:8058", 1800, 170), "goblin": scene("14:8051", 4000, 170), "village": scene("15:8040", 2800, 170),
    "airship": scene("17:8040", 5000, 170), "staff": scene("19:8005", 6500),
    # one picture alone: its own timeline, without the script's text
    **{"p" + n: scene("0", 2400, PIC=n) for n in ("22", "2B", "7A", "91", "95", "B9", "CF")},
}


def run(name):
    d = ROOT / "work/cap" / name
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    subprocess.run([ROOT / "tools/run_emu.sh", ROOT / "build/en/nadia_en.cue", d], check=False,
                   env=dict(os.environ, PROBE="soundlog", SCRIPTLOG="1", TM2_EVERY="2", TM2_TIMEOUT="110",
                            **{k: str(v) for k, v in CLIPS[name].items()}))
    return "%s %d" % (name, len(list(d.glob("*.png"))))


if __name__ == "__main__":
    with ThreadPoolExecutor(8) as ex:
        print(", ".join(ex.map(run, sys.argv[1:] or CLIPS)))
