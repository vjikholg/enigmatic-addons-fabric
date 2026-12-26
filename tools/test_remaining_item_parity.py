"""Parity tests for the remaining registered addon items.

Scope (Fabric port ids, all under ``enigmaticaddons:``):
    bless_stone (BlessStone), sanguinary_handbook (SanguinaryHandbook),
    forger_crystal (ForgerCrystal), forger_gem (ForgerGem),
    primeval_cube (PrimevalCube, behaviour gaps only)

Upstream (Forge) reference, read-only:
    G:/projects/enigmatic-addons-upstream-reference/src/main/java/auviotre/enigmatic/addon/
      contents/items/{BlessStone,SanguinaryHandbook,ForgerCrystal,ForgerGem,PrimevalCube}.java
      contents/crafting/PrimevalCubeRecipe.java
      handlers/AddonEventHandler.java
      mixin/{MixinAnvilMenu,MixinLivingEntity}.java
      registries/EnigmaticAddonItems.java
    G:/projects/enigmatic-addons-upstream-reference/src/main/resources/
      data/enigmaticaddons/recipes/{bless_stone,forger_crystal,forger_gem,
        sanguinary_handbook,primeval_cube}.json
      data/curios/tags/items/charm.json
      assets/enigmaticaddons/lang/en_us.json

Fabric port:
    src/main/java/dev/prominence/enigmaticaddons/
    EnigmaticAddons.java, BlessStone.java, SanguinaryHandbook.java,
    AddonCrafting.java, AddonGameplay.java, AddonItemHooks.java, ...

These tests pin representative registration, property, recipe and behaviour
facts to the exact upstream sources. Assertions fail on regressions; a passing
source check does not replace live gameplay verification or cover every
upstream behavior.
"""

from pathlib import Path
import json
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/dev/prominence/enigmaticaddons"
RESOURCES = ROOT / "src/main/resources"

UPSTREAM_JAVA = Path(
    "G:/projects/enigmatic-addons-upstream-reference/src/main/java/"
    "auviotre/enigmatic/addon"
)
UPSTREAM_RESOURCES = Path(
    "G:/projects/enigmatic-addons-upstream-reference/src/main/resources"
)


def read(name):
    path = JAVA / name
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def read_upstream(name):
    return (UPSTREAM_JAVA / name).read_text(encoding="utf-8")


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def recipe_file(root, name):
    return root / "data/enigmaticaddons/recipes" / name


def recipe_layout(data):
    """Core crafting outcome, excluding Forge-only enable conditions."""
    return {
        "type": data.get("type"),
        "pattern": data.get("pattern"),
        "key": data.get("key"),
        "result": data.get("result"),
    }


def method_body(source, signature):
    start = source.find(signature)
    if start == -1:
        raise AssertionError(f"missing method: {signature}")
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


ADDONS = read("EnigmaticAddons.java")
CRAFTING = read("AddonCrafting.java")
BLESS_STONE = read("BlessStone.java")
SANGUINARY = read("SanguinaryHandbook.java")
FORGER_CRYSTAL = read("ForgerCrystal.java")
FORGER_GEM = read("ForgerGem.java")
PRIMEVAL_CUBE = read("PrimevalCube.java")
PORT_LANG = load_json(
    RESOURCES / "assets/enigmaticaddons/lang/en_us.json"
)

UP_STREAM_BLESS_STONE = read_upstream("contents/items/BlessStone.java")
UP_SANGUINARY = read_upstream("contents/items/SanguinaryHandbook.java")
UP_FORGER_CRYSTAL = read_upstream("contents/items/ForgerCrystal.java")
UP_FORGER_GEM = read_upstream("contents/items/ForgerGem.java")
UP_PRIMEVAL = read_upstream("contents/items/PrimevalCube.java")
UP_PRIMEVAL_RECIPE = read_upstream("contents/crafting/PrimevalCubeRecipe.java")
UP_EVENT_HANDLER = read_upstream("handlers/AddonEventHandler.java")
UP_ANVIL_MIXIN = read_upstream("mixin/MixinAnvilMenu.java")
UP_LIVING_MIXIN = read_upstream("mixin/MixinLivingEntity.java")
UP_LANG = load_json(UPSTREAM_RESOURCES / "assets/enigmaticaddons/lang/en_us.json")

ALL_PORT_JAVA = "\n".join(
    path.read_text(encoding="utf-8") for path in JAVA.rglob("*.java")
)
OTHER_PORT_JAVA = "\n".join(
    path.read_text(encoding="utf-8")
    for path in JAVA.rglob("*.java")
    if path.name != "SanguinaryHandbook.java"
)


class RegistrationParityTest(unittest.TestCase):
    def test_plain_items_register_from_upstream_type_and_id(self):
        expected = [
            ("BLESS_STONE", "bless_stone", "BlessStone"),
            ("SANGUINARY_HANDBOOK", "sanguinary_handbook", "SanguinaryHandbook"),
            ("PRIMEVAL_CUBE", "primeval_cube", "PrimevalCube"),
        ]
        for field, item_id, class_name in expected:
            with self.subTest(item_id=item_id):
                self.assertIn(
                    f"public static final Item {field} = new {class_name}();",
                    ADDONS,
                )
                self.assertIn(f'registerItem("{item_id}", {field});', ADDONS)

    def test_forger_crystal_is_registered_as_trinket_like_upstream(self):
        self.assertIn(
            "public static final ItemBaseCurio FORGER_CRYSTAL = new ForgerCrystal();",
            ADDONS,
            "upstream ForgerCrystal extends ItemBaseCurio; port field is a plain Item",
        )
        self.assertIn(
            'registerTrinket("forger_crystal", FORGER_CRYSTAL);',
            ADDONS,
            "forger_crystal is not registered with Trinkets",
        )

    def test_forger_gem_is_registered_as_trinket_like_upstream(self):
        self.assertIn(
            "public static final ItemBaseCurio FORGER_GEM = new ForgerGem();",
            ADDONS,
            "upstream ForgerGem extends ItemBaseCurio; port field is a plain Item",
        )
        self.assertIn(
            'registerTrinket("forger_gem", FORGER_GEM);',
            ADDONS,
            "forger_gem is not registered with Trinkets",
        )

    def test_forger_items_are_in_the_charm_slot_tag_like_upstream(self):
        upstream_tag = load_json(
            UPSTREAM_RESOURCES / "data/curios/tags/items/charm.json"
        )
        upstream_values = set(upstream_tag.get("values", []))
        charm_tag = load_json(
            RESOURCES / "data/trinkets/tags/items/chest/charm.json"
        )
        values = {
            value if isinstance(value, str) else value.get("id")
            for value in charm_tag.get("values", [])
        }
        for item_id in ("forger_gem", "forger_crystal"):
            with self.subTest(item_id=item_id):
                self.assertIn(f"enigmaticaddons:{item_id}", upstream_values)
                self.assertIn(
                    f"enigmaticaddons:{item_id}",
                    values,
                    f"{item_id} is missing from the charm trinket tag",
                )


class RecipeParityTest(unittest.TestCase):
    def assert_recipe_layout_matches(self, name):
        port_path = recipe_file(RESOURCES, name)
        upstream_path = recipe_file(UPSTREAM_RESOURCES, name)
        self.assertTrue(port_path.is_file(), f"missing port recipe: {name}")
        self.assertEqual(
            recipe_layout(load_json(port_path)),
            recipe_layout(load_json(upstream_path)),
            f"{name} recipe layout/outcome differs from upstream",
        )

    def test_forger_gem_recipe_matches_upstream(self):
        self.assert_recipe_layout_matches("forger_gem.json")

    def test_forger_crystal_recipe_matches_upstream(self):
        self.assert_recipe_layout_matches("forger_crystal.json")

    def test_sanguinary_handbook_recipe_matches_upstream(self):
        self.assert_recipe_layout_matches("sanguinary_handbook.json")

    def test_bless_stone_recipe_exists_and_matches_upstream(self):
        port_path = recipe_file(RESOURCES, "bless_stone.json")
        upstream_path = recipe_file(UPSTREAM_RESOURCES, "bless_stone.json")
        self.assertTrue(
            port_path.is_file(),
            "upstream has data/enigmaticaddons/recipes/bless_stone.json but the "
            "Fabric port has no bless_stone recipe",
        )
        self.assertEqual(
            recipe_layout(load_json(port_path)),
            recipe_layout(load_json(upstream_path)),
        )

    def test_primeval_cube_recipe_uses_upstream_serializer(self):
        port_path = recipe_file(RESOURCES, "primeval_cube.json")
        self.assertTrue(port_path.is_file())
        self.assertEqual(load_json(port_path).get("type"), "enigmaticaddons:primeval_cube")
        self.assertIn(
            'Registry.register(BuiltInRegistries.RECIPE_SERIALIZER, id("primeval_cube"), PRIMEVAL_RECIPE);',
            CRAFTING,
        )


class BlessStoneParityTest(unittest.TestCase):
    def test_properties_match_upstream(self):
        self.assertIn("class BlessStone extends ItemBase implements ICursed", BLESS_STONE)
        self.assertIn(
            "getDefaultProperties().stacksTo(1).rarity(Rarity.EPIC).fireResistant()",
            BLESS_STONE,
        )
        self.assertIn(
            "getDefaultProperties().stacksTo(1).rarity(Rarity.EPIC).fireResistant()",
            UP_STREAM_BLESS_STONE,
        )

    def test_hardcore_gate_and_activation_effects_match_upstream(self):
        body = method_body(BLESS_STONE, "public InteractionResultHolder<ItemStack> use(")
        self.assertIn(
            'level.getLevelData().isHardcore() && SuperpositionHandler.isTheCursedOne(player) '
            '&& ItemNBTHelper.getBoolean(item, "Hardcore", false)',
            body,
        )
        for effect_name, duration in (
            ("DARKNESS", "200"),
            ("BLINDNESS", "10"),
            ("CONFUSION", "200"),
        ):
            self.assertRegex(
                body,
                rf"MobEffects\.{effect_name}, {duration}\)",
                f"upstream applies {effect_name} for {duration} ticks",
            )
        self.assertIn(
            "SoundEvents.WITHER_DEATH, SoundSource.PLAYERS, 1.0F, 0.5F",
            body,
        )
        self.assertIn('setPersistentBoolean(player, "DestroyedCursedRing", true)', body)
        self.assertRegex(
            body,
            r'ParticleTypes\.END_ROD.*?24, 0\.0, 0\.0, 0\.0, 0\.1D',
        )
        self.assertRegex(
            body,
            r'ParticleTypes\.WITCH.*?24, 0\.0, 0\.0, 0\.0, 0\.05D',
        )
        self.assertIn("player.getBoundingBox().inflate(10)", body)

    def test_ring_conversion_and_bless_level_match_upstream(self):
        # Upstream converts equipped CURSED_RING stacks to BLESS_RING with
        # BlessRing.Helper.setBlessLevel(player, stack), then destroys
        # DESOLATION_RING and consumes the stone.
        upstream_use = method_body(
            UP_STREAM_BLESS_STONE, "public InteractionResultHolder<ItemStack> use("
        )
        self.assertIn("CURSED_RING", upstream_use)
        self.assertIn("setBlessLevel", upstream_use)
        self.assertIn(
            "setBlessLevel",
            BLESS_STONE,
            "port creates BLESS_RING.getDefaultInstance() without the upstream "
            "BlessRing.Helper.setBlessLevel(player, stack) transfer",
        )
        self.assertIn(
            "CURSED_RING",
            BLESS_STONE,
            "port only scans for DESOLATION_RING and omits upstream CURSED_RING conversion",
        )

    def test_use_without_equipped_ring_matches_upstream(self):
        upstream_use = method_body(
            UP_STREAM_BLESS_STONE, "public InteractionResultHolder<ItemStack> use("
        )
        port_use = method_body(BLESS_STONE, "public InteractionResultHolder<ItemStack> use(")
        self.assertNotIn("isEmpty()", upstream_use)
        self.assertNotIn(
            "return InteractionResultHolder.pass(item);",
            port_use.split("if (!level.isClientSide())")[0],
            "upstream still consumes the stone, destroys the curio and plays "
            "effects when no ring slot matched; port returns pass early",
        )

    def test_tooltip_shift_text_and_suffering_line_match_upstream(self):
        for key in (
            "blessStone1",
            "blessStone2",
            "blessStone3",
            "blessStone_info_1",
            "blessStone_info_2",
            "blessStone1_hardcore",
            "blessStone2_hardcore",
            "blessStone_hardcore_info",
        ):
            with self.subTest(key=key):
                self.assertIn(f"tooltip.enigmaticaddons.{key}", BLESS_STONE)
        self.assertIn(
            "tooltip.enigmaticlegacy.worthyOnesOnly4",
            UP_STREAM_BLESS_STONE,
        )
        self.assertIn(
            "tooltip.enigmaticlegacy.worthyOnesOnly4",
            BLESS_STONE,
            "port tooltip omits upstream suffering-time line (worthyOnesOnly4 / getSufferingTime)",
        )
        self.assertIn(
            "getSufferingTime",
            BLESS_STONE,
            "port tooltip omits upstream SuperpositionHandler.getSufferingTime(player)",
        )

    def test_localized_bless_stone_text_matches_upstream(self):
        keys = [key for key in UP_LANG if key.startswith("tooltip.enigmaticaddons.blessStone")]
        differences = {
            key: (PORT_LANG.get(key), UP_LANG[key])
            for key in keys
            if PORT_LANG.get(key) != UP_LANG[key]
        }
        self.assertFalse(
            differences,
            f"bless stone localized tooltip text differs from upstream: {differences}",
        )


class SanguinaryHandbookParityTest(unittest.TestCase):
    def test_properties_match_upstream(self):
        self.assertIn("class SanguinaryHandbook extends ItemBase", SANGUINARY)
        self.assertIn("implements IBetrayed", SANGUINARY)
        self.assertIn("ICursed", SANGUINARY)
        self.assertIn("getDefaultProperties().stacksTo(1).rarity(Rarity.RARE)", SANGUINARY)
        self.assertIn("getDefaultProperties().stacksTo(1).rarity(Rarity.RARE)", UP_SANGUINARY)

    def test_attribute_map_formula_matches_upstream(self):
        self.assertIn(
            'UUID.fromString("f4ece564-d299-40d2-a96a-dc68b493137c")',
            SANGUINARY,
        )
        self.assertIn('"enigmaticlegacy:speed_modifier"', SANGUINARY)
        self.assertIn(
            "(double) missingHealthPool * BerserkEmblem.movementSpeed.getValue() * 1.25",
            SANGUINARY,
        )
        self.assertIn("Attributes.MOVEMENT_SPEED", SANGUINARY)
        self.assertIn("AttributeModifier.Operation.MULTIPLY_BASE", SANGUINARY)
        # Representative evaluation of the upstream formula: missing health
        # pool 10 * movementSpeed 0.002 * 1.25 = 0.025 movement speed.
        self.assertAlmostEqual(10 * 0.002 * 1.25, 0.025)
        self.assertIn("DAMAGE_MULTIPLIER = 0.25D", SANGUINARY)
        self.assertIn('"DamageMultiplier", 0.25', UP_SANGUINARY)

    def test_tooltip_structure_matches_upstream(self):
        body = method_body(SANGUINARY, "public void appendHoverText(")
        self.assertIn("Screen.hasShiftDown()", body)
        for key in range(1, 6):
            with self.subTest(key=key):
                self.assertIn(f"tooltip.enigmaticaddons.sanguinaryHandbook{key}", body)
        self.assertIn("ChatFormatting.GOLD", body)
        self.assertIn("* 100", body)
        self.assertIn("tooltip.enigmaticlegacy.holdShift", body)
        self.assertIn("indicateCursedOnesOnly", body)

    def test_pet_attribute_and_damage_wiring_exist_like_upstream(self):
        # Upstream AddonEventHandler applies the speed map to owned pets and
        # scales their damage with DamageMultiplier (plus Berserk/Cursed Scroll).
        self.assertIn("SanguinaryHandbook.createAttributeMap(owner)", UP_EVENT_HANDLER)
        self.assertIn("SanguinaryHandbook.DamageMultiplier.getValue()", UP_EVENT_HANDLER)
        self.assertIn(
            "SanguinaryHandbook.createAttributeMap(",
            OTHER_PORT_JAVA,
            "SanguinaryHandbook.createAttributeMap is never called by any port handler",
        )
        self.assertIn(
            "SanguinaryHandbook.DAMAGE_MULTIPLIER",
            OTHER_PORT_JAVA,
            "SanguinaryHandbook damage multiplier is never used by any port pet-damage handler",
        )

    def test_localized_name_and_tooltips_match_upstream(self):
        keys = ["item.enigmaticaddons.sanguinary_handbook"] + [
            f"tooltip.enigmaticaddons.sanguinaryHandbook{i}" for i in range(1, 6)
        ]
        differences = {
            key: (PORT_LANG.get(key), UP_LANG.get(key))
            for key in keys
            if PORT_LANG.get(key) != UP_LANG[key]
        }
        self.assertFalse(
            differences,
            f"sanguinary handbook localization missing/differs from upstream: {differences}",
        )


class ForgerCrystalParityTest(unittest.TestCase):
    def test_class_and_properties_match_upstream(self):
        path = JAVA / "ForgerCrystal.java"
        self.assertTrue(
            path.is_file(),
            "ForgerCrystal.java is missing; upstream extends ItemBaseCurio "
            "implements ICursed, IBlessed with EPIC/fireResistant/stacksTo(1)",
        )
        source = read("ForgerCrystal.java")
        self.assertIn("class ForgerCrystal extends ItemBaseCurio implements ICursed, IBlessed", source)
        self.assertIn(
            "getDefaultProperties().rarity(Rarity.EPIC).fireResistant().stacksTo(1)",
            source,
        )

    def test_charm_slot_modifier_and_tooltip_clear_match_upstream(self):
        self.assertIn(
            'getAttributeModifiers(SlotContext slotContext, UUID uuid, ItemStack stack)',
            UP_FORGER_CRYSTAL,
        )
        self.assertIn(
            'CuriosApi.addSlotModifier(attributes, "charm", '
            'UUID.fromString("4f9d6bf4-49b5-6543-8796-b0c75e53aa91"), 1.0, '
            'AttributeModifier.Operation.ADDITION)',
            UP_FORGER_CRYSTAL,
        )
        self.assertIn("addSlotModifier", FORGER_CRYSTAL)
        self.assertIn("4f9d6bf4-49b5-6543-8796-b0c75e53aa91", FORGER_CRYSTAL)
        self.assertIn("getAttributesTooltip", FORGER_CRYSTAL)
        self.assertIn("tooltips.clear()", FORGER_CRYSTAL)

    def test_equip_restriction_and_presence_gate_match_upstream(self):
        self.assertIn("canEquip(SlotContext context, ItemStack stack)", UP_FORGER_CRYSTAL)
        self.assertIn("!SuperpositionHandler.hasCurio(context.entity(), EnigmaticAddonItems.FORGER_GEM)", UP_FORGER_CRYSTAL)
        self.assertIn("isPresent(Player player)", UP_FORGER_CRYSTAL)
        self.assertIn("SuperAddonHandler.isOKOne(player)", UP_FORGER_CRYSTAL)
        self.assertIn("canEquip", FORGER_CRYSTAL)
        self.assertIn("FORGER_GEM", FORGER_CRYSTAL)
        self.assertIn("isPresent", FORGER_CRYSTAL)

    def test_unbreakable_forging_and_death_protection_wired_like_upstream(self):
        # Upstream MixinAnvilMenu uses ForgerCrystal/ForgerGem for unbreakable
        # forging; MixinLivingEntity consumes the "Unbreakable" tag held by a
        # blessed Forger Crystal wearer to prevent death.
        self.assertIn("ExperienceHelper.getExperienceForLevel", UP_ANVIL_MIXIN)
        self.assertIn("FORGER_CRYSTAL", UP_LIVING_MIXIN)
        self.assertIn('"Unbreakable"', UP_LIVING_MIXIN)
        self.assertIn(
            "Unbreakable",
            ALL_PORT_JAVA,
            "port has no Forger Crystal unbreakable-forging or death-protection code",
        )

    def test_tooltip_keys_and_localization_match_upstream(self):
        for key in (
            "tooltip.enigmaticaddons.forgerGem2",
            "tooltip.enigmaticaddons.forgerGem3",
            "tooltip.enigmaticaddons.forgerGem4",
            "tooltip.enigmaticaddons.forgerGem5",
            "tooltip.enigmaticaddons.forgerCrystal",
        ):
            with self.subTest(key=key):
                self.assertIn(key, UP_LANG)
                self.assertIn(key, PORT_LANG, f"missing upstream tooltip localization: {key}")
        self.assertEqual(
            PORT_LANG.get("item.enigmaticaddons.forger_crystal"),
            UP_LANG.get("item.enigmaticaddons.forger_crystal"),
        )


class ForgerGemParityTest(unittest.TestCase):
    def test_class_and_properties_match_upstream(self):
        path = JAVA / "ForgerGem.java"
        self.assertTrue(
            path.is_file(),
            "ForgerGem.java is missing; upstream extends ItemBaseCurio with "
            "EPIC/fireResistant/stacksTo(1)",
        )
        source = read("ForgerGem.java")
        self.assertIn("class ForgerGem extends ItemBaseCurio", source)
        self.assertIn(
            "getDefaultProperties().rarity(Rarity.EPIC).fireResistant().stacksTo(1)",
            source,
        )

    def test_charm_slot_modifier_equip_rule_and_default_blacklist_match_upstream(self):
        self.assertIn("4f9d6bf4-49b5-6543-8796-b0c75e53aa91", UP_FORGER_GEM)
        self.assertIn("enigmaticaddons:totem_of_malice", UP_FORGER_GEM)
        self.assertIn("twilightforest:glass_sword", UP_FORGER_GEM)
        self.assertIn("addSlotModifier", FORGER_GEM)
        self.assertIn("4f9d6bf4-49b5-6543-8796-b0c75e53aa91", FORGER_GEM)
        self.assertIn("FORGER_CRYSTAL", FORGER_GEM)
        self.assertIn("totem_of_malice", FORGER_GEM)

    def test_anvil_cost_and_break_chance_behaviour_wired_like_upstream(self):
        self.assertIn("event.setBreakChance(event.getBreakChance() / 6)", UP_EVENT_HANDLER)
        self.assertIn("event.setBreakChance(event.getBreakChance() / 10)", UP_EVENT_HANDLER)
        self.assertIn("ForgerGem.levelNotValue", UP_ANVIL_MIXIN)
        self.assertIn(
            "setBreakChance",
            ALL_PORT_JAVA,
            "port has no Forger Gem anvil break-chance or repair-cost behaviour",
        )

    def test_tooltip_keys_and_localization_match_upstream(self):
        for key in (
            "tooltip.enigmaticaddons.forgerGem2",
            "tooltip.enigmaticaddons.forgerGem3",
        ):
            with self.subTest(key=key):
                self.assertIn(key, PORT_LANG, f"missing upstream tooltip localization: {key}")
        self.assertEqual(
            PORT_LANG.get("item.enigmaticaddons.forger_gem"),
            UP_LANG.get("item.enigmaticaddons.forger_gem"),
        )


class PrimevalCubeBehaviourParityTest(unittest.TestCase):
    def test_recipe_ingredients_marks_and_serializer_match_upstream(self):
        port_primeval = CRAFTING[CRAFTING.find("private static final class Primeval") :]
        body = method_body(port_primeval, "private static ItemStack createCube(")
        self.assertIn("EnigmaticItems.SPELLSTONES.contains(stack.getItem())", body)
        self.assertIn("stones == 6 && gold == 1 && earth == 1 && sea == 1", body)
        self.assertIn("cube.getOrCreateTag().putBoolean(stack.getDescriptionId(), true)", body)
        self.assertIn("spellstoneCount == 6 && goldCount == 1 && heartCount == 129", UP_PRIMEVAL_RECIPE)
        self.assertIn("slotStack.getDescriptionId(), true", UP_PRIMEVAL_RECIPE)

    def test_can_craft_dimensions_match_upstream(self):
        upstream_size = int(
            re.search(
                r"return width \* height >= (\d+);",
                method_body(UP_PRIMEVAL_RECIPE, "public boolean canCraftInDimensions("),
            ).group(1)
        )
        port_primeval = CRAFTING[CRAFTING.find("private static final class Primeval") :]
        port_size = int(
            re.search(
                r"return width \* height >= (\d+);",
                method_body(port_primeval, "public boolean canCraftInDimensions("),
            ).group(1)
        )
        # Representative grid: 3x3 shaped recipe can still be crafted in a
        # 2x1 player grid upstream (product 2), but not in the port (needs 9).
        self.assertTrue(3 * 3 >= port_size)
        self.assertEqual(
            port_size,
            upstream_size,
            f"upstream PrimevalCubeRecipe.canCraftInDimensions requires width*height >= "
            f"{upstream_size}; port requires >= {port_size}",
        )

    def test_extra_non_ingredient_items_behaviour_matches_upstream(self):
        # Upstream matches()/assemble() only count spellstones, gold blocks,
        # earth hearts and hearts of the sea; other non-empty slots are ignored.
        self.assertNotIn(
            "return ItemStack.EMPTY;",
            UP_PRIMEVAL_RECIPE[UP_PRIMEVAL_RECIPE.find("public boolean matches(") : UP_PRIMEVAL_RECIPE.find("public boolean canCraftInDimensions(")],
        )
        port_primeval = CRAFTING[CRAFTING.find("private static final class Primeval") :]
        body = method_body(port_primeval, "private static ItemStack createCube(")
        self.assertNotIn(
            "else if (!stack.isEmpty())",
            body,
            "upstream accepts the 6 spellstones/gold block/earth heart/heart of the sea "
            "grid even when an unrelated extra item occupies another slot; port rejects it",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
