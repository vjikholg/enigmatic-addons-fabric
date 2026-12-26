#!/usr/bin/env python3
"""Regenerate llm_tasks.json with finer Java breakdown:
  For each item: CLASS (class file only) → REGISTER (one line) → ASSETS → BEHAVIOR
  Keeps already-done ASSETS tasks. Skips failed STUB/BEHAVIOR, replaces with finer split.
"""
import json
from pathlib import Path

path = Path("G:/projects/atrophy-backport-1.20.1/enigmatic-ports/addons/docs/llm_tasks.json")
data = json.loads(path.read_text(encoding="utf-8"))

done_ids = {t["id"] for t in data["tasks"] if t.get("status") == "done"}

# Map base_tid → its original task (for refs, ctx, deliverables, acceptance)
base_tasks = {}
for t in data["tasks"]:
    parts = t["id"].split("-")
    if len(parts) >= 3 and parts[0] == "EL" and parts[1].isdigit():
        base = f"{parts[0]}-{parts[1]}"
        base_tasks.setdefault(base, t)

# Item metadata: base_tid → (java_class, item_id_snake, is_trinket)
item_meta = {
    "EL-002": ("ThunderScroll", "thunder_scroll", True),
    "EL-003": ("HellBladeCharm", "hell_blade_charm", True),
    "EL-004": ("EarthPromise", "earth_promise", False),
    "EL-005": ("LostEngine", "lost_engine", True),
    "EL-006": ("OdeToLiving", "ode_to_living", True),
    "EL-007": ("QuartzScepter", "quartz_scepter", False),
    "EL-008": ("ForgottenIce", "forgotten_ice", False),
    "EL-009": ("AvariceRing", "avarice_ring", True),
    "EL-010": ("DisasterSword", "disaster_sword", False),
    "EL-011": ("IllusionLantern", "illusion_lantern", True),
    "EL-012": ("ChaosElytra", "chaos_elytra", False),
    "EL-013": ("CursedXPScroll", "cursed_xp_scroll", True),
    "EL-014": ("ExtradimensionalScepter", "extradimensional_scepter", False),
    "EL-015": ("EvilDagger", "evil_dagger", False),
    "EL-016": ("IchorSpear", "ichor_spear", False),
    "EL-017": ("AstralSpear", "astral_spear", False),
    "EL-018": ("QuartzDagger", "quartz_dagger", False),
    "EL-019": ("AnnihilatingSword", "annihilating_sword", False),
    "EL-020": ("ViolenceScroll", "violence_scroll", True),
    "EL-021": ("AntiqueBag", "antique_bag", False),
    "EL-022": ("ArtificialFlower", "artificial_flower", False),
    "EL-023": ("UltimatePotionAddon", "common_potion", False),
    "EL-024": ("EtheriumCore", "etherium_core", True),
    "EL-025": ("SoulFlameBall", "soul_flame_ball", False),
}

new_tasks = []

# Keep EL-001 (done) and all non-item tasks (EL-101+, EL-201+)
for t in data["tasks"]:
    tid = t["id"]
    parts = tid.split("-")
    is_item = len(parts) >= 3 and parts[0] == "EL" and parts[1].isdigit()
    if not is_item:
        new_tasks.append(t)  # EL-101, EL-102, etc.
    elif tid in done_ids:
        new_tasks.append(t)  # EL-001, EL-002-ASSETS, etc. (done)

# For each item, build CLASS → REGISTER → ASSETS → BEHAVIOR
for base_tid in sorted(item_meta.keys(), key=lambda x: int(x.split("-")[1])):
    java_class, item_id_snake, is_trinket = item_meta[base_tid]
    orig = base_tasks.get(base_tid, {})
    refs = orig.get("reference", [])
    ctx = orig.get("context", [])
    title = orig.get("title", "")

    # Check what's already done for this item
    assets_done = f"{base_tid}-ASSETS" in done_ids

    # --- CLASS task (always needed if not done) ---
    cls_done = f"{base_tid}-CLASS" in done_ids
    if not cls_done:
        cls = {
            "id": f"{base_tid}-CLASS",
            "title": f"Class: write {java_class} Java class (no registration)",
            "status": "pending",
            "goal": (
                f"Create ONLY the Java class file for {java_class}. "
                f"Extend ItemBase (plain item) or ItemBaseCurio (trinket) with correct imports. "
                f"Constructor: super(getDefaultProperties()....). "
                f"DO NOT register it, DO NOT add behavior hooks, DO NOT add events, NO Forge imports. "
                f"Just the class definition with a working constructor."
            ),
            "deliverables": [f"src/main/java/dev/prominence/enigmaticaddons/{java_class}.java"],
            "acceptance": [
                "Class compiles with no Forge imports",
                "Extends ItemBase or ItemBaseCurio correctly",
                "No registration, no behavior, no events"
            ],
            "reference": refs,
            "context": ctx + [
                "src/main/java/dev/prominence/enigmaticaddons/BlessRing.java",
                "src/main/java/dev/prominence/enigmaticaddons/ForgerGem.java",
            ],
        }
        new_tasks.append(cls)

    # --- REGISTER task ---
    reg_done = f"{base_tid}-REGISTER" in done_ids
    if not reg_done:
        reg_kind = "registerTrinket" if is_trinket else "registerItem"
        reg = {
            "id": f"{base_tid}-REGISTER",
            "title": f"Register: add {java_class} to EnigmaticAddons.java",
            "status": "pending",
            "goal": (
                f"Add ONE registration line to EnigmaticAddons.onInitialize(): "
                f"{reg_kind}(\"{item_id_snake}\", new {java_class}()). "
                f"Also add the static field declaration if missing. No other changes."
            ),
            "deliverables": ["src/main/java/dev/prominence/enigmaticaddons/EnigmaticAddons.java"],
            "acceptance": [
                "Item is registered with registerItem or registerTrinket",
                "Compile succeeds",
                "No other files changed"
            ],
            "reference": [],
            "context": [
                "src/main/java/dev/prominence/enigmaticaddons/EnigmaticAddons.java",
                "src/main/java/dev/prominence/enigmaticaddons/BlessRing.java",
            ],
        }
        new_tasks.append(reg)

    # Keep existing ASSETS task if done, otherwise create new one
    if assets_done:
        # Find and keep the existing ASSETS task
        for t in data["tasks"]:
            if t["id"] == f"{base_tid}-ASSETS":
                new_tasks.append(t)
                break
    else:
        assets = {
            "id": f"{base_tid}-ASSETS",
            "title": f"Assets: lang keys + model + trinket tag for {java_class}",
            "status": "pending",
            "goal": (
                f"Add translation keys (item name + tooltips) to en_us.json, add models/item/<id>.json, "
                f"and if this is a trinket add the item to data/trinkets/tags/items/chest/<slot>.json. "
                f"No Java changes."
            ),
            "deliverables": [
                "src/main/resources/assets/enigmaticaddons/lang/en_us.json",
            ] + [f"src/main/resources/assets/enigmaticaddons/models/item/{item_id_snake}.json"],
            "acceptance": [
                "en_us.json is valid JSON",
                "Item has a model file",
                "Trinket tag entry added (if trinket)"
            ],
            "reference": [],
            "context": [
                "src/main/resources/assets/enigmaticaddons/lang/en_us.json",
            ],
        }
        new_tasks.append(assets)

    # --- BEHAVIOR task ---
    beh_done = f"{base_tid}-BEHAVIOR" in done_ids
    if not beh_done:
        beh = {
            "id": f"{base_tid}-BEHAVIOR",
            "title": f"Behavior: gameplay logic for {java_class}",
            "status": "pending",
            "goal": (
                f"Add gameplay behavior for {java_class} using ONLY Fabric API events and existing hooks "
                f"in this project (AddonItemHooks, AddonGameplay, SuperpositionHandler, TrinketsApi). "
                f"No Forge imports, no Curios imports, no @OnlyIn. "
                f"If upstream uses Forge event bus, implement the closest Fabric equivalent using "
                f"ServerLivingEntityEvents, ServerTickEvents, or PlayerEvents."
            ),
            "deliverables": orig.get("deliverables", []),
            "acceptance": orig.get("acceptance", []),
            "reference": refs,
            "context": ctx + [
                "src/main/java/dev/prominence/enigmaticaddons/ForgerGem.java",
                "src/main/java/dev/prominence/enigmaticaddons/NightScroll.java",
                "src/main/java/dev/prominence/enigmaticaddons/AddonItemHooks.java",
                "src/main/java/dev/prominence/enigmaticaddons/AddonGameplay.java",
            ],
        }
        new_tasks.append(beh)

data["tasks"] = new_tasks
path.write_text(json.dumps(data, indent=2), encoding="utf-8")
print(f"Wrote {len(new_tasks)} tasks")
java_tasks = [t for t in new_tasks if t["id"].endswith("-CLASS") or t["id"].endswith("-REGISTER")]
print(f"Java CLASS/REGISTER tasks: {len(java_tasks)}")
behav_tasks = [t for t in new_tasks if t["id"].endswith("-BEHAVIOR")]
print(f"BEHAVIOR tasks: {len(behav_tasks)}")
assets_tasks = [t for t in new_tasks if t["id"].endswith("-ASSETS")]
print(f"ASSETS tasks: {len(assets_tasks)}")

for t in new_tasks[:20]:
    print(f"  {t['id']}: {t['status']} — {t['title'][:55]}")
