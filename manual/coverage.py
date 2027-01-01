"""Most specific comparison performed for each offered model and mounting state."""


def evidence(p, name):
    k = p["id"]
    if k.startswith("A"):
        if k in {"A01", "A02", "A09"} or any(
            token in name
            for token in (
                "ROKAE xMate CR7",
                "ROKAE xMate CR12",
                "ROKAE xMate CR18",
                "CR20-25",
                "CR20-17",
                "SR3-3",
                "ZR6-6",
            )
        ):
            return "Wrist STEP", "arm-step.csv"
        if k in {"A03", "A04"}:
            return "Wrist mesh", "wrist-mesh.csv"
        if name.startswith(("AgileX", "Franka")):
            return "Hole centers", "mesh-axes.csv"
        return "Drawing gauge", "arm-gauges.csv"
    if k in {"T21", "T22", "T23"}:
        return "Bare wrist STEP", "bare-wrists.csv"
    if k in {"T24", "T25", "T26", "T27", "T28"}:
        return "Inner face STEP", "palm-step.csv"
    if "post" in p:
        return "Wrist mesh", "../adapters/results/socket_checks.csv"
    if k in {"T01", "T03"}:
        return "Flange mesh", "surface-checks.csv"
    if k in {"T10", "T18"}:
        return "Hole centers", "mesh-axes.csv"
    if k == "T04":
        return "Drawing only", p["sources"][0]
    if k == "T17":
        return "A50 family only", p["sources"][int("TESOLLO" in name)]
    if k == "T16":
        return "Housing only", "references.csv"
    if k in {"T15", "T19"}:
        return "Base only", "references.csv"
    return "Device STEP", "references.csv"


LIMITS = {
    "T04": "Measure the four Ø7 land heights before fitting.",
    "T15": "Rear cover only. Confirm these holes are free to use.",
    "T16": "No retention. This cup only checks the motor diameter.",
    "T17": "Requires the original A50 through-hole coupling.",
    "T18": "Pattern only. Check the plug and access to the connector.",
    "T19": "Base only. The actuator interface remains unresolved.",
}
