"""Parity tests for the registered blessing-item slice.

Scope (Fabric port ids under ``enigmaticaddons:``):
    bless_amplifier (BLESS_AMPLIFIER), false_justice (FALSE_JUSTICE),
    sacred_crystal (SACRED_CRYSTAL), the_bless (THE_BLESS)

Exact upstream (Forge) references, read-only:
    G:/projects/enigmatic-addons-upstream-reference/src/main/java/auviotre/enigmatic/addon/
      contents/items/BlessAmplifier.java:26-57
      contents/items/FalseJustice.java:17-37
      contents/items/SacredCrystal.java:17-25
      contents/items/TheBless.java:38-121
      contents/crafting/EnchantmentAmplifierRecipe.java:32-99
      mixin/MixinPlayer.java:30-35 (False Justice damage retag)
      mixin/MixinLivingEntity.java:105-110 (False Justice damage retag)
      handlers/SuperAddonHandler.java:117-133 (isTheBlessedOne / isOKOne)
      handlers/AddonEventHandler.java:264,527-529,573-577,818-819 (The Bless effects)
      handlers/AddonEventHandler.java:1051-1072 (blessing transition drop rule)
      client/handlers/ClientEventHandler.java:45-55 (ICursed/IBlessed tooltip border)
      mixin/legacy/MixinEventHandler.java:29-54 (IBlessed tooltip text transition)
      api/items/IBlessed.java:3-4
      registries/EnigmaticAddonItems.java:75,128,131,136,209,227-230

Fabric port:
    src/main/java/dev/prominence/enigmaticaddons/{EnigmaticAddons,BlessAmplifier,
      FalseJustice,SacredCrystal,TheBless,BlessRing,AddonCrafting}.java
    plus the port's runtime handlers/mixins.

Outcomes are computed from parsed constants/rules rather than only checking
for source substrings. Assertions fail on regressions; a passing source check
does not replace live gameplay verification.
"""

from pathlib import Path
import os
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/dev/prominence/enigmaticaddons"
RESOURCES = ROOT / "src/main/resources"
UPSTREAM_ROOT = Path(
    os.environ.get(
        "ENIGMATIC_ADDONS_UPSTREAM",
        "G:/projects/enigmatic-addons-upstream-reference",
    )
)
UPSTREAM_JAVA = UPSTREAM_ROOT / "src/main/java/auviotre/enigmatic/addon"


def read_port(name):
    return (JAVA / name).read_text(encoding="utf-8")


def read_upstream(relative):
    return (UPSTREAM_JAVA / relative).read_text(encoding="utf-8")


def method_body(source, signature):
    start = source.find(signature)
    assert start != -1, f"missing method: {signature}"
    body_start = source.find("{", start)
    depth = 0
    for index in range(body_start, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[body_start + 1 : index]
    raise AssertionError(f"unterminated method: {signature}")


REGISTRATION = read_port("EnigmaticAddons.java")
BLESS_RING = read_port("BlessRing.java")
ADDON_CRAFTING = read_port("AddonCrafting.java")
PORT_CLASSES = {
    name: read_port(f"{name}.java")
    for name in ("BlessAmplifier", "FalseJustice", "SacredCrystal", "TheBless")
}

UPSTREAM_REGISTRY = read_upstream("registries/EnigmaticAddonItems.java")
UPSTREAM_BLESS_AMPLIFIER = read_upstream("contents/items/BlessAmplifier.java")
UPSTREAM_RECIPE = read_upstream("contents/crafting/EnchantmentAmplifierRecipe.java")
UPSTREAM_FALSE_JUSTICE = read_upstream("contents/items/FalseJustice.java")
UPSTREAM_SACRED_CRYSTAL = read_upstream("contents/items/SacredCrystal.java")
UPSTREAM_THE_BLESS = read_upstream("contents/items/TheBless.java")
UPSTREAM_MIXIN_PLAYER = read_upstream("mixin/MixinPlayer.java")
UPSTREAM_MIXIN_LIVING = read_upstream("mixin/MixinLivingEntity.java")
UPSTREAM_SUPER = read_upstream("handlers/SuperAddonHandler.java")
UPSTREAM_HANDLER = read_upstream("handlers/AddonEventHandler.java")
UPSTREAM_CLIENT_HANDLER = read_upstream("client/handlers/ClientEventHandler.java")
UPSTREAM_TOOLTIP_MIXIN = read_upstream("mixin/legacy/MixinEventHandler.java")


ITEMS = {
    "BLESS_AMPLIFIER": {
        "id": "bless_amplifier",
        "port_class": "BlessAmplifier",
        "upstream_class": "BlessAmplifier",
        "upstream_source": UPSTREAM_BLESS_AMPLIFIER,
    },
    "FALSE_JUSTICE": {
        "id": "false_justice",
        "port_class": "FalseJustice",
        "upstream_class": "FalseJustice",
        "upstream_source": UPSTREAM_FALSE_JUSTICE,
    },
    "SACRED_CRYSTAL": {
        "id": "sacred_crystal",
        "port_class": "SacredCrystal",
        "upstream_class": "SacredCrystal",
        "upstream_source": UPSTREAM_SACRED_CRYSTAL,
    },
    "THE_BLESS": {
        "id": "the_bless",
        "port_class": "TheBless",
        "upstream_class": "TheBless",
        "upstream_source": UPSTREAM_THE_BLESS,
    },
}


def port_declaration(field):
    prefix = f"public static final Item {field} = "
    start = REGISTRATION.find(prefix)
    assert start != -1, f"missing port item declaration for {field}"
    end = REGISTRATION.find(";", start)
    return REGISTRATION[start + len(prefix) : end].strip()


def declaration_class(expr):
    match = re.match(r"new\s+(\w+)\s*\(", expr)
    assert match, f"unrecognised item constructor: {expr}"
    return match.group(1)


def implemented_interfaces(source):
    match = re.search(
        r"\bclass\s+\w+[^{]*?\bimplements\s+([^{]+)\{", source, re.DOTALL
    )
    if not match:
        return set()
    return {part.strip() for part in match.group(1).split(",") if part.strip()}


def port_markers(field):
    expr = port_declaration(field)
    cls = declaration_class(expr)
    if cls not in PORT_CLASSES:
        # A plain `new Item(...)` registration has none of the item markers.
        return set()
    return implemented_interfaces(PORT_CLASSES[cls])


def upstream_markers(field):
    return implemented_interfaces(ITEMS[field]["upstream_source"])


def item_properties(expr, source):
    combined = expr + "\n" + source
    stacks = 1 if ".stacksTo(1)" in combined else 64
    rarity = re.search(r"Rarity\.([A-Z]+)", combined)
    return {
        "stacks": stacks,
        "rarity": rarity.group(1) if rarity else "COMMON",
        "fire_resistant": ".fireResistant()" in combined,
    }


def upstream_properties(field):
    spec = ITEMS[field]
    return item_properties(
        f"new {spec['upstream_class']}()", spec["upstream_source"]
    )


def port_properties(field):
    expr = port_declaration(field)
    cls = declaration_class(expr)
    source = PORT_CLASSES.get(cls, "")
    return item_properties(expr, source)


def is_blessed_one(has_bless_ring, is_cursed_one):
    # Upstream SuperAddonHandler.isTheBlessedOne:
    #   hasBlessRing(player) && !isTheCursedOne(player)
    return has_bless_ring and not is_cursed_one


def upstream_can_use_as_blessed(field, has_bless_ring, is_cursed_one):
    # ClientEventHandler.java:50-53 and MixinEventHandler.java:36-48:
    # only ICursed+IBlessed items receive the blessed-one transition.
    markers = upstream_markers(field)
    return (
        "ICursed" in markers
        and "IBlessed" in markers
        and is_blessed_one(has_bless_ring, is_cursed_one)
    )


def port_can_use_as_blessed(field, has_bless_ring, is_cursed_one):
    markers = port_markers(field)
    return (
        "ICursed" in markers
        and "IBlessed" in markers
        and is_blessed_one(has_bless_ring, is_cursed_one)
    )


def upstream_dropped_after_blessing(field):
    # AddonEventHandler.java:1067 drops pure ICursed items during the
    # Cursed One -> Blessed One transition, preserving ICursed+IBlessed.
    markers = upstream_markers(field)
    return "ICursed" in markers and "IBlessed" not in markers


def port_dropped_after_blessing(field):
    markers = port_markers(field)
    return "ICursed" in markers and "IBlessed" not in markers


def runtime_java_sources():
    excluded = {"EnigmaticAddons.java", "AddonDiagnostics.java"}
    return [
        (path.name, path.read_text(encoding="utf-8"))
        for path in JAVA.rglob("*.java")
        if path.name not in excluded
    ]


def port_has_false_justice_damage_retag():
    for name, source in runtime_java_sources():
        if "FalseJustice.java" in name:
            continue
        if (
            ("FALSE_JUSTICE" in source or '"false_justice"' in source)
            and "isTheCursedOne" in source
            and "DamageSource" in source
        ):
            return True
    return False


def false_justice_damage(is_cursed_one, has_false_justice, original):
    # Upstream MixinPlayer.java:30-33 / MixinLivingEntity.java:105-109.
    if is_cursed_one and has_false_justice:
        return "enigmaticaddons:false_justice"
    return original


def port_false_justice_damage(is_cursed_one, has_false_justice, original):
    if (
        port_has_false_justice_damage_retag()
        and is_cursed_one
        and has_false_justice
    ):
        return "enigmaticaddons:false_justice"
    return original


def parse_port_amplifier_recipe():
    body = method_body(
        ADDON_CRAFTING,
        "private static ItemStack amplify(CraftingContainer grid) {",
    )
    limit = re.search(
        r"int limit = \(maxLevel \* (\d+) \+ (\d+)\) / (\d+);", body
    )
    condition = re.search(
        r"if \(maxLevel > (\d+) && level < limit\)", body
    )
    update = re.search(r"Math\.min\(level \* (\d+), limit\)", body)
    assert limit and condition and update, "cannot parse Amplifying recipe"
    return {
        "limit_mul": int(limit.group(1)),
        "limit_add": int(limit.group(2)),
        "limit_div": int(limit.group(3)),
        "min_max_level": int(condition.group(1)),
        "level_mul": int(update.group(1)),
    }


def port_amplify_outcome(enchantments, amplifiers=1, target_enchanted=True):
    params = parse_port_amplifier_recipe()
    if amplifiers != 1 or not target_enchanted:
        return None
    result = {}
    changed = False
    for name, (level, max_level) in enchantments.items():
        limit = (
            max_level * params["limit_mul"] + params["limit_add"]
        ) // params["limit_div"]
        new_level = level
        if max_level > params["min_max_level"] and level < limit:
            new_level = min(level * params["level_mul"], limit)
            changed = True
        result[name] = new_level
    return result if changed else None


def upstream_boost_outcome(enchantments):
    # Upstream EnchantmentAmplifierRecipe.boost with default amplifyMode=true.
    result = {}
    for name, (level, max_level) in enchantments.items():
        limit = -(-max_level * 3 // 2)  # Mth.ceil(maxLevel * 1.5)
        if max_level > 1 and limit > level:
            result[name] = min(level * 2, limit)
        else:
            result[name] = level
    return result


class RegistrationAndPropertiesTest(unittest.TestCase):
    def test_upstream_and_port_register_all_four_ids(self):
        for field, spec in ITEMS.items():
            with self.subTest(item_id=spec["id"]):
                self.assertIn(
                    f'this.register("{spec["id"]}", {spec["upstream_class"]}::new);',
                    UPSTREAM_REGISTRY,
                    "upstream registration link",
                )
                self.assertRegex(
                    REGISTRATION,
                    rf'registerItem\("{spec["id"]}", {field}\)',
                )

    def test_three_common_items_are_registered_from_their_local_classes(self):
        for field in ("BLESS_AMPLIFIER", "FALSE_JUSTICE", "SACRED_CRYSTAL"):
            with self.subTest(field=field):
                cls = declaration_class(port_declaration(field))
                self.assertEqual(cls, ITEMS[field]["port_class"])

    def test_the_bless_uses_the_bless_item_class_like_upstream(self):
        cls = declaration_class(port_declaration("THE_BLESS"))
        self.assertEqual(
            cls,
            "TheBless",
            "upstream registers TheBless::new, but port registers a plain Item",
        )

    def test_item_stack_rarity_and_fire_properties_match_upstream(self):
        for field in ITEMS:
            with self.subTest(field=field):
                self.assertEqual(
                    port_properties(field),
                    upstream_properties(field),
                    f"{field} item properties differ from upstream",
                )

    def test_bless_amplifier_and_false_justice_are_epic_single_stack(self):
        for field in ("BLESS_AMPLIFIER", "FALSE_JUSTICE"):
            props = port_properties(field)
            self.assertEqual(props["stacks"], 1)
            self.assertEqual(props["rarity"], "EPIC")

    def test_sacred_crystal_is_rare_and_keeps_default_stack_size(self):
        props = port_properties("SACRED_CRYSTAL")
        self.assertEqual(props["stacks"], 64)
        self.assertEqual(props["rarity"], "RARE")
        self.assertFalse(props["fire_resistant"])


class UsableCurseBlessingTransitionTest(unittest.TestCase):
    def test_bless_ring_is_blessed_predicate_matches_upstream_truth_table(self):
        # Upstream SuperAddonHandler.java:117-127 and BlessRing.java:canEquip.
        self.assertIn(
            "return hasBlessRing(player) && !SuperpositionHandler.isTheCursedOne(player);",
            UPSTREAM_SUPER,
        )
        body = method_body(
            BLESS_RING, "public static boolean isBlessed(Player player) {"
        )
        self.assertRegex(
            body,
            r"SuperpositionHandler\.hasCurio\(player, EnigmaticAddons\.BLESS_RING\)"
            r"\s*&&\s*!SuperpositionHandler\.isTheCursedOne\(player\)",
        )
        for has_ring in (False, True):
            for cursed in (False, True):
                expected = has_ring and not cursed
                with self.subTest(has_ring=has_ring, cursed=cursed):
                    self.assertEqual(is_blessed_one(has_ring, cursed), expected)

    def test_marker_interfaces_match_upstream_transition_roles(self):
        for field in ITEMS:
            with self.subTest(field=field):
                self.assertEqual(
                    port_markers(field),
                    upstream_markers(field),
                    f"{field} ICursed/IBlessed markers differ from upstream",
                )

    def test_blessed_one_can_use_iblessed_items_only_when_blessed(self):
        # Upstream ClientEventHandler.java:50-55 and MixinEventHandler.java:29-54.
        self.assertIn("item instanceof IBlessed", UPSTREAM_CLIENT_HANDLER)
        self.assertIn("SuperAddonHandler.isTheBlessedOne", UPSTREAM_CLIENT_HANDLER)
        for field in ITEMS:
            for has_ring, cursed in [(True, False), (True, True), (False, False)]:
                expected = upstream_can_use_as_blessed(field, has_ring, cursed)
                with self.subTest(
                    field=field, has_ring=has_ring, cursed=cursed
                ):
                    self.assertEqual(
                        port_can_use_as_blessed(field, has_ring, cursed),
                        expected,
                        f"{field} blessing usability transition diverges",
                    )

    def test_blessing_transition_drop_rule_preserves_iblessed_items(self):
        # AddonEventHandler.java:1067.
        self.assertIn(
            "instanceof ICursed iCursed && !(iCursed instanceof IBlessed)",
            UPSTREAM_HANDLER,
        )
        for field in ITEMS:
            with self.subTest(field=field):
                self.assertEqual(
                    port_dropped_after_blessing(field),
                    upstream_dropped_after_blessing(field),
                    f"{field} is dropped during the blessing transition differently",
                )

    def test_curse_only_false_justice_remains_cursed_compatible(self):
        self.assertEqual(upstream_markers("FALSE_JUSTICE"), {"ICursed"})
        self.assertEqual(port_markers("FALSE_JUSTICE"), {"ICursed"})
        self.assertFalse(
            upstream_can_use_as_blessed("FALSE_JUSTICE", True, False)
        )
        self.assertFalse(port_can_use_as_blessed("FALSE_JUSTICE", True, False))


class BlessAmplifierEffectTest(unittest.TestCase):
    def test_default_amplifier_boost_matches_upstream_recipe_outcomes(self):
        self.assertIn(
            "Mth.ceil(enchantment.getMaxLevel() * 1.5)", UPSTREAM_RECIPE
        )
        self.assertIn("Math.min(integer * 2, maxLevel)", UPSTREAM_RECIPE)
        cases = {
            "sharpness_V": ({"sharpness": (5, 5)}, {"sharpness": 8}),
            "unbreaking_II": ({"unbreaking": (2, 3)}, {"unbreaking": 4}),
            "efficiency_IV": ({"efficiency": (4, 5)}, {"efficiency": 8}),
            "mending_I": ({"mending": (1, 1)}, None),
            "mixed": (
                {"sharpness": (5, 5), "unbreaking": (2, 3)},
                {"sharpness": 8, "unbreaking": 4},
            ),
        }
        for name, (enchantments, expected) in cases.items():
            with self.subTest(name=name):
                upstream = upstream_boost_outcome(enchantments)
                expected_result = expected if expected is not None else {
                    k: v[0] for k, v in enchantments.items()
                }
                self.assertEqual(upstream, expected_result)
                self.assertEqual(port_amplify_outcome(enchantments), expected)

    def test_amplifier_recipe_rejects_unsafe_crafting_grids(self):
        # EnchantmentAmplifierRecipe.matches/assemble: exactly one amplifier,
        # exactly one enchanted target, and at least one boostable enchantment.
        self.assertIn(
            "amplifier != null && stackList.size() == 1", UPSTREAM_RECIPE
        )
        self.assertIn("stackList.get(0).isEnchanted()", UPSTREAM_RECIPE)
        self.assertIn(
            "if (amplifiers != 1 || !target.isEnchanted())", ADDON_CRAFTING
        )
        self.assertIsNone(
            port_amplify_outcome({"sharpness": (5, 5)}, amplifiers=2)
        )
        self.assertIsNone(
            port_amplify_outcome(
                {"sharpness": (5, 5)}, amplifiers=1, target_enchanted=False
            )
        )
        self.assertIsNone(
            port_amplify_outcome({"mending": (1, 1)}, amplifiers=1)
        )
        self.assertIsNone(
            port_amplify_outcome({"sharpness": (8, 5)}, amplifiers=1)
        )

    def test_amplifier_tooltip_and_rarity_sources_match_upstream(self):
        for key in (
            "tooltip.enigmaticaddons.blessAmplifier1",
            "tooltip.enigmaticaddons.blessAmplifier2",
            "tooltip.enigmaticaddons.blessAmplifier3",
        ):
            self.assertIn(key, UPSTREAM_BLESS_AMPLIFIER)
            self.assertIn(key, PORT_CLASSES["BlessAmplifier"])
        self.assertIn(
            "getDefaultProperties().stacksTo(1).rarity(Rarity.EPIC)",
            PORT_CLASSES["BlessAmplifier"],
        )


class FalseJusticeEffectTest(unittest.TestCase):
    def test_false_justice_retags_damage_only_for_cursed_one_carrying_it(self):
        self.assertIn(
            "SuperpositionHandler.isTheCursedOne(player) && "
            "SuperpositionHandler.hasItem(player, EnigmaticAddonItems.FALSE_JUSTICE)",
            UPSTREAM_MIXIN_PLAYER,
        )
        self.assertIn(
            "SuperpositionHandler.isTheCursedOne(player) && "
            "SuperpositionHandler.hasItem(player, EnigmaticAddonItems.FALSE_JUSTICE)",
            UPSTREAM_MIXIN_LIVING,
        )
        for cursed, carried in ((True, True), (True, False), (False, True)):
            with self.subTest(cursed=cursed, carried=carried):
                expected = false_justice_damage(cursed, carried, "minecraft:mob_attack")
                actual = port_false_justice_damage(
                    cursed, carried, "minecraft:mob_attack"
                )
                self.assertEqual(
                    actual,
                    expected,
                    "port does not retag False Justice damage like upstream "
                    "MixinPlayer.hurtMix/MixinLivingEntity.hurtMix",
                )

    def test_false_justice_safe_conditions_keep_original_damage_source(self):
        original = "minecraft:player_attack"
        self.assertEqual(false_justice_damage(True, False, original), original)
        self.assertEqual(false_justice_damage(False, True, original), original)
        self.assertEqual(port_false_justice_damage(True, False, original), original)
        self.assertEqual(port_false_justice_damage(False, True, original), original)

    def test_false_justice_is_always_foil(self):
        self.assertRegex(
            PORT_CLASSES["FalseJustice"],
            r"public boolean isFoil\(ItemStack stack\) \{\s*return true;\s*\}",
        )
        self.assertRegex(
            UPSTREAM_FALSE_JUSTICE,
            r"public boolean isFoil\(ItemStack itemStack\) \{\s*return true;\s*\}",
        )

    def test_false_justice_damage_type_resource_matches_upstream(self):
        upstream_path = (
            UPSTREAM_ROOT / "src/main/resources/data/enigmaticaddons/damage_type/false_justice.json"
        )
        port_path = RESOURCES / "data/enigmaticaddons/damage_type/false_justice.json"
        self.assertEqual(
            port_path.read_text(encoding="utf-8"),
            upstream_path.read_text(encoding="utf-8"),
        )


class SacredCrystalEffectTest(unittest.TestCase):
    def test_sacred_crystal_has_only_curse_blessing_markers_and_tooltip(self):
        self.assertEqual(upstream_markers("SACRED_CRYSTAL"), {"ICursed", "IBlessed"})
        self.assertEqual(port_markers("SACRED_CRYSTAL"), {"ICursed", "IBlessed"})
        for method in ("public boolean isFoil(", "public InteractionResultHolder<ItemStack> use("):
            self.assertNotIn(method, UPSTREAM_SACRED_CRYSTAL)
            self.assertNotIn(method, PORT_CLASSES["SacredCrystal"])
        self.assertIn(
            "ItemLoreHelper.indicateCursedOnesOnly(lines)",
            PORT_CLASSES["SacredCrystal"],
        )

    def test_sacred_crystal_safe_default_outcomes(self):
        # No override means vanilla defaults: not foil and no use interaction.
        port = PORT_CLASSES["SacredCrystal"]
        upstream = UPSTREAM_SACRED_CRYSTAL
        self.assertEqual("isFoil" in port, "isFoil" in upstream)
        self.assertEqual("use(" in port, "use(" in upstream)
        self.assertFalse("isFoil" in port)
        self.assertFalse("use(" in port)


class TheBlessEffectTest(unittest.TestCase):
    def test_the_bless_helpers_are_backed_by_registered_rings(self):
        helper = PORT_CLASSES["TheBless"]
        for method, expected_field in (
            ("public static boolean hasBlessRing(ServerPlayer player) {", "BLESS_RING"),
            ("public static boolean hasBrokenRing(ServerPlayer player) {", "BROKEN_RING"),
        ):
            with self.subTest(method=method):
                body = method_body(helper, method)
                match = re.search(
                    r"SuperpositionHandler\.hasCurio\(player, EnigmaticAddons\.(\w+)\)",
                    body,
                )
                self.assertIsNotNone(match)
                self.assertEqual(match.group(1), expected_field)
                self.assertIn(
                    f'registerTrinket("{expected_field.lower()}", {expected_field});',
                    REGISTRATION,
                )

    def test_the_bless_use_and_hurt_enemy_effects_are_implemented(self):
        # Upstream TheBless.java:81-92,94-120 and AddonEventHandler.java:264,
        # 527-529,573-577,818-819 define real item/handler effects.
        self.assertIn("public boolean hurtEnemy(", UPSTREAM_THE_BLESS)
        self.assertIn("public InteractionResultHolder<ItemStack> use(", UPSTREAM_THE_BLESS)
        self.assertIn("target.setSecondsOnFire(10);", UPSTREAM_THE_BLESS)
        self.assertIn("attacker.getRandom().nextInt(5) == 0", UPSTREAM_THE_BLESS)
        self.assertIn("target.addEffect(new MobEffectInstance(EnigmaticAddonEffects.ICHOR_CORROSION_EFFECT, 100), attacker);", UPSTREAM_THE_BLESS)
        self.assertIn("if (effect.getEffect().isBeneficial()) target.removeEffect(effect.getEffect());", UPSTREAM_THE_BLESS)
        self.assertIn("if (SuperpositionHandler.hasItem(player, THE_BLESS)) player.clearFire();", UPSTREAM_HANDLER)
        self.assertIn("player.invulnerableTime = TheBless.invulnerableTime.getValue();", UPSTREAM_HANDLER)

        port_source = PORT_CLASSES["TheBless"]
        port_decl = port_declaration("THE_BLESS")
        has_effect = (
            "hurtEnemy" in port_source
            or "public InteractionResultHolder<ItemStack> use(" in port_source
            or "hurtEnemy" in port_decl
        )
        self.assertTrue(
            has_effect,
            "port THE_BLESS is a plain Item and TheBless.java is only a ring "
            "helper; upstream The Bless hurtEnemy/use/invulnerability/fire "
            "clear effects are absent",
        )

    def test_the_bless_use_recovery_and_blocking_outcomes(self):
        # Upstream TheBless.use:
        #   broken ring -> recover owned soul crystals (or pass if none nearby)
        #   not OK (ring/cursed) -> pass
        #   main hand with blocking offhand -> pass
        #   otherwise -> TheAcknowledgment.use
        self.assertIn(
            "if (SuperpositionHandler.hasCurio(player, EnigmaticAddonItems.BROKEN_RING))",
            UPSTREAM_THE_BLESS,
        )
        self.assertIn(
            "player.getBoundingBox().inflate(4)", UPSTREAM_THE_BLESS
        )
        self.assertIn("player.getUUID().equals(entity.getOwnerId())", UPSTREAM_THE_BLESS)
        self.assertIn("} else if (!SuperAddonHandler.isOKOne(player)) {", UPSTREAM_THE_BLESS)
        self.assertIn("UseAnim.BLOCK", UPSTREAM_THE_BLESS)
        self.assertIn("super.use(world, player, hand)", UPSTREAM_THE_BLESS)

        def use_outcome(has_broken_ring, crystal_nearby, is_ok, main_hand, offhand_blocks):
            if has_broken_ring:
                return "recover" if crystal_nearby else "pass"
            if not is_ok:
                return "pass"
            if main_hand and offhand_blocks:
                return "pass"
            return "super_use"

        self.assertEqual(use_outcome(True, True, False, True, False), "recover")
        self.assertEqual(use_outcome(True, False, True, True, False), "pass")
        self.assertEqual(use_outcome(False, False, False, True, False), "pass")
        self.assertEqual(use_outcome(False, False, True, True, True), "pass")
        self.assertEqual(use_outcome(False, False, True, True, False), "super_use")

    def test_the_bless_declares_upstream_weapon_stats(self):
        # Upstream TheBless.java:39-53.
        self.assertIn('getDouble("AttackDamage", 6.0)', UPSTREAM_THE_BLESS)
        self.assertIn('getDouble("AttackSpeed", -1.6)', UPSTREAM_THE_BLESS)
        self.assertIn('getInt("InvulnerableTime", 40)', UPSTREAM_THE_BLESS)
        self.assertIn("setAllowAllEnchantments(true)", UPSTREAM_THE_BLESS)
        for stat in ("AttackDamage", "AttackSpeed", "InvulnerableTime"):
            with self.subTest(stat=stat):
                self.assertIn(
                    stat,
                    PORT_CLASSES["TheBless"],
                    f"TheBless {stat} stat/config is missing from the port",
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
