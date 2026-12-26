"""Parity tests for the registered scroll/charm/spellstone trinkets.

Scope (Fabric port ids, all under ``enigmaticaddons:``):
    survivor_scroll, hell_blade_charm, earth_promise, lost_engine

Upstream (Forge) reference, read-only:
    G:/projects/enigmatic-addons-upstream-reference/src/main/java/
      auviotre/enigmatic/addon/
        contents/items/{SurvivorScroll,HellBladeCharm,EarthPromise,LostEngine}.java
        handlers/AddonEventHandler.java
        handlers/SuperAddonHandler.java
        registries/EnigmaticAddonItems.java
    src/main/resources/data/curios/tags/items/{scroll,charm,ring,spellstone}.json

Fabric port:
    src/main/java/dev/prominence/enigmaticaddons/
      EnigmaticAddons.java, SurvivorScroll.java, HellBladeCharm.java,
      EarthPromise.java, LostEngine.java, AddonItemHooks.java,
      AddonGameplay.java, mixin/SurvivorFoodUseMixin.java
    src/main/resources/data/trinkets/tags/items/**

Tests pin exact upstream source reads, then check representative formulas,
attribute state, cooldowns, equip gates and registrations. Assertions fail on
regressions; a passing source check does not replace live gameplay verification.
"""

from pathlib import Path
import json
import os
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


REGISTRATION = read_port("EnigmaticAddons.java")
SURVIVOR = read_port("SurvivorScroll.java")
HELL_BLADE = read_port("HellBladeCharm.java")
EARTH_PROMISE = read_port("EarthPromise.java")
LOST_ENGINE = read_port("LostEngine.java")
HOOKS = read_port("AddonItemHooks.java")
GAMEPLAY = read_port("AddonGameplay.java")
SURVIVOR_FOOD_MIXIN = read_port("mixin/SurvivorFoodUseMixin.java")

UPSTREAM_REGISTRY = read_upstream("registries/EnigmaticAddonItems.java")
UPSTREAM_SURVIVOR = read_upstream("contents/items/SurvivorScroll.java")
UPSTREAM_HELL_BLADE = read_upstream("contents/items/HellBladeCharm.java")
UPSTREAM_EARTH_PROMISE = read_upstream("contents/items/EarthPromise.java")
UPSTREAM_LOST_ENGINE = read_upstream("contents/items/LostEngine.java")
UPSTREAM_HANDLER = read_upstream("handlers/AddonEventHandler.java")
UPSTREAM_SUPER_ADDON = read_upstream("handlers/SuperAddonHandler.java")

ITEMS = {
    "survivor_scroll": ("SURVIVOR_SCROLL", "SurvivorScroll"),
    "hell_blade_charm": ("HELL_BLADE_CHARM", "HellBladeCharm"),
    "earth_promise": ("EARTH_PROMISE", "EarthPromise"),
    "lost_engine": ("LOST_ENGINE", "LostEngine"),
}

# upstream tag slot -> port slot path.  EarthPromise is a ring upstream but the
# port currently puts it only in spellstone.
SLOTS = {
    "survivor_scroll": ("scroll", ("chest", "scroll")),
    "hell_blade_charm": ("charm", ("chest", "charm")),
    "earth_promise": ("ring", ("chest", "ring")),
    "lost_engine": ("spellstone", ("chest", "spellstone")),
}


def json_values(path):
    values = json.loads(path.read_text(encoding="utf-8"))["values"]
    return [v if isinstance(v, str) else v.get("id") for v in values]


def port_runtime_sources():
    return [
        (path.name, path.read_text(encoding="utf-8"))
        for path in JAVA.rglob("*.java")
    ]


class RegistrationAndSlotsTest(unittest.TestCase):
    def test_ids_registered_with_trinkets_and_upstream_classes(self):
        for item_id, (field, upstream_class) in ITEMS.items():
            with self.subTest(item_id=item_id):
                self.assertIn(
                    f'this.register("{item_id}", {upstream_class}::new);',
                    UPSTREAM_REGISTRY,
                )
                self.assertIn(
                    f"public static final ItemBaseCurio {field} = ",
                    REGISTRATION,
                )
                self.assertIn(
                    f'registerTrinket("{item_id}", {field});',
                    REGISTRATION,
                )

    def test_port_slot_tags_match_upstream_curio_slots(self):
        for item_id, (upstream_slot, (group, slot)) in SLOTS.items():
            with self.subTest(item_id=item_id):
                upstream_values = json_values(
                    UPSTREAM_ROOT
                    / "src/main/resources/data/curios/tags/items"
                    / f"{upstream_slot}.json"
                )
                self.assertIn(f"enigmaticaddons:{item_id}", upstream_values)

                port_values = json_values(
                    RESOURCES
                    / "data/trinkets/tags/items"
                    / group
                    / f"{slot}.json"
                )
                self.assertTrue(
                    f"enigmaticaddons:{item_id}" in port_values,
                    f"{item_id} is in the upstream '{upstream_slot}' slot; "
                    f"port tag {group}/{slot}.json does not contain it",
                )


class SurvivorScrollParityTest(unittest.TestCase):
    def test_threshold_attributes_brightness_and_food_use(self):
        # Exact upstream sources.
        self.assertIn('getPerhaps("healthThreshold", 40);', UPSTREAM_SURVIVOR)
        self.assertIn(
            'new AttributeModifier(UUID.fromString("19e65114-dad2-4f59-8c7a-574d58204e33"), '
            's, 1, AttributeModifier.Operation.ADDITION)',
            UPSTREAM_SURVIVOR,
        )
        self.assertIn(
            'new AttributeModifier(UUID.fromString("81a95269-3288-44aa-a639-fc190809d566"), '
            's, 1, AttributeModifier.Operation.ADDITION)',
            UPSTREAM_SURVIVOR,
        )
        self.assertIn("if (brightness > 12) {", UPSTREAM_SURVIVOR)
        self.assertIn("entity.heal((brightness - 12) * 0.5F);", UPSTREAM_SURVIVOR)
        self.assertIn("event.setDuration(event.getDuration() * 3 / 4);", UPSTREAM_SURVIVOR)

        # Port equivalents: 40%, same IDs, same heal formula/brightness, 3/4 use time.
        self.assertIn("entity.getHealth() < entity.getMaxHealth() * 0.4F", SURVIVOR)
        self.assertIn('UUID.fromString("19e65114-dad2-4f59-8c7a-574d58204e33")', SURVIVOR)
        self.assertIn('UUID.fromString("81a95269-3288-44aa-a639-fc190809d566")', SURVIVOR)
        self.assertIn("entity.heal((brightness - 12) * 0.5F);", SURVIVOR)
        self.assertIn("if (brightness > 12) {", SURVIVOR)
        self.assertIn("return Math.max(1, duration * 3 / 4);", SURVIVOR_FOOD_MIXIN)
        self.assertIn(
            "wearer.getHealth() < wearer.getMaxHealth() * 0.4F",
            SURVIVOR_FOOD_MIXIN,
        )

    def test_block_reach_bonus_is_uuid_bound_addition(self):
        self.assertIn(
            'builder.put(ForgeMod.BLOCK_REACH.get(), new AttributeModifier(uuid, '
            's, 1.2, AttributeModifier.Operation.ADDITION));',
            UPSTREAM_SURVIVOR,
        )
        self.assertIn(
            'new AttributeModifier(\n'
            '                uuid, "Survivor block reach", 1.2, '
            'AttributeModifier.Operation.ADDITION)',
            SURVIVOR,
        )

    def test_low_health_attribute_state_and_cleanup(self):
        # Upstream adds both modifiers below threshold and removes them above
        # threshold; onUnequip always removes both.
        self.assertIn("entity.getAttributes().addTransientAttributeModifiers(getModifiers());", UPSTREAM_SURVIVOR)
        self.assertIn("else entity.getAttributes().removeAttributeModifiers(getModifiers());", UPSTREAM_SURVIVOR)
        self.assertIn("context.entity().getAttributes().removeAttributeModifiers(getModifiers());", UPSTREAM_SURVIVOR)
        self.assertIn("updateModifier(entity, Attributes.ATTACK_DAMAGE, DAMAGE, lowHealth);", SURVIVOR)
        self.assertIn("updateModifier(entity, Attributes.ARMOR_TOUGHNESS, TOUGHNESS, lowHealth);", SURVIVOR)
        self.assertIn("if (!entity.level().isClientSide) {", SURVIVOR)
        self.assertIn("updateModifier(entity, Attributes.ATTACK_DAMAGE, DAMAGE, false);", SURVIVOR)
        self.assertIn("updateModifier(entity, Attributes.ARMOR_TOUGHNESS, TOUGHNESS, false);", SURVIVOR)

    def test_mining_speed_bonus_matches_upstream(self):
        self.assertIn("if (SuperpositionHandler.hasCurio(player, SURVIVOR_SCROLL)) {", UPSTREAM_HANDLER)
        self.assertIn("miningModifier += 0.1F;", UPSTREAM_HANDLER)
        mining_sources = [
            name
            for name, source in port_runtime_sources()
            if "SURVIVOR_SCROLL" in source and "0.1F" in source
        ]
        self.assertTrue(
            mining_sources,
            "Survivor Scroll grants +0.1 break speed while equipped upstream; "
            "the port has no break-speed/mining hook for it",
        )


class HellBladeCharmParityTest(unittest.TestCase):
    def test_rarity_fire_resistance_and_craft_remainder(self):
        self.assertIn(
            "super(ItemBaseCurio.getDefaultProperties().rarity(Rarity.EPIC)"
            ".fireResistant().craftRemainder(EnigmaticAddonItems.HELL_BLADE_CHARM));",
            UPSTREAM_HELL_BLADE,
        )
        self.assertTrue(
            "rarity(Rarity.EPIC)" in HELL_BLADE,
            "Hell Blade Charm is EPIC upstream but UNCOMMON in port",
        )
        self.assertTrue(
            ".fireResistant()" in HELL_BLADE,
            "Hell Blade Charm is fire resistant upstream; port lacks .fireResistant()",
        )
        self.assertTrue(
            "craftRemainder" in HELL_BLADE,
            "Hell Blade Charm is its own craft remainder upstream; port lacks craftRemainder",
        )

    def test_attribute_modifiers_match_upstream_armor_and_toughness_penalty(self):
        self.assertIn(
            'Attributes.ARMOR, new AttributeModifier(UUID.fromString("E7EC5AC7-8D8C-9D83-A87C-1830B55951FA"), '
            '"Hell Bonus", -armorModifier, AttributeModifier.Operation.MULTIPLY_TOTAL',
            UPSTREAM_HELL_BLADE,
        )
        self.assertIn(
            'Attributes.ARMOR_TOUGHNESS, new AttributeModifier(UUID.fromString("03153759-3B92-E47E-EFED-DD4F2ECA6B47"), '
            '"Hell Bonus", -armorModifier, AttributeModifier.Operation.MULTIPLY_TOTAL',
            UPSTREAM_HELL_BLADE,
        )
        self.assertIn('getPerhaps("ArmorDebuff", 100)', UPSTREAM_HELL_BLADE)
        self.assertNotIn("Attributes.ATTACK_DAMAGE", UPSTREAM_HELL_BLADE.split("createAttributeMap", 1)[1])
        self.assertTrue(
            'UUID.fromString("E7EC5AC7-8D8C-9D83-A87C-1830B55951FA")' in HELL_BLADE,
            "port uses different armor UUID and -0.5 ARMOR instead of upstream "
            "-100% ARMOR and ARMOR_TOUGHNESS (UUID E7EC5AC7-...)",
        )
        self.assertTrue(
            "Attributes.ATTACK_DAMAGE" not in HELL_BLADE,
            "upstream Hell Blade Charm has no ATTACK_DAMAGE modifier; port adds +50%",
        )

    def test_equip_cooldown_and_unequip_gate(self):
        self.assertIn('getInt("EquipCooldown", 1200);', UPSTREAM_HELL_BLADE)
        self.assertIn(
            "int multiplier = SuperpositionHandler.isTheCursedOne(player) ? 2 : 1;",
            UPSTREAM_HELL_BLADE,
        )
        self.assertIn(
            "player.getCooldowns().addCooldown(this, equipCooldown.getValue() * multiplier);",
            UPSTREAM_HELL_BLADE,
        )
        self.assertIn("if (entity instanceof Player player && !player.isCreative() && !player.isSpectator()) {", UPSTREAM_HELL_BLADE)
        self.assertIn("return !player.getCooldowns().isOnCooldown(this);", UPSTREAM_HELL_BLADE)
        self.assertTrue(
            "public boolean canUnequip(" in HELL_BLADE,
            "Hell Blade Charm is locked by its 1200-tick (x2 cursed) equip "
            "cooldown upstream; port has no onEquip cooldown or canUnequip gate",
        )

    def test_combat_damage_boost_resistance_and_nemesis_heal(self):
        self.assertIn(
            'float damageMultiplier = HellBladeCharm.damageMultiplier.getValue().asModifier();',
            UPSTREAM_HANDLER,
        )
        self.assertIn(
            "ModifyDamageBaseOne(event, (NEMESIS_LIST.stream().anyMatch(source::is) ? 1.0F : 0.5F) * damageMultiplier);",
            UPSTREAM_HANDLER,
        )
        self.assertIn("ModifyDamageBaseOne(event, 0.1F);", UPSTREAM_HANDLER)
        self.assertIn(
            'HellBladeCharm.killThreshold.getValue().asModifier()',
            UPSTREAM_HANDLER,
        )
        self.assertIn(
            "player.heal((float) (victim.getHealth() * HellBladeCharm.healMultiplier.getValue()));",
            UPSTREAM_HANDLER,
        )
        self.assertTrue(
            "HELL_BLADE_CHARM" in HOOKS,
            "upstream Hell Blade Charm applies +damage, 10% resistance and "
            "nemesis-kill heal/damage amplification; port hooks never reference it",
        )


class EarthPromiseParityTest(unittest.TestCase):
    def test_properties_interfaces_and_equip_gate(self):
        self.assertIn("public class EarthPromise extends ItemBaseCurio implements ICursed, IBlessed {", UPSTREAM_EARTH_PROMISE)
        self.assertIn("super(getDefaultProperties().rarity(Rarity.EPIC));", UPSTREAM_EARTH_PROMISE)
        self.assertIn(
            "return entity instanceof Player player && SuperAddonHandler.isOKOne(player);",
            UPSTREAM_EARTH_PROMISE,
        )
        self.assertIn("return hasBlessRing(player) || SuperpositionHandler.isTheCursedOne(player);", UPSTREAM_SUPER_ADDON)
        self.assertTrue(
            "implements ICursed, IBlessed" in EARTH_PROMISE,
            "upstream Earth Promise implements ICursed, IBlessed; port does not",
        )
        self.assertTrue(
            "SuperAddonHandler.isOKOne(player)" in EARTH_PROMISE,
            "Earth Promise requires blessed-or-cursed (isOKOne) to equip upstream; "
            "port only checks entity instanceof Player",
        )
        self.assertTrue(
            ".fireResistant()" not in EARTH_PROMISE,
            "upstream Earth Promise is not fire resistant; port adds .fireResistant()",
        )
        self.assertTrue(
            "public boolean canUnequip" not in EARTH_PROMISE,
            "upstream Earth Promise inherits default canUnequip; port adds a player-only override",
        )

    def test_attribute_modifiers_and_uuids_match_upstream(self):
        self.assertIn(
            'attributes.put(Attributes.ARMOR, new AttributeModifier(UUID.fromString("5b353dce-5f84-c0e8-fa7b-4821a77c3d82"), '
            '"Armor bonus", defaultArmorBonus.getValue(), AttributeModifier.Operation.ADDITION));',
            UPSTREAM_EARTH_PROMISE,
        )
        self.assertIn(
            'attributes.put(Attributes.ARMOR_TOUGHNESS, new AttributeModifier(UUID.fromString("4647d482-8f82-f4c8-5d72-e50a2989fc75"), '
            '"Toughness bonus", defaultToughnessBonus.getValue(), AttributeModifier.Operation.ADDITION));',
            UPSTREAM_EARTH_PROMISE,
        )
        self.assertIn('getDouble("Armor", 5.0)', UPSTREAM_EARTH_PROMISE)
        self.assertIn('getDouble("Toughness", 2.0)', UPSTREAM_EARTH_PROMISE)
        self.assertIn("5.0", EARTH_PROMISE)
        self.assertIn("2.0", EARTH_PROMISE)
        self.assertTrue(
            'UUID.fromString("5b353dce-5f84-c0e8-fa7b-4821a77c3d82")' in EARTH_PROMISE,
            "port uses different armor UUID than upstream (5b353dce-...)",
        )
        self.assertTrue(
            'UUID.fromString("4647d482-8f82-f4c8-5d72-e50a2989fc75")' in EARTH_PROMISE,
            "port uses different toughness UUID than upstream (4647d482-...)",
        )

    def test_mining_speed_and_fortune_level(self):
        self.assertIn("miningModifier += EarthPromise.breakSpeedBonus.getValue().asModifier();", UPSTREAM_HANDLER)
        self.assertIn('getPerhaps("BreakSpeed", 20)', UPSTREAM_EARTH_PROMISE)
        self.assertIn(
            "return super.getFortuneLevel(slotContext, lootContext, curio) + 2 + "
            "(SuperpositionHandler.hasCurio(entity, EnigmaticItems.MINING_CHARM) ? 1 : 0);",
            UPSTREAM_EARTH_PROMISE,
        )
        self.assertIn("miningBonus()", EARTH_PROMISE)
        other_sources = "\n".join(
            source
            for name, source in port_runtime_sources()
            if name != "EarthPromise.java"
        )
        self.assertTrue(
            "EarthPromise.miningBonus()" in other_sources,
            "Earth Promise grants +20% mining speed and +2 Fortune (+1 with Mining "
            "Charm) upstream; port miningBonus() helper is unused and "
            "getFortuneLevel is missing",
        )

    def test_damage_trigger_ability_cooldown_and_resistance(self):
        self.assertIn("if (SuperpositionHandler.hasCurio(player, EARTH_PROMISE) && !cooldowns.isOnCooldown(EARTH_PROMISE)) {", UPSTREAM_HANDLER)
        self.assertIn("if (SuperpositionHandler.isTheCursedOne(player)) damage *= EarthPromise.totalResistance.getValue().asModifierInverted();", UPSTREAM_HANDLER)
        self.assertIn("cooldowns.addCooldown(EARTH_PROMISE, EarthPromise.cooldown.getValue());", UPSTREAM_HANDLER)
        self.assertIn("player.addEffect(new MobEffectInstance(EnigmaticAddonEffects.PURE_RESISTANCE_EFFECT, 100, 4));", UPSTREAM_HANDLER)
        self.assertIn("event.setCanceled(true);", UPSTREAM_HANDLER)
        self.assertIn('getInt("Cooldown", 1000)', UPSTREAM_EARTH_PROMISE)
        self.assertIn('getPerhaps("AbilityTriggerPercent", 80)', UPSTREAM_EARTH_PROMISE)
        self.assertNotIn("miningBonus", HOOKS + GAMEPLAY)
        self.assertTrue(
            "EARTH_PROMISE" in HOOKS,
            "upstream Earth Promise has a 1000-tick cooldown-gated lethal-hit cancel "
            "(cursed 25% damage correction, 80% health trigger, Pure Resistance 100/4); "
            "port has no runtime handler/cooldown state",
        )


class LostEngineParityTest(unittest.TestCase):
    def test_properties_immunities_and_resistances(self):
        self.assertIn("super(ItemSpellstoneCurio.getDefaultProperties().rarity(Rarity.RARE));", UPSTREAM_LOST_ENGINE)
        for line in (
            "this.immunityList.add(DamageTypes.FALL);",
            "this.immunityList.add(DamageTypes.EXPLOSION);",
            "this.immunityList.add(DamageTypes.PLAYER_EXPLOSION);",
            "this.immunityList.add(DamageTypes.CACTUS);",
            "this.immunityList.add(DamageTypes.SWEET_BERRY_BUSH);",
            "this.resistanceList.put(DamageTypes.MAGIC, magicVulnerabilitySupplier);",
            "this.resistanceList.put(DamageTypes.WITHER, magicVulnerabilitySupplier);",
            "this.resistanceList.put(DamageTypes.DRAGON_BREATH, magicVulnerabilitySupplier);",
            "this.resistanceList.put(DamageTypes.LIGHTNING_BOLT, () -> 2.0F);",
            'getDouble("VulnerabilityModifier", 2.5)',
        ):
            with self.subTest(upstream=line):
                self.assertIn(line, UPSTREAM_LOST_ENGINE)
        self.assertNotIn(".fireResistant()", UPSTREAM_LOST_ENGINE, "upstream Lost Engine is not fire resistant")
        self.assertTrue(
            ".fireResistant()" not in LOST_ENGINE,
            "upstream Lost Engine is not fire resistant; port adds .fireResistant()",
        )
        self.assertTrue(
            "immunityList" in LOST_ENGINE,
            "upstream Lost Engine grants fall/explosion/cactus/berry immunity and "
            "magic/wither/dragon-breath vulnerability + lightning weakness; port sets none",
        )
        self.assertTrue(
            "resistanceList" in LOST_ENGINE,
            "upstream Lost Engine populates resistanceList in its constructor; port does not",
        )

    def test_attribute_modifiers_and_uuids_match_upstream(self):
        self.assertIn(
            'new AttributeModifier(UUID.fromString("299331B9-B0F5-ED8E-EF2F-0DB551E79827"), '
            '"Gravity boost", gravityModifier.getValue(), AttributeModifier.Operation.MULTIPLY_TOTAL',
            UPSTREAM_LOST_ENGINE,
        )
        self.assertIn(
            'new AttributeModifier(UUID.fromString("125BF64C-96A5-5940-57B2-96625C975B7C"), '
            '"Speed boost", speedModifier.getValue(), AttributeModifier.Operation.MULTIPLY_TOTAL',
            UPSTREAM_LOST_ENGINE,
        )
        self.assertIn(
            'new AttributeModifier(UUID.fromString("EF576F66-2F15-802E-1A98-37F4A8A2D651"), '
            '"Armor Toughness boost", toughnessModifier.getValue(), AttributeModifier.Operation.ADDITION',
            UPSTREAM_LOST_ENGINE,
        )
        self.assertIn(
            'new AttributeModifier(UUID.fromString("323423C8-E3F4-0AE3-4833-16F26078A927"), '
            '"Knockback Resistance boost", KRModifier.getValue(), AttributeModifier.Operation.ADDITION',
            UPSTREAM_LOST_ENGINE,
        )
        self.assertIn("ForgeMod.ENTITY_GRAVITY.get()", UPSTREAM_LOST_ENGINE)
        self.assertIn('getDouble("GravityModifier", 0.4)', UPSTREAM_LOST_ENGINE)
        self.assertTrue(
            'UUID.fromString("125BF64C-96A5-5940-57B2-96625C975B7C")' in LOST_ENGINE,
            "port uses different speed UUID than upstream (125BF64C-...)",
        )
        self.assertTrue(
            "ENTITY_GRAVITY" in LOST_ENGINE,
            "upstream Lost Engine applies +0.4 gravity modifier; port omits gravity",
        )

    def test_active_ability_is_not_part_of_upstream_behavior(self):
        self.assertNotIn("triggerActiveAbility", UPSTREAM_LOST_ENGINE)
        self.assertIn('getInt("Cooldown", 0)', UPSTREAM_LOST_ENGINE)
        self.assertTrue(
            "triggerActiveAbility" not in LOST_ENGINE,
            "upstream Lost Engine has no active ability (spellstone cooldown default 0); "
            "port invents a 200-tick cooldown + 100-tick Resistance active ability",
        )

    def test_upstream_equip_passives_are_wired_in_port(self):
        for snippet in (
            "if (SuperpositionHandler.hasCurio(player, LOST_ENGINE)) {",
            "if (!player.level().isClientSide() && player.tickCount % 3 == 0) player.getCooldowns().tick();",
            "entity.addDeltaMovement(new Vec3(0.0, 0.1214, 0.0));",
            "event.setDamageModifier(event.getDamageModifier() + LostEngine.critModifier.getValue().asModifier());",
            "if (SuperpositionHandler.hasCurio(victim, LOST_ENGINE) && event.getSource().is(DamageTypeTags.IS_LIGHTNING)) {",
        ):
            with self.subTest(upstream=snippet):
                self.assertIn(snippet, UPSTREAM_HANDLER)
        self.assertTrue(
            "LOST_ENGINE" in HOOKS + GAMEPLAY,
            "upstream Lost Engine has golem-target suppression, cooldown acceleration, "
            "jump/crouch-dash, +35% crit and lightning gear punishment; port runtime hooks lack it",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
