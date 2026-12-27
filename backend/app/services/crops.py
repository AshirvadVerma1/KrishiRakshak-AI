"""Approximate growth stages by days after sowing (DAS). Verify locally: variety and sowing time change these."""
from datetime import date

# (stage, from_das, water_sensitive)
STAGES = {
    "wheat": [("Germination", 0, False), ("Crown root initiation", 18, True), ("Tillering", 35, False), ("Jointing", 55, True), ("Flowering", 75, True), ("Grain filling", 95, True), ("Maturity", 120, False)],
    "rice": [("Seedling", 0, False), ("Tillering", 25, False), ("Panicle initiation", 55, True), ("Flowering", 80, True), ("Grain filling", 95, False), ("Maturity", 120, False)],
    "maize": [("Seedling", 0, False), ("Knee high", 25, False), ("Tasseling/Silking", 50, True), ("Grain filling", 70, True), ("Maturity", 100, False)],
    "potato": [("Sprouting", 0, False), ("Stolon formation", 25, True), ("Tuber bulking", 45, True), ("Maturity", 85, False)],
    "mustard": [("Germination", 0, False), ("Rosette", 20, False), ("Flowering", 45, True), ("Pod filling", 75, True), ("Maturity", 115, False)],
    "gram": [("Germination", 0, False), ("Vegetative", 20, False), ("Flowering", 60, True), ("Pod filling", 85, True), ("Maturity", 120, False)],
    "other": [("Early", 0, False), ("Mid season", 40, False), ("Late season", 90, False)],
}


def crop_info(farm, today=None):
    today = today or date.today()
    stages = STAGES.get((farm.crop or "").lower(), STAGES["other"])
    das = (today - farm.sowing_date).days if farm.sowing_date else None
    suggested = None
    if das is not None and das >= 0:
        suggested = [s for s in stages if das >= s[1]][-1]
    name = farm.stage or (suggested[0] if suggested else None)
    sensitive = next((s[2] for s in stages if s[0] == name), False)
    return {"crop": farm.crop, "das": das, "stage": name, "suggested_stage": suggested[0] if suggested else None,
            "stage_source": "farmer" if farm.stage else "estimated", "water_sensitive": sensitive,
            "stages": [s[0] for s in stages]}
