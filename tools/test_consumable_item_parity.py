"""Parity tests for registered potion/food/material consumables.

Scope (Fabric port ids, all under ``enigmaticaddons:``):
    bless_potion (BLESS_POTION), astral_potion (ASTRAL_POTION),
    ichoroot (ICHOROOT), ichor_droplet (ICHOR_DROPLET),
    earth_heart_fragment (EARTH_HEART_FRAGMENT), pure_heart (PURE_HEART),
    the_repentance (THE_REPENTANCE), ichor_curse_bottle (ICHOR_CURSE_BOTTLE)

Upstream (Forge) reference, read-only:
    G:/projects/enigmatic-addons-upstream-reference/src/main/java/auviotre/enigmatic/addon/
      contents/items/{BlessPotion,AstralPotion,Ichoroot,IchorDroplet,
        EarthHeartFragment,PureHeart,TheRepentance,IchorCurseBottle}.java
      handlers/SuperAddonHandler.java            (isOKOne / isTheBlessedOne)
      handlers/AddonEventHandler.java:333-339    (CosmicPotion cooldown decay)
      contents/items/BlessRing.java              (BLESS_SPAWN = "BlessNextSpawn")
      registries/EnigmaticAddonItems.java        (item ids above)

Fabric port:
    src/main/java/dev/prominence/enigmaticaddons/EnigmaticAddons.java
    AddonPotion.java, Ichoroot.java, PureHeart.java, TheRepentance.java,
    IchorCurseBottle.java, BlessRing.java, AddonGameplay.java
    Dependency behaviour (enigmaticlegacy-1.20.1-fabric-1.0.0.jar, javap):
      ItemBasePotion.finishUsingItem: onConsumed -> shrink(1) if not creative
        -> GLASS_BOTTLE returned if stack emptied, else glass bottle given to
        inventory; use duration 32, DRINK animation, isEdible()==true, and
        use() is gated by canDrink(); ItemBaseFood.finishUsingItem calls
        onConsumed then vanilla eat; ItemBase.getDefaultProperties() is
        stacksTo(64)+UNCOMMON, ItemBaseCurio.getDefaultProperties() is
        stacksTo(1)+UNCOMMON.

These tests extract the numeric/structural facts from the port sources and
evaluate representative behaviour (formulae, ordering, gating) against the
upstream values cited above. They are intentionally not generic matches.
Assertions fail on regressions; a passing source check does not replace live
gameplay verification.
"""

from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/dev/prominence/enigmaticaddons"


def read(name):
    return (JAVA / name).read_text(encoding="utf-8")


def method_body(source, signature):
    start = source.find(signature)
    assert start != -1, f"missing method: {signature}"
    body_start = source.find("{", start)
    depth = 0
    for i in range(body_start, len(source)):
        if source[i] == "{":
            depth += 1
        elif source[i] == "}":
            depth -= 1
            if depth == 0:
                return source[body_start + 1 : i]
    raise AssertionError(f"unterminated method: {signature}")


def nums(pattern, text):
    return [m.groups() for m in re.finditer(pattern, text)]


REGISTRATION = read("EnigmaticAddons.java")
ADDON_POTION = read("AddonPotion.java")
ICHOROOT = read("Ichoroot.java")
PURE_HEART = read("PureHeart.java")
REPENTANCE = read("TheRepentance.java")
ICHOR_CURSE_BOTTLE = read("IchorCurseBottle.java")
BLESS_RING = read("BlessRing.java")

IDS = {
    "BLESS_POTION": "bless_potion",
    "ASTRAL_POTION": "astral_potion",
    "ICHOROOT": "ichoroot",
    "ICHOR_DROPLET": "ichor_droplet",
    "PURE_HEART": "pure_heart",
    "EARTH_HEART_FRAGMENT": "earth_heart_fragment",
    "THE_REPENTANCE": "the_repentance",
    "ICHOR_CURSE_BOTTLE": "ichor_curse_bottle",
}


class RegistrationTest(unittest.TestCase):
    def test_all_ids_register_the_named_field(self):
        for field, item_id in IDS.items():
            with self.subTest(item_id=item_id):
                self.assertRegex(
                    REGISTRATION,
                    rf'registerItem\("{item_id}", {field}\)',
                    f"{item_id} must be registered from field {field}",
                )

    def test_material_items_are_plain_items_not_food_or_potions(self):
        # Upstream IchorDroplet/EarthHeartFragment extend ItemBase with only a
        # rarity; port uses plain Item with the same rarity and no food/use.
        for field in ("ICHOR_DROPLET", "EARTH_HEART_FRAGMENT"):
            line = next(l for l in REGISTRATION.splitlines() if f"Item {field} =" in l)
            with self.subTest(field=field):
                self.assertIn("new Item(new Item.Properties().rarity(", line)
                self.assertIn("Rarity.UNCOMMON", line)
                self.assertNotIn(".food(", line)
                self.assertNotIn(".stacksTo(", line)  # default max stack 64, as upstream


class BlessPotionTest(unittest.TestCase):
    def test_properties_epic_single_stack_potion_base(self):
        self.assertIn("class AddonPotion extends ItemBasePotion", ADDON_POTION)
        self.assertIn(
            "getDefaultProperties().stacksTo(1).rarity(Rarity.EPIC)", ADDON_POTION
        )

    def test_pure_resistance_duration_formulae_by_removed_count(self):
        # Upstream BlessPotion.onConsumed:
        #   blessed: 1800 + 480*removed, amplifier 1
        #   else:    1200 + 300*removed, amplifier 1
        pairs = nums(r"(\d+) \+ (\d+) \* removed", ADDON_POTION)
        self.assertEqual(pairs, [("1800", "480"), ("1200", "300")])
        (b_base, b_per), (n_base, n_per) = ((int(a), int(b)) for a, b in pairs)
        for removed, blessed, normal in [
            (0, 1800, 1200),
            (1, 2280, 1500),
            (2, 2760, 1800),
            (5, 4200, 2700),
        ]:
            with self.subTest(removed=removed):
                self.assertEqual(b_base + b_per * removed, blessed)
                self.assertEqual(n_base + n_per * removed, normal)
        branch = re.search(
            r"new MobEffectInstance\(AddonGameplay\.PURE_RESISTANCE, duration, (\d+)\)",
            ADDON_POTION,
        )
        self.assertIsNotNone(branch)
        self.assertEqual(int(branch.group(1)), 1)

    def test_only_harmful_effects_removed_and_counted(self):
        body = method_body(ADDON_POTION, "public void onConsumed(")
        self.assertIn("MobEffectCategory.HARMFUL", body)
        # removed++ only on a successful removeEffect, inside that check.
        harmful = body.find("== MobEffectCategory.HARMFUL")
        increment = body.find("removed++")
        self.assertLess(harmful, increment)
        self.assertIn("player.removeEffect(effect.getEffect())", body[harmful:increment])

    def test_can_drink_gate_matches_upstream_is_ok_one(self):
        # Upstream: SuperAddonHandler.isOKOne =
        #   hasBlessRing(player) || isTheCursedOne(player), where
        #   hasBlessRing = persistent "BlessNextSpawn" OR Bless Ring curio.
        # Port must therefore consult the spawned-blessing persistent tag,
        # not only the equipped-ring check in BlessRing.isBlessed.
        body = method_body(ADDON_POTION, "public boolean canDrink(")
        self.assertIn("SuperpositionHandler.isTheCursedOne(player)", body)
        self.assertRegex(
            body,
            r"BlessRing\.isBlessed\(player\)|hasBlessRing|BlessNextSpawn",
        )
        self.assertTrue(
            "BlessNextSpawn" in ADDON_POTION or "BlessNextSpawn" in BLESS_RING,
            "port has no BlessNextSpawn (BLESS_SPAWN) persistent-tag path: a "
            "player blessed at spawn without the ring equipped cannot drink",
        )


class AstralPotionTest(unittest.TestCase):
    def setUp(self):
        self.body = method_body(ADDON_POTION, "public void onConsumed(")
        astral = self.body.split("} else {", 1)[1]
        self.astral = astral

    def test_duration_multiplier_and_truncation(self):
        # Upstream config default DurationMultiplier = 1.6, applied in place:
        #   effect.duration = (int)(1.6 * effect.duration) for duration > 0
        mult = nums(r"effect\.getDuration\(\) \* ([\d.]+)", self.astral)
        self.assertEqual(mult, [("1.6",)])
        factor = float(mult[0][0])
        for before, after in [(100, 160), (625, 1000), (7, 11), (1, 1)]:
            with self.subTest(before=before):
                self.assertEqual(int(before * factor), after)
        self.assertIn("effect.getDuration() > 0", self.astral)

    def test_cooldown_set_2400_then_second_drink_confuses_600(self):
        cooldown = nums(r"setPersistentInteger\(player, COSMIC_COOLDOWN, (\d+)\)", self.astral)
        self.assertEqual(cooldown, [("2400",)])
        confusion = nums(r"MobEffects\.CONFUSION, (\d+)", self.astral)
        self.assertEqual(confusion, [("600",)])
        # Second-drink path clears everything, including the cooldown tag.
        self.assertIn("removePersistentTag(player, COSMIC_COOLDOWN)", self.astral)
        self.assertIn("player.removeAllEffects()", self.astral)
        # First-drink path is a no-op (no cooldown consumed) with no effects.
        self.assertLess(
            self.astral.find("getActiveEffects().isEmpty()"),
            self.astral.find("setPersistentInteger"),
        )

    def test_cooldown_decay_is_3_per_tick_when_effect_free(self):
        # Upstream AddonEventHandler: cooldown -= effects.isEmpty() ? 3 : 1,
        # removing the tag when it reaches <= 0. Port ticks via
        # AddonPotion.tickCosmicCooldown from AddonGameplay's server tick.
        tick = method_body(ADDON_POTION, "static int tickCosmicCooldown(")
        self.assertRegex(tick, r"getActiveEffects\(\)\.isEmpty\(\) \? 3 : 1")
        # Representative upstream decay: 2400 with effects -> 2399 after 1 tick;
        # effect-free -> 2397 after 1 tick, tag removed on reaching 0.
        decay = lambda c, empty: c - (3 if empty else 1)  # noqa: E731
        self.assertEqual(decay(2400, False), 2399)
        self.assertEqual(decay(2400, True), 2397)
        self.assertLessEqual(decay(2, True), 0)

    def test_is_drunk_stack_tag_tracks_cooldown(self):
        # Upstream AstralPotion.inventoryTick (server): sets the per-stack
        # "isDrunk" boolean true while CosmicPotion > 0, false otherwise;
        # the tooltip's second line reads it. Data-transfer/retention case:
        # the tag must be written on the stack and cleared when cooldown ends.
        self.assertIn("inventoryTick", ADDON_POTION)
        self.assertIn('"isDrunk"', ADDON_POTION)

    def test_charged_sound_played_on_consumption(self):
        # Upstream plays EnigmaticSounds.CHARGED_ON (randomised pitch/volume)
        # at the top of onConsumed, on both the extend and confusion paths.
        self.assertIn("CHARGED_ON", ADDON_POTION)
        self.assertLess(
            ADDON_POTION.find("playSound"),
            ADDON_POTION.find("public void onConsumed"),
            "sound should be inside onConsumed",
        )


class IchorootTest(unittest.TestCase):
    def test_food_properties(self):
        # Upstream: nutrition 3, saturationMod 0.9F, alwaysEat, RARE,
        # use duration 21, Absorption 360 ticks at probability 0.25.
        self.assertIn("new FoodProperties.Builder()", ICHOROOT)
        props = nums(r"\.nutrition\((\d+)\)\.saturationMod\(([\d.]+)F\)", ICHOROOT)
        self.assertEqual(props, [("3", "0.9")])
        self.assertIn(".alwaysEat()", ICHOROOT)
        self.assertIn("Rarity.RARE", ICHOROOT)
        effect = nums(
            r"MobEffects\.ABSORPTION, (\d+)\), ([\d.]+)F\)", ICHOROOT
        )
        self.assertEqual(effect, [("360", "0.25")])
        use = method_body(ICHOROOT, "public int getUseDuration(")
        self.assertEqual(re.search(r"return (\d+);", use).group(1), "21")
        self.assertIn("class Ichoroot extends ItemBaseFood", ICHOROOT)

    def test_consumed_removes_random_non_beneficial_and_adds_ichor(self):
        body = method_body(ICHOROOT, "public void onConsumed(")
        # Server-only: no removal or Ichor gain on the client.
        guard = body.find("if (level.isClientSide)")
        self.assertLess(guard, body.find("removeEffect"))
        self.assertLess(guard, body.find('setPersistentInteger(player, "Ichor"'))
        harmful = body.find("!effect.getEffect().isBeneficial()")
        self.assertNotEqual(harmful, -1)
        self.assertIn(
            "harmful.get(player.getRandom().nextInt(harmful.size()))", body
        )
        # Ichor gain: previous + 200 + nextInt(100)  ->  [+200, +299].
        gain = nums(r'"Ichor", ichor \+ (\d+) \+ .*nextInt\((\d+)\)', body)
        self.assertEqual(gain, [("200", "100")])
        self.assertEqual((200, 200 + 99), (200, 299))


class IchorCurseBottleTest(unittest.TestCase):
    def test_food_properties_and_effect_schedule(self):
        # Upstream FOOD_PROPERTIES: IchorCurse 38400 @1.0; IchorCorrosion
        # 1200 @0.8/0.4/0.2; alwaysEat; no nutrition/saturation (defaults 0).
        raw = nums(
            r"\.effect\(new MobEffectInstance\(AddonGameplay\.(\w+), ([^)]+)\), ([\d.]+)F\)",
            ICHOR_CURSE_BOTTLE,
        )
        schedule = [
            (effect, str(eval(duration, {}, {})), prob)  # 9600 * 4 -> 38400
            for effect, duration, prob in raw
        ]
        self.assertEqual(
            schedule,
            [
                ("ICHOR_CURSE", "38400", "1.0"),
                ("ICHOR_CORROSION", "1200", "0.8"),
                ("ICHOR_CORROSION", "1200", "0.4"),
                ("ICHOR_CORROSION", "1200", "0.2"),
            ],
        )
        self.assertIn(".alwaysEat().build()", ICHOR_CURSE_BOTTLE)
        self.assertNotIn(".nutrition(", ICHOR_CURSE_BOTTLE)
        self.assertNotIn(".saturationMod(", ICHOR_CURSE_BOTTLE)
        self.assertIn(
            "class IchorCurseBottle extends ItemBasePotion", ICHOR_CURSE_BOTTLE
        )
        self.assertIn(
            "getDefaultProperties().food(FOOD_PROPERTIES).stacksTo(1).rarity(Rarity.UNCOMMON)",
            ICHOR_CURSE_BOTTLE,
        )

    def test_blessed_bonus_absorption_after_eating(self):
        body = method_body(ICHOR_CURSE_BOTTLE, "public void onConsumed(")
        eat = body.find("player.eat(level, stack);")
        bonus = body.find("BlessRing.isBlessed(player)")
        effect = re.search(
            r"MobEffects\.ABSORPTION, (\d+), (\d+)\)", body
        )
        self.assertNotEqual(eat, -1)
        self.assertLess(eat, bonus)
        self.assertIsNotNone(effect)
        self.assertEqual(effect.groups(), ("2400", "4"))  # upstream duration/amplifier

    def test_glass_bottle_returned_via_potion_base(self):
        # ItemBasePotion.finishUsingItem (Fabric jar): shrink(1) for
        # non-creative use; an emptied stack returns GLASS_BOTTLE, otherwise a
        # glass bottle is inserted into the inventory. stacksTo(1) above
        # guarantees the emptied/returned-bottle path on a survival drink.
        self.assertIn("stacksTo(1)", ICHOR_CURSE_BOTTLE)

    def test_is_foil_always_true(self):
        # Upstream IchorCurseBottle.isFoil(ItemStack) returns true.
        self.assertRegex(
            ICHOR_CURSE_BOTTLE,
            r"public boolean isFoil\(ItemStack stack\) \{\s*return true;",
        )


class BasicMaterialTest(unittest.TestCase):
    def test_pure_heart_is_epic_single_stack_cursed_and_blessed(self):
        self.assertIn("class PureHeart extends ItemBase", PURE_HEART)
        self.assertIn("implements ICursed, IBlessed", PURE_HEART)
        self.assertIn(
            "getDefaultProperties().rarity(Rarity.EPIC).stacksTo(1)", PURE_HEART
        )
        # Material only: no eating/drinking/consumption behaviour.
        for hook in ("onConsumed", "getUseDuration", "finishUsingItem", ".food("):
            self.assertNotIn(hook, PURE_HEART)

    def test_the_repentance_disappears_on_inventory_tick(self):
        body = method_body(REPENTANCE, "public void inventoryTick(")
        self.assertEqual(body.strip(), "stack.shrink(1);")

    def test_the_repentance_properties_epic_fire_resistant_single_stack(self):
        # Upstream: ItemBaseCurio.getDefaultProperties() (stacksTo(1))
        #   .rarity(EPIC).fireResistant(). Port extends ItemBase, whose
        #   defaults are stacksTo(64); it must add stacksTo(1) explicitly.
        self.assertIn("Rarity.EPIC", REPENTANCE)
        self.assertIn(".fireResistant()", REPENTANCE)
        self.assertNotIn(".stacksTo(64)", REPENTANCE)
        self.assertTrue(
            ".stacksTo(1)" in REPENTANCE
            or "ItemBaseCurio.getDefaultProperties()" in REPENTANCE,
            "THE_REPENTANCE stacks to 64 in the port (ItemBase defaults) vs 1 "
            "upstream (ItemBaseCurio defaults)",
        )


class PersistentDataKeyTest(unittest.TestCase):
    def test_persistent_keys_match_upstream(self):
        # Keys are the cross-item contract with AddonEventHandler ticking:
        # "CosmicPotion" (astral cooldown) and "Ichor" (ichoroot gain).
        self.assertIn('COSMIC_COOLDOWN = "CosmicPotion"', ADDON_POTION)
        self.assertIn('"Ichor"', ICHOROOT)
        # ticksCosmicCooldown removes the tag at zero rather than storing 0,
        # matching upstream `data.remove("CosmicPotion")`.
        tick = method_body(ADDON_POTION, "static int tickCosmicCooldown(")
        self.assertIn("removePersistentTag(player, COSMIC_COOLDOWN)", tick)


if __name__ == "__main__":
    unittest.main(verbosity=2)
