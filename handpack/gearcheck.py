"""Sample a full tooth period, independently of the film or motor rates."""

from .hardware import *
import csv


def spin(k, x, d):
    return offset(rot(offset(k, -x, 30.3), d), x, -30.3)


def run():
    W = gear(50, 0, 2.015)
    D = gear(64, 180 / 28, 1.035)
    a = []
    for j in range(13):
        alpha = 360 * j / (28 * 12)
        overlap = volume(common(spin(W, 50, alpha), spin(D, 64, -alpha)))
        a.append([alpha, overlap])
    print("maximum gear intersection mm3", max(x[1] for x in a))
    with (RES / "gear_mesh.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["phase_deg", "overlap_mm3"])
        w.writerows(a)


if __name__ == "__main__":
    run()
