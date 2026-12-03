"""One video of a collected run with every screen side by side, lined up by the clock. Needs ffmpeg.

Usage: python3 scripts/combine_video.py <collected run dir>     # writes <run dir>/all-screens.mp4

Left to right: Command, then the phones by name. Each tester runs its own mission, so the picture shows what happened at
the same time, not one shared operation. A screen is black before its recording starts and keeps its last frame after.
"""
import subprocess
import sys
from pathlib import Path

HEIGHT, FPS = 900, 10


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True).stdout.strip()
    return float(out) if out.replace(".", "", 1).isdigit() else 0.0


def screens(run):
    found = []
    for folder in sorted(run.glob("*/results/*/video"), key=lambda p: (not p.parent.name.startswith("command"), p.parent.name)):
        parts = [p for p in sorted(folder.iterdir())
                 if p.suffix in (".mp4", ".webm") and not p.name.startswith("._") and duration(p) > 0]
        if parts:
            start = folder / "start.txt"
            found.append((folder.parent.name, parts, int(start.read_text()) if start.exists() else None))
    return found


def command(found, target):
    starts = [s for _, _, s in found if s]
    first = min(starts) if starts else 0
    inputs, chains, lengths, index = [], [], [], 0
    for name, parts, start in found:
        offset = start - first if start else 0
        lengths.append(offset + sum(duration(p) for p in parts))
        labels = []
        for part in parts:
            inputs += ["-i", str(part)]
            chains.append(f"[{index}:v]scale=-2:{HEIGHT},fps={FPS},setsar=1,format=yuv420p[p{index}]")
            labels.append(f"[p{index}]")
            index += 1
        n = len(chains)
        chains.append(f"{''.join(labels)}concat=n={len(parts)}:v=1[c{n}]")
        chains.append(f"[c{n}]tpad=start_duration={offset}:stop_mode=clone:stop_duration=36000[s_{name}]")
    joined = "".join(f"[s_{name}]" for name, _, _ in found)
    stack = f"hstack=inputs={len(found)}," if len(found) > 1 else ""
    chains.append(f"{joined}{stack}trim=duration={max(lengths):.1f}[out]")
    return ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(chains), "-map", "[out]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-movflags", "+faststart", str(target)]


def groups(found):
    """The scenario testers and the UI hunters ("-ui") each get their own video."""
    split = [("", [f for f in found if not f[0].endswith("-ui")]), ("-ui", [f for f in found if f[0].endswith("-ui")])]
    return [(suffix, group) for suffix, group in split if group]


def main(argv):
    if len(argv) != 1:
        sys.exit(__doc__)
    run = Path(argv[0])
    found = screens(run)
    if not found:
        sys.exit("no recordings in this run (run with record_video=true)")
    for suffix, group in groups(found):
        target = run / f"all-screens{suffix}.mp4"
        subprocess.run(command(group, target), check=True)
        print(f"{target}: {', '.join(name for name, _, _ in group)}")
    if any(start is None for _, _, start in found):
        print("some recordings have no start time: they are lined up from the beginning")


if __name__ == "__main__":
    main(sys.argv[1:])
