from .route import *


def export():
    M = poses()
    n = 57
    p, slip = routes(M, n)
    assert np.isfinite(p).all()
    for j in [0, 1]:
        L = leng(p[:, j])
        print("length", L.min(), L.max(), flush=True)
        assert np.ptp(L) < 0.01
    knots = [(n - 1) * k for k in (1, 2, 3)]
    info = {}
    for j, key in enumerate(["P", "N"]):
        q = p[:, j]
        R = radii(q)
        L = leng(q)
        info[key] = dict(
            OD=[7.92, 6.72][j],
            free_mean_mm=L.mean(),
            length_ptp_mm=float(np.ptp(L)),
            bend_min_mm=R.min(),
            bend_D=R.min() / [7.92, 6.72][j],
            bend_at=list(map(int, np.unravel_index(R.argmin(), R.shape))),
            slip_ptp_mm=np.ptp(slip[:, :, j], axis=1).tolist(),
        )
    print(info, flush=True)
    stats = dict(frames=len(p), points_per_lead=p.shape[2], guides=knots, **info)
    (RES / "cable_summary.json").write_text(json.dumps(stats, indent=1))
    np.savez_compressed(VIEW / "leads.npz", routes=p.astype(np.float32), locks=knots)
    with (RES / "cable_trace.csv").open("w", newline="") as h:
        wr = csv.writer(h)
        wr.writerow(
            [
                "frame",
                "t_s",
                "Lp_mm",
                "Ln_mm",
                "Rp_mm",
                "Rn_mm",
                "P_wrist",
                "P_elbow",
                "P_shoulder",
                "N_wrist",
                "N_elbow",
                "N_shoulder",
            ]
        )
        for i, row in enumerate(
            np.column_stack(
                [
                    leng(p[:, 0]),
                    leng(p[:, 1]),
                    radii(p[:, 0]).min(1),
                    radii(p[:, 1]).min(1),
                    slip.transpose((1, 2, 0)).reshape(len(p), -1),
                ]
            )
        ):
            wr.writerow([i, (i + 1) * 0.02, *row.round(5)])


if __name__ == "__main__":
    export()
