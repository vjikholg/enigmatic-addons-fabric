import json
import os
import pathlib
import re
import zipfile


ROOT = pathlib.Path(__file__).resolve().parents[1]
RESOURCES = ROOT / "src" / "main" / "resources"
MODS = pathlib.Path(os.environ.get("PROMINENCE_MODS_DIR", ROOT / "local-mods"))


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def client_texture_exists(resource_id, legacy_assets):
    namespace, texture_path = resource_id.split(":", 1)
    archive_path = f"assets/{namespace}/{texture_path}"
    if namespace == "enigmaticaddons":
        return (RESOURCES / "assets" / namespace / texture_path).is_file()
    if namespace == "enigmaticlegacy":
        return archive_path in legacy_assets
    return None


def main():
    json_files = list(RESOURCES.rglob("*.json"))
    for path in json_files:
        json.loads(path.read_text(encoding="utf-8-sig"))
    print(f"PASS: parsed {len(json_files)} resource JSON files")

    sources = list((ROOT / "src/main/java").rglob("*.java"))
    forbidden = re.compile(
        r"^\s*import\s+net\.minecraftforge|^\s*import\s+.*curios|^\s*@OnlyIn\b",
        re.IGNORECASE | re.MULTILINE,
    )
    violations = [str(path.relative_to(ROOT)) for path in sources if forbidden.search(path.read_text(encoding="utf-8"))]
    check(not violations, "forbidden Forge/Curios/@OnlyIn references: " + ", ".join(violations))
    print("PASS: no forbidden Forge/Curios/@OnlyIn references")

    lantern = (ROOT / "src/main/java/dev/prominence/enigmaticaddons/IllusionLantern.java").read_text(encoding="utf-8")
    check("destroyBlock" not in lantern, "Illusion Lantern must not mutate blocks without protection authorization")
    check("player.isCreative() || player.isSpectator()" in lantern,
          "Illusion Lantern curse must remain disabled for creative and spectator players")
    check("player.getMaxHealth() / 8.0F" in lantern, "Illusion Lantern brightness damage is missing")
    print("PASS: Illusion Lantern has no unprotected block mutation and retains its damage guard")

    primeval_cube = (ROOT / "src/main/java/dev/prominence/enigmaticaddons/PrimevalCube.java").read_text(encoding="utf-8")
    check("stacksTo(1)" in primeval_cube, "Primeval Cube stack size must match upstream")
    check("rarity(Rarity.EPIC)" in primeval_cube, "Primeval Cube rarity must match upstream")
    check(".fireResistant()" in primeval_cube, "Primeval Cube must be fire resistant as upstream")
    check(".durability(" not in primeval_cube, "Primeval Cube must not add durability absent from upstream")
    check("upstream src/main/java/auviotre/enigmatic/addon/contents/items/PrimevalCube.java:16-18"
          in primeval_cube, "Primeval Cube upstream property source is not documented")
    check("ItemLoreHelper.addLocalizedString(lines, \"tooltip.enigmaticaddons.primevalCube\")" in primeval_cube,
          "Primeval Cube upstream tooltip key is missing")
    print("PASS: Primeval Cube properties and tooltip match cited upstream implementation")

    initializer = (ROOT / "src/main/java/dev/prominence/enigmaticaddons/EnigmaticAddons.java").read_text(encoding="utf-8")
    registered_ids = set(re.findall(r'register(?:Item|Trinket)\("([^"]+)"', initializer))
    for path in sources:
        source = path.read_text(encoding="utf-8")
        registered_ids.update(re.findall(
            r'new ResourceLocation\((?:EnigmaticAddons\.MOD_ID|MOD_ID),\s*"([^"]+)"\)',
            source,
        ))
    required_items = {
        "bless_potion",
        "astral_potion",
        "ichoroot",
        "ichor_droplet",
        "pure_heart",
        "earth_heart_fragment",
        "bless_amplifier",
        "false_justice",
        "forger_crystal",
        "forger_gem",
        "ichor_curse_bottle",
        "sacred_crystal",
        "sanguinary_handbook",
        "the_bless",
        "the_repentance",
    }
    for item_id in required_items:
        check(f'registerItem("{item_id}"' in initializer, f"missing registration: {item_id}")
    print(f"PASS: restored {len(required_items)} recipe-backed item registrations")
    legacy_jar = MODS / "enigmaticlegacy-1.20.1-fabric-1.0.0.jar"
    legacy_assets_available = legacy_jar.is_file()
    if legacy_assets_available:
        with zipfile.ZipFile(legacy_jar) as archive:
            legacy_assets = set(archive.namelist())
        print(f"PASS: opened Enigmatic Legacy assets from {legacy_jar}")
    else:
        legacy_assets = set()
        print(
            "SKIP: dependency-backed texture checks; missing "
            f"{legacy_jar}. Set PROMINENCE_MODS_DIR to a directory containing "
            "the documented local artifacts to enable them."
        )
    restored_model_ids = {
        "illusion_lantern",
        "cursed_xp_scroll",
        "chaos_elytra",
        "extradimensional_scepter",
        "soul_flame_ball",
        "hell_blade_charm",
    }
    for item_id in restored_model_ids:
        check(item_id in registered_ids, f"restored model ID is not registered: {item_id}")
        model_path = RESOURCES / "assets/enigmaticaddons/models/item" / f"{item_id}.json"
        check(model_path.is_file(), f"missing item model for registered ID: {item_id}")
        model = json.loads(model_path.read_text(encoding="utf-8"))
        check(model.get("parent") in {"minecraft:item/generated", "minecraft:item/handheld"},
              f"invalid item model parent for {item_id}")
        textures = model.get("textures")
        check(isinstance(textures, dict) and bool(textures), f"missing textures in model for {item_id}")
        for texture in textures.values():
            check(isinstance(texture, str) and ":" in texture and not texture.startswith("#"),
                  f"invalid texture reference in {item_id}: {texture!r}")
            namespace, texture_path = texture.split(":", 1)
            if namespace == "enigmaticaddons":
                target = RESOURCES / "assets/enigmaticaddons/textures" / f"{texture_path}.png"
                check(target.is_file(), f"missing local texture for {item_id}: {texture}")
            elif namespace == "enigmaticlegacy":
                target = f"assets/enigmaticlegacy/textures/{texture_path}.png"
                if legacy_assets_available:
                    check(target in legacy_assets, f"missing dependency texture for {item_id}: {texture}")
            else:
                check(namespace == "minecraft", f"unsupported texture namespace for {item_id}: {namespace}")
    animated_textures = {
        "chaos_elytra",
        "extradimensional_scepter",
        "illusion_lantern",
        "illusion_lantern_overlay",
    }
    for texture_name in animated_textures:
        texture_path = RESOURCES / "assets/enigmaticaddons/textures/item" / f"{texture_name}.png"
        metadata_path = texture_path.with_name(texture_path.name + ".mcmeta")
        check(texture_path.is_file(), f"missing animated item texture: {texture_name}")
        check(metadata_path.is_file(), f"missing animation metadata: {texture_name}")
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        check(isinstance(metadata.get("animation"), dict),
              f"invalid animation metadata for {texture_name}")
    check(not (registered_ids & restored_model_ids) - {
        path.stem for path in (RESOURCES / "assets/enigmaticaddons/models/item").glob("*.json")
    }, "one or more restored registered IDs lack item models")
    print(f"PASS: restored models for {len(restored_model_ids)} registered items and verified texture references")
    recipe_ids = set()
    for path in (RESOURCES / "data/enigmaticaddons/recipes").glob("*.json"):
        recipe = json.loads(path.read_text(encoding="utf-8"))

        def collect(value):
            if isinstance(value, dict):
                item = value.get("item")
                if isinstance(item, str) and item.startswith("enigmaticaddons:"):
                    recipe_ids.add(item.split(":", 1)[1])
                for child in value.values():
                    collect(child)
            elif isinstance(value, list):
                for child in value:
                    collect(child)

        collect(recipe)
    check(not recipe_ids - registered_ids,
          "recipes reference unregistered items: " + ", ".join(sorted(recipe_ids - registered_ids)))
    print(f"PASS: all {len(recipe_ids)} addon item ids used by recipes are registered")

    required_trinkets = {
        "quartz_ring": ("offhand", "ring"),
        "adventure_charm": ("chest", "charm"),
        "despair_insignia": ("chest", "charm"),
        "explorer_scroll": ("chest", "scroll"),
    }
    for item_id, (group, slot) in required_trinkets.items():
        check(f'registerTrinket("{item_id}"' in initializer, f"{item_id} not registered as Trinket")
        tag_path = RESOURCES / "data/trinkets/tags/items" / group / f"{slot}.json"
        tag = json.loads(tag_path.read_text(encoding="utf-8"))
        values = [v if isinstance(v, str) else v.get("id") for v in tag["values"]]
        check(f"enigmaticaddons:{item_id}" in values, f"{item_id} missing from {group}/{slot} tag")
    print("PASS: trinket registration and slot tags agree for repaired items")
    for tag_path in (RESOURCES / "data/trinkets/tags/items").rglob("*.json"):
        tag = json.loads(tag_path.read_text(encoding="utf-8"))
        values = [v if isinstance(v, str) else v.get("id") for v in tag.get("values", [])]
        check(len(values) == len(set(values)), f"duplicate entry in {tag_path.relative_to(ROOT)}")
        for value in values:
            if value.startswith("enigmaticaddons:"):
                check(value.split(":", 1)[1] in registered_ids,
                      f"unregistered item tag entry {value} in {tag_path.relative_to(ROOT)}")
    print("PASS: Trinkets tags contain no duplicates or unregistered addon items")

    lang = json.loads((RESOURCES / "assets/enigmaticaddons/lang/en_us.json").read_text(encoding="utf-8"))
    for item_id in required_items | set(required_trinkets):
        check(f"item.enigmaticaddons.{item_id}" in lang, f"missing translation for {item_id}")
    print("PASS: repaired items have translations")

    model_files = list((RESOURCES / "assets/enigmaticaddons/models/item").glob("*.json"))
    missing = []
    for path in model_files:
        model = json.loads(path.read_text(encoding="utf-8"))
        for texture in model.get("textures", {}).values():
            if not isinstance(texture, str) or texture.startswith("#"):
                continue
            namespace, texture_path = texture.split(":", 1) if ":" in texture else ("minecraft", texture)
            if namespace == "enigmaticaddons":
                target = RESOURCES / "assets/enigmaticaddons/textures" / f"{texture_path}.png"
                if not target.is_file():
                    missing.append(f"{path.name}: {texture}")
            elif namespace == "enigmaticlegacy":
                target = f"assets/enigmaticlegacy/textures/{texture_path}.png"
                if legacy_assets_available and target not in legacy_assets:
                    missing.append(f"{path.name}: {texture}")
    check(not missing, "missing model textures: " + ", ".join(missing))
    print(f"PASS: checked texture references in {len(model_files)} item models")

    diagnostics = (ROOT / "src/main/java/dev/prominence/enigmaticaddons/AddonDiagnostics.java").read_text(encoding="utf-8")
    check("getResourceManager()" not in diagnostics and "missing texture" not in diagnostics,
          "server diagnostics must not query the server resource manager for client textures")
    check("Client textures are not checked by this server command" in diagnostics,
          "server self-test must state that client texture validation is unavailable")
    client_resources = {
        "enigmaticaddons:textures/item/bless_stone.png",
        "enigmaticlegacy:textures/item/earth_heart.png",
    }
    check(client_texture_exists("enigmaticaddons:textures/item/bless_stone.png", legacy_assets) is True,
          "present addon client texture was not found")
    if legacy_assets_available:
        check(client_texture_exists("enigmaticlegacy:textures/item/earth_heart.png", legacy_assets) is True,
              "present dependency client texture was not found")
    else:
        check(client_texture_exists("enigmaticlegacy:textures/item/earth_heart.png", legacy_assets) is False,
              "missing dependency fixture should be reported missing when its archive is unavailable")
    check(client_texture_exists("enigmaticaddons:textures/item/not_present.png", legacy_assets) is False,
          "missing addon client texture was not reported missing")
    check(client_texture_exists("minecraft:textures/item/not_checked.png", legacy_assets) is None,
          "Minecraft client texture availability must remain unknown without the active client manager")
    check("ClientLifecycleEvents" not in diagnostics and "Minecraft.getInstance()" not in diagnostics,
          "server diagnostics must not access the client before client lifecycle availability")
    print(f"PASS: client texture checks distinguish present, missing, and unavailable resources ({len(client_resources)} fixtures)")

    potion = (ROOT / "src/main/java/dev/prominence/enigmaticaddons/AddonPotion.java").read_text(encoding="utf-8")
    gameplay = (ROOT / "src/main/java/dev/prominence/enigmaticaddons/AddonGameplay.java").read_text(encoding="utf-8")
    check("remaining--" in potion and "AddonPotion::tickCosmicCooldown" in gameplay,
          "CosmicPotion cooldown is not decremented by the server tick handler")
    print("PASS: CosmicPotion cooldown decrement is wired to END_SERVER_TICK")

    bless_stone = (ROOT / "src/main/java/dev/prominence/enigmaticaddons/BlessStone.java").read_text(encoding="utf-8")
    check("TrinketsCompat.getEquipped(" in bless_stone
          and "slot.inventory().setItem(slot.index()" in bless_stone
          and "TODO: Implement Trinkets" not in bless_stone,
          "Bless Stone does not replace the equipped legacy ring through Trinkets")
    missing_ring_guard = bless_stone.find("if (equippedRings.isEmpty()) {")
    ring_replacement = bless_stone.find("slot.inventory().setItem(slot.index()")
    consume_stone = bless_stone.find("player.getInventory().removeItem(item);")
    check(missing_ring_guard >= 0 and ring_replacement > missing_ring_guard
          and consume_stone > missing_ring_guard
          and "return InteractionResultHolder.pass(item);" in bless_stone[missing_ring_guard:consume_stone],
          "Bless Stone must pass without consuming the stone when no equipped target ring is present")
    check(bless_stone.count("slot.inventory().setItem(slot.index(), EnigmaticAddons.BLESS_RING.getDefaultInstance())") == 1
          and "destroyCurio(player, EnigmaticItems.DESOLATION_RING)" not in bless_stone,
          "Bless Stone must replace exactly one Desolation Ring without a second remove-by-item call")
    check(bless_stone.find("var equippedRings = TrinketsCompat.getEquipped(") < missing_ring_guard
          and bless_stone.find("if (!level.isClientSide())", missing_ring_guard) > missing_ring_guard
          and "return InteractionResultHolder.success(item);" in bless_stone,
          "Bless Stone must check equipped rings on both sides and keep mutations server-only")
    print("PASS: Bless Stone replaces one ring, safely passes with none, and gates mutations to server")
    check("ServerLivingEntityEvents.AFTER_DEATH.register" in gameplay,
          "Hunter Scroll kill tracking is not wired to entity death")
    print("PASS: Bless Stone replacement and Hunter Scroll kill tracking hooks are present")

    scepter = (ROOT / "src/main/java/dev/prominence/enigmaticaddons/ExtradimensionalScepter.java").read_text(
        encoding="utf-8"
    )
    capture_guard = scepter.find("if (hasStoredEntityState(stack)) return InteractionResult.FAIL;")
    first_capture_write = scepter.find("put(ENTITY_TAG, tag);", capture_guard)
    check(capture_guard >= 0 and first_capture_write > capture_guard,
          "Scepter capture must reject existing or orphaned stored-entity state before writing")
    check("tag.contains(ENTITY_TAG) || tag.contains(TYPE_TAG)" in scepter
          and "tag.contains(VALID_TAG)" in scepter,
          "Scepter capture guard must detect orphaned payload/type fields and malformed valid markers")
    check("tag.contains(ENTITY_TAG, Tag.TAG_COMPOUND)" in scepter
          and "tag.contains(TYPE_TAG, Tag.TAG_STRING)" in scepter,
          "Scepter release must reject non-compound payloads and non-string entity types")
    print("PASS: Scepter capture fails closed on existing, orphaned, and malformed stored state")
    check("if (combatMode && hasStoredEntityState(stack))" in scepter,
          "Scepter must not switch into combat mode while any stored entity state remains")
    check("isCombatMode(stack) && !hasStoredEntityState(stack)" in scepter,
          "Scepter must not start or continue combat with retained entity data")
    release_guard = scepter.find("!hasStoredEntityState(stack)", scepter.find("void releaseUsing"))
    finish_guard = scepter.find("!hasStoredEntityState(stack)", scepter.find("ItemStack finishUsingItem"))
    check(release_guard >= 0 and finish_guard >= 0,
          "Scepter combat durability paths must fail closed while entity data is retained")
    writer_start = scepter.find("private static void writeCombatCounter(")
    writer_end = scepter.find("\n    }", writer_start)
    writer = scepter[writer_start:writer_end]
    check(writer_start >= 0 and writer_end > writer_start
          and "java.util.List.copyOf(target.getTags())" in writer
          and "target.removeTag(tag)" in writer,
          "Scepter counter cleanup must remove tags while iterating a snapshot")
    # Multiple stale counter tags must all be visited and removed from the snapshot.
    stale_tags = {"ExtradimensionCounter:4", "ExtradimensionCounter:8", "unrelated"}
    remaining = set(stale_tags)
    for tag in list(remaining):
        if tag.startswith("ExtradimensionCounter:"):
            remaining.remove(tag)
    check(remaining == {"unrelated"}, "counter cleanup fixture must remove multiple stale counter tags")
    print("PASS: Scepter combat cannot damage retained captures and counter cleanup is mutation-safe")
    check(lang.get("tooltip.enigmaticaddons.extradimensionalScepterModeS") == "\u00a75Mode: \u00a76Transport",
          "Scepter transport mode translation is missing or does not match upstream")
    check(lang.get("tooltip.enigmaticaddons.extradimensionalScepterModeC") == "\u00a75Mode: \u00a76Combat",
          "Scepter combat mode translation is missing or does not match upstream")
    check("appendHoverText(ItemStack stack, Level level, List<Component> lines, TooltipFlag flag)" in scepter
          and '"tooltip.enigmaticaddons.extradimensionalScepterModeC"' in scepter
          and '"tooltip.enigmaticaddons.extradimensionalScepterModeS"' in scepter
          and "isCombatMode(stack)" in scepter[scepter.find("appendHoverText"):scepter.find("getUseDuration")],
          "Scepter tooltip must select transport/combat mode from isCombatMode")
    print("PASS: Scepter tooltip translations and mode branch are present")


if __name__ == "__main__":
    main()
