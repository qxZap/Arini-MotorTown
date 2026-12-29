"""Which look a car's turn-signal lens has when it is off (28 Dec 2026). Lit, every one is the same amber (dc_work/cars_sig/w_lamps.py).
dark = a dark lens beside the white strip, clear = a clear lens, not listed = orange plastic. Read by kit_cars.py and import_kitcars.py."""
KIND = dict.fromkeys(("DrakeGTS", "CrimsonStrike", "CrimsonBolt", "HarborBrute", "SableGTX", "Bastion", "SherpaSix", "ShaleCoupe", "SteelWedge", "StaticBolt",
                      "ZenkiTourer", "SunRoadster", "EmeraldRush", "FrostCoupe", "HarborSport"), "dark") | {"OnyxRacer": "clear", "BlazeCoupe": "clear"}
MAT = {"dark": "/Game/DC/Materials/M_DC_TurnDark", "clear": "/Game/DC/Materials/M_DC_TurnClear", "amber": "/Game/DC/Materials/M_DC_TurnAmber"}
TAIL, REVERSE = "/Game/DC/Materials/M_DC_TailLight", "/Game/DC/Materials/M_DC_ReverseLight"
turn = lambda car: MAT[KIND.get(car, "amber")]
