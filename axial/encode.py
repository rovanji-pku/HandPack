"""Encode the verified 7.6 second exploded assembly. FFmpeg or imageio-ffmpeg."""

import json, shutil, subprocess
from pathlib import Path

folder = Path(__file__).resolve().parent
build = folder.parent / "build/e66"
ffmpeg = shutil.which("ffmpeg")
if not ffmpeg:
    import imageio_ffmpeg

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()


def run(*opts):
    subprocess.run(
        [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", *map(str, opts)],
        check=True,
    )


def main():
    report = json.loads((folder / "motion.json").read_text())
    n = report["frames"]
    assert n == 456 and report["failed_frames"] == []
    inputs = build / "frames"
    assert all(
        (inputs / f"{i:04d}.png").stat().st_size > 10000 for i in range(1, n + 1)
    )
    movie = folder.parent / "docs/media/e66.mp4"
    preview = folder / "assembly.gif"
    run(
        "-framerate",
        60,
        "-start_number",
        1,
        "-i",
        inputs / "%04d.png",
        "-frames:v",
        n,
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-threads",
        4,
        "-crf",
        15,
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        movie,
    )
    filters = "fps=12,scale=534:-2:flags=lanczos"
    run(
        "-i",
        movie,
        "-filter_complex",
        filters
        + ",split[p][s];[p]palettegen=stats_mode=full:reserve_transparent=0:max_colors=160[pal];[s][pal]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
        "-loop",
        0,
        preview,
    )
    for path in (movie, preview):
        run("-v", "error", "-xerror", "-i", path, "-f", "null", "-")
        print(path.name, path.stat().st_size)


if __name__ == "__main__":
    main()
