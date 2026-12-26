#!/usr/bin/env python3
import json
from pathlib import Path

path = Path("G:/projects/atrophy-backport-1.20.1/enigmatic-ports/addons/docs/llm_tasks.json")
data = json.loads(path.read_text(encoding="utf-8"))

new_tasks = []
for t in data["tasks"]:
    tid = t["id"]
    if tid == "EL-001":
        new_tasks.append(t)  # keep done task
        continue

    refs = t.get("reference", [])
    ctx = t.get("context", [])
    item_ids = []

    # infer item ids from deliverables or goal
    for d in t.get("deliverables", []):
        if d.endswith(".java"):
            name = Path(d).stem
            item_ids.append(name)

    is_trinket = "trinket" in t["title"].lower() or any(
        "registerTrinket" in d for d in t.get("deliverables", [])
    )

    # STUB task
    stub = dict(t)
    stub["id"] = f"{tid}-STUB"
    stub["title"] = f"Stub: register {tid} item (no behavior)"
    stub["status"] = "failed" if t["status"] == "failed" else "pending"
    stub["goal"] = (
        f"Create a minimal class stub for {tid} with the correct base class (ItemBase or ItemBaseCurio), "
        f"declare the static field, and add ONE registration call (registerItem or registerTrinket) "
        f"in EnigmaticAddons.onInitialize(). Do NOT add behavior hooks, events, or Forge imports. "
        f"Only registration + class definition."
    )
    stub["deliverables"] = [
        f"src/main/java/dev/prominence/enigmaticaddons/{Path(refs[0]).stem if refs else tid.lower()}.java",
        "src/main/java/dev/prominence/enigmaticaddons/EnigmaticAddons.java"
    ]
    stub["acceptance"] = [
        "Class compiles with no Forge imports",
        "Item is registered with registerItem or registerTrinket",
        "No behavior hooks or event subscriptions"
    ]
    stub["reference"] = refs
    stub["context"] = ctx
    new_tasks.append(stub)

    # ASSETS task
    assets = dict(t)
    assets["id"] = f"{tid}-ASSETS"
    assets["title"] = f"Assets: lang keys + model + trinket tag for {tid}"
    assets["status"] = "pending"
    assets["goal"] = (
        f"Add translation keys (item name + tooltips) to en_us.json, add models/item/<id>.json, "
        f"and if this is a trinket add the item to data/trinkets/tags/items/chest/<slot>.json. "
        f"No Java changes."
    )
    assets["deliverables"] = [
        "src/main/resources/assets/enigmaticaddons/lang/en_us.json",
    ] + [f"src/main/resources/assets/enigmaticaddons/models/item/{iid.lower()}.json" for iid in item_ids]
    if is_trinket:
        assets["deliverables"].extend([
            "src/main/resources/data/trinkets/tags/items/chest/scroll.json",
            "src/main/resources/data/trinkets/tags/items/chest/charm.json",
            "src/main/resources/data/trinkets/tags/items/chest/back.json",
            "src/main/resources/data/trinkets/tags/items/chest/spellstone.json",
            "src/main/resources/data/trinkets/tags/items/chest/ring.json",
            "src/main/resources/data/trinkets/tags/items/offhand/ring.json",
        ])
    assets["acceptance"] = [
        "en_us.json is valid JSON",
        "Each registered item has a model file",
        "Trinkets are in the correct tag file (if trinket)"
    ]
    assets["reference"] = []
    assets["context"] = [
        "src/main/resources/assets/enigmaticaddons/lang/en_us.json",
        "src/main/resources/data/trinkets/tags/items/chest/scroll.json"
    ]
    new_tasks.append(assets)

    # BEHAVIOR task
    behavior = dict(t)
    behavior["id"] = f"{tid}-BEHAVIOR"
    behavior["title"] = f"Behavior: gameplay logic for {tid}"
    behavior["status"] = "failed" if t["status"] == "failed" else "pending"
    behavior["goal"] = t["goal"]
    behavior["deliverables"] = t.get("deliverables", [])
    behavior["acceptance"] = t.get("acceptance", [])
    behavior["reference"] = refs
    behavior["context"] = ctx + [
        "src/main/java/dev/prominence/enigmaticaddons/ForgerGem.java",
        "src/main/java/dev/prominence/enigmaticaddons/NightScroll.java",
        "src/main/java/dev/prominence/enigmaticaddons/AddonItemHooks.java",
        "src/main/java/dev/prominence/enigmaticaddons/AddonGameplay.java",
    ]
    new_tasks.append(behavior)

data["tasks"] = new_tasks
path.write_text(json.dumps(data, indent=2), encoding="utf-8")
print(f"Wrote {len(new_tasks)} tasks")
for t in new_tasks[:12]:
    print(t["id"], t["title"], t["status"])
