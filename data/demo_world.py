"""The invented operator. Only town names and coordinates are real."""
from __future__ import annotations

OPERATOR = "EASTFREIGHT LOGISTICS PVT LTD"

DEMO_PLANTS = {
    "MAHANADI POWER":   ("Mahanadi Power, Sambalpur", 21.470, 83.980, [193, 78, 32],
                         {"FLYASH": 1.0}),
    "KALINGA STEEL":    ("Kalinga Steel, Rourkela",   22.260, 84.850, [78, 126, 120],
                         {"GGBS": 1.0}),
    "APEX CEMENT(KH)":  ("Apex Cement, Khurda",       20.130, 85.620, [35, 76, 106],
                         {"PSC": .5, "PPC": .3, "OPC": .2}),
    "TRIDENT GRD(PDP)": ("Trident Grinding, Paradip", 20.316, 86.611, [30, 122, 70],
                         {"PSC": .6, "GGBS": .4}),
    "BLUEHILL(RGD)":    ("Bluehill Cement, Rayagada", 19.170, 83.420, [168, 137, 79],
                         {"OPC": .7, "OPC53": .3}),
}

DEMO_DESTS = {
    "SHAKTI RMC(BBSR)":   ("Shakti RMC", "BHUBANESWAR", 20.296, 85.824),
    "EASTERN INFRA(CTC)": ("Eastern Infraprojects", "CUTTACK", 20.463, 85.883),
    "COASTAL(PURI)":      ("Coastal Constructions", "PURI", 19.813, 85.831),
    "NILGIRI RMC(BLS)":   ("Nilgiri RMC", "BALASORE", 21.494, 86.933),
    "GAJAPATI(BAM)":      ("Gajapati Traders", "BERHAMPUR", 19.311, 84.793),
    "PANCHAM(KJR)":       ("Pancham Infra", "KEONJHAR", 21.629, 85.582),
    "MAYUR(BDK)":         ("Mayur Concrete", "BHADRAK", 21.054, 86.515),
    "SAI BUILDTECH(BLG)": ("Sai Buildtech", "BOLANGIR", 20.710, 83.480),
    "UDAY RMC(JSG)":      ("Uday RMC", "JHARSUGUDA", 21.856, 84.006),
    "KOSHALA(SBP)":       ("Koshala Infra", "SAMBALPUR", 21.470, 83.980),
}

DEMO_LANES = [
    ("MAHANADI POWER", "SHAKTI RMC(BBSR)", 320, ["REDHAKHOL", "ANGUL", "DHENKANAL", "CUTTACK"], 16),
    ("MAHANADI POWER", "EASTERN INFRA(CTC)", 295, ["REDHAKHOL", "ANGUL", "DHENKANAL"], 10),
    ("MAHANADI POWER", "UDAY RMC(JSG)", 55, [], 6),
    ("KALINGA STEEL", "SHAKTI RMC(BBSR)", 340, ["KEONJHAR", "DHENKANAL", "CUTTACK"], 10),
    ("KALINGA STEEL", "PANCHAM(KJR)", 130, ["KOIRA"], 7),
    ("KALINGA STEEL", "SAI BUILDTECH(BLG)", 385, ["SAMBALPUR", "BARGARH", "SONEPUR"], 6),
    ("APEX CEMENT(KH)", "GAJAPATI(BAM)", 150, ["CHILIKA"], 9),
    ("APEX CEMENT(KH)", "COASTAL(PURI)", 60, [], 7),
    ("APEX CEMENT(KH)", "NILGIRI RMC(BLS)", 245, ["CUTTACK", "BHADRAK"], 6),
    ("TRIDENT GRD(PDP)", "MAYUR(BDK)", 120, ["CHANDIKHOL"], 8),
    ("TRIDENT GRD(PDP)", "SHAKTI RMC(BBSR)", 110, ["CHANDIKHOL"], 7),
    ("TRIDENT GRD(PDP)", "NILGIRI RMC(BLS)", 170, ["CHANDIKHOL", "BHADRAK"], 5),
    ("BLUEHILL(RGD)", "GAJAPATI(BAM)", 175, ["PARLAKHEMUNDI"], 5),
    ("BLUEHILL(RGD)", "KOSHALA(SBP)", 265, ["KESINGA", "BOLANGIR"], 4),
]
BAD_LANE = ("KALINGA STEEL", "SAI BUILDTECH(BLG)")

DEMO_SUPERVISORS = ["PRAKASH", "SUNIL", "RANJAN", "BIKASH", "MANAS"]

DEMO_TOWNS: dict[str, tuple[float, float]] = {
    "REDHAKHOL": (21.074, 84.340), "ANGUL": (20.840, 85.101),
    "DHENKANAL": (20.670, 85.600), "CUTTACK": (20.463, 85.883),
    "KEONJHAR": (21.629, 85.582), "KOIRA": (21.907, 85.251),
    "SAMBALPUR": (21.470, 83.980), "BARGARH": (21.333, 83.619),
    "SONEPUR": (20.833, 83.917), "CHILIKA": (19.847, 85.400),
    "BHADRAK": (21.054, 86.515), "CHANDIKHOL": (20.701, 86.135),
    "PARLAKHEMUNDI": (18.780, 84.087), "KESINGA": (20.188, 83.218),
    "BOLANGIR": (20.710, 83.480), "BHUBANESWAR": (20.296, 85.824),
    "PURI": (19.813, 85.831), "BALASORE": (21.494, 86.933),
    "BERHAMPUR": (19.311, 84.793), "JHARSUGUDA": (21.856, 84.006),
    "ROURKELA": (22.260, 84.850), "KHURDA": (20.130, 85.620),
    "PARADIP": (20.316, 86.611), "RAYAGADA": (19.170, 83.420),
}

DEMO_STATIONS_OLD = ["MAHAVIR F/S, REDHAKHOL", "JAGANNATH FUELS, CUTTACK",
                     "NH16 FUEL POINT, CHANDIKHOL", "MAA TARINI F/S, KEONJHAR",
                     "SAMALESWARI FUELS, SAMBALPUR"]
CARD_STATION = "FLEETCARD (outlet not recorded)"
CREDIT_STATION = "MAHAVIR F/S, REDHAKHOL"
DEMUR_CLIENT = "SHAKTI RMC(BBSR)"

DEMO_PUMPS = {
    "MAHAVIR": (("MAHAVIR",), "Mahavir F/S ★", "—", "Redhakhol (NH55)",
                21.074, 84.340, "partner",
                "Partner target — credit account; the mid-corridor stop on the "
                "Sambalpur-Bhubaneswar flyash lane."),
    "FLEETCARD": (("FLEETCARD",), "FleetCard ★", "—", "network-wide",
                  None, None, "virtual",
                  "Partner target — default card account. The ledger does not "
                  "record which outlet each card fill happened at."),
    "NH16": (("NH16 FUEL",), "NH16 Fuel Point", "IOCL", "Chandikhol (NH16)",
             20.701, 86.135, "pump", ""),
    "JAGANNATH": (("JAGANNATH",), "Jagannath Fuels", "BPCL", "Cuttack",
                  20.469, 85.879, "pump", ""),
    "MAATARINI": (("MAA TARINI",), "Maa Tarini F/S", "BPCL", "Keonjhar",
                  21.629, 85.582, "pump", ""),
    "SAMALESWARI": (("SAMALESWARI",), "Samaleswari Fuels", "HPCL",
                    "Sambalpur (NH53)", 21.470, 83.980, "pump", ""),
}
