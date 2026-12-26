"""Combat trinket parity tests (test-only slice).

Compares the Fabric implementations of the behavior-heavy trinkets
Hunter Scroll, Night Scroll, Bless Ring, Broken Ring, Revival Leaf,
Scorched Charm and Thunder Scroll against their registered source
behavior. Every case is pinned to exact strings extracted from the
Fabric source so behavior claims are never invented.

Run only this file:

    python tools/test_combat_trinket_parity.py

The final class compares selected upstream behavior against the local port.
Assertions fail on regressions; a passing run does not replace live gameplay
verification.
"""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
UPSTREAM_ROOT = Path(
    "G:/projects/enigmatic-addons-upstream-reference/src/main/java/"
    "auviotre/enigmatic/addon"
)


def read(name):
    return (ROOT / "src/main/java/dev/prominence/enigmaticaddons" / name).read_text(
        encoding="utf-8"
    )


def read_upstream(name):
    return (UPSTREAM_ROOT / name).read_text(encoding="utf-8")


ADDONS = read("EnigmaticAddons.java")
HOOKS = read("AddonItemHooks.java")
GAMEPLAY = read("AddonGameplay.java")
HUNTER = read("HunterScroll.java")
NIGHT = read("NightScroll.java")
BLESS = read("BlessRing.java")
BROKEN = read("BrokenRing.java")
REVIVAL = read("RevivalLeaf.java")
SCORCHED = read("ScorchedCharm.java")
THUNDER = read("ThunderScroll.java")
LIVING_MIXIN = read("mixin/LivingEntityMixin.java")

EXPECTED_TRINKETS = [
    ("hunter_scroll", "HUNTER_SCROLL"),
    ("night_scroll", "NIGHT_SCROLL"),
    ("bless_ring", "BLESS_RING"),
    ("broken_ring", "BROKEN_RING"),
    ("revival_leaf", "REVIVAL_LEAF"),
    ("scorched_charm", "SCORCHED_CHARM"),
    ("thunder_scroll", "THUNDER_SCROLL"),
]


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


def block_from(source, start_marker):
    """Return the brace-balanced block beginning at start_marker."""
    start = source.find(start_marker)
    assert start != -1, f"missing block marker: {start_marker}"
    brace_start = source.find("{", start)
    assert brace_start != -1, f"no opening brace after: {start_marker}"
    depth = 0
    for index in range(brace_start, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[brace_start + 1 : index]
    raise AssertionError(f"unterminated block for marker: {start_marker}")


class TrinketRegistrationTest(unittest.TestCase):
    """Verify each combat trinket is registered as a trinket."""

    def test_all_seven_trinkets_registered(self):
        for item_id, field in EXPECTED_TRINKETS:
            with self.subTest(item_id=item_id):
                self.assertIn(
                    f'registerTrinket("{item_id}", {field});',
                    ADDONS,
                    f"{item_id} is not registered via registerTrinket",
                )

    def test_registered_fields_are_trinket_instances(self):
        for item_id, field in EXPECTED_TRINKETS:
            with self.subTest(item_id=item_id):
                self.assertIn(
                    f"public static final ItemBaseCurio {field} = ",
                    ADDONS,
                    f"{field} is not declared as an ItemBaseCurio field",
                )

    def test_hunter_scroll_registration_uses_register_trinket(self):
        self.assertIn('registerTrinket("hunter_scroll", HUNTER_SCROLL);', ADDONS)

    def test_night_scroll_registration_uses_register_trinket(self):
        self.assertIn('registerTrinket("night_scroll", NIGHT_SCROLL);', ADDONS)

    def test_bless_ring_registration_uses_register_trinket(self):
        self.assertIn('registerTrinket("bless_ring", BLESS_RING);', ADDONS)

    def test_broken_ring_registration_uses_register_trinket(self):
        self.assertIn('registerTrinket("broken_ring", BROKEN_RING);', ADDONS)

    def test_revival_leaf_registration_uses_register_trinket(self):
        self.assertIn('registerTrinket("revival_leaf", REVIVAL_LEAF);', ADDONS)

    def test_scorched_charm_registration_uses_register_trinket(self):
        self.assertIn('registerTrinket("scorched_charm", SCORCHED_CHARM);', ADDONS)

    def test_thunder_scroll_registration_uses_register_trinket(self):
        self.assertIn('registerTrinket("thunder_scroll", THUNDER_SCROLL);', ADDONS)


class HunterScrollTest(unittest.TestCase):
    """Hunter Scroll: kill-count damage reduction, species multiplier, armor bypass exclusion."""

    def test_count_bonus_is_hunter_count_divided_by_100(self):
        self.assertIn(
            'stack.getTag().getInt("HunterCount") / 100.0F', HUNTER
        )

    def test_record_kill_caps_hunter_count_at_200(self):
        self.assertIn(
            'tag.putInt("HunterCount", Math.min(200, tag.getInt("HunterCount") + 1));',
            HUNTER,
        )

    def test_species_uses_power_0_7(self):
        self.assertIn(
            'Math.floor(0.5 + Math.pow(stack.getTag().getList("HunterList", 10).size(), 0.7))',
            HUNTER,
        )

    def test_damage_reduction_excludes_bypasses_armor(self):
        hooks = method_body(
            HOOKS,
            "public static float modifyDamage(LivingEntity victim, DamageSource source, float amount) {",
        )
        # The bypasses_armor exclusion precedes the hunter block; check it guards
        # the hunter damage reduction.
        hunter_guard = hooks[
            hooks.find("!source.is(net.minecraft.tags.DamageTypeTags.BYPASSES_ARMOR)") :
        ]
        hunter_guard = hunter_guard[: hunter_guard.find("}")]
        self.assertIn("var hunter = SuperpositionHandler.getCurioStack(victim, EnigmaticAddons.HUNTER_SCROLL);", hunter_guard)
        self.assertIn(
            "amount = Math.max(0, amount - HunterScroll.countBonus(hunter));",
            hunter_guard,
        )
        self.assertIn(
            "amount *= Math.max(0, 1 - 0.01F * HunterScroll.speciesBonus(hunter));",
            hunter_guard,
        )

    def test_kill_tracking_wired_to_entity_death(self):
        self.assertIn(
            "ServerLivingEntityEvents.AFTER_DEATH.register", GAMEPLAY
        )
        self.assertIn("HunterScroll.recordKill(stack, victim);", GAMEPLAY)


class NightScrollTest(unittest.TestCase):
    """Night Scroll: darkness-strength damage reduction, Cursed One lifesteal, active state."""

    def test_active_requires_cursed_one_or_blessed(self):
        self.assertIn(
            "return SuperpositionHandler.isTheCursedOne(player) || BlessRing.isBlessed(player);",
            NIGHT,
        )

    def test_strength_default_is_0_4(self):
        self.assertIn("if (!active(player)) return 0.4F;", NIGHT)

    def test_strength_is_2_0_under_darkness(self):
        self.assertIn(
            "if (player.hasEffect(MobEffects.DARKNESS)) return 2.0F;", NIGHT
        )

    def test_strength_scales_with_brightness(self):
        self.assertIn(
            "return 0.4F + 0.1F * (16 - player.level().getLightEngine().getRawBrightness(player.blockPosition(), 8));",
            NIGHT,
        )

    def test_victim_damage_reduction_uses_0_16_multiplier(self):
        hooks = method_body(
            HOOKS,
            "public static float modifyDamage(LivingEntity victim, DamageSource source, float amount) {",
        )
        night_section = hooks[
            hooks.find(
                "SuperpositionHandler.hasCurio(player, EnigmaticAddons.NIGHT_SCROLL) && NightScroll.active(player)"
            ) :
        ]
        night_section = night_section[: night_section.find("}")]
        self.assertIn(
            "amount *= 1.0F - 0.16F * NightScroll.strength(player);", night_section
        )

    def test_attacker_lifesteal_requires_cursed_one_and_night_scroll(self):
        after = method_body(
            HOOKS,
            "public static void afterDamage(LivingEntity victim, DamageSource source, boolean accepted) {",
        )
        night_section = after[
            after.find(
                "SuperpositionHandler.isTheCursedOne(player) && SuperpositionHandler.hasCurio(player, EnigmaticAddons.NIGHT_SCROLL)"
            ) :
        ]
        night_section = night_section[: night_section.find("}")]
        self.assertIn(
            "player.heal(amount * 0.08F * NightScroll.strength(player));",
            night_section,
        )

    def test_tick_applies_darkness_when_inactive(self):
        tick = method_body(NIGHT, "public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {")
        self.assertIn(
            "if (entity.level().isClientSide || !(entity instanceof Player player)) return;", tick
        )
        self.assertIn(
            "player.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 20));", tick
        )

    def test_tick_adds_attack_damage_modifier_when_active(self):
        tick = method_body(NIGHT, "public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {")
        self.assertIn(
            'new AttributeModifier(DAMAGE_ID, "Dark bonus", amount, AttributeModifier.Operation.MULTIPLY_TOTAL)',
            tick,
        )
        self.assertIn("double amount = active(player) ? 0.2 * strength(player) : 0;", tick)

    def test_on_unequip_removes_damage_modifier(self):
        self.assertIn(
            "attack.removeModifier(DAMAGE_ID);",
            method_body(NIGHT, "public void onUnequip(ItemStack stack, SlotReference slot, LivingEntity entity) {"),
        )


class BlessRingTest(unittest.TestCase):
    """Bless Ring: suffering thresholds, healing, damage reduction/increase, equip guards, betrayal state."""

    def test_level_thresholds_are_0_10_25_45_75_99_5(self):
        self.assertIn("double[] thresholds = {0, 10, 25, 45, 75, 99.5};", BLESS)

    def test_level_counts_met_thresholds_and_clamps_1_to_6(self):
        tick = method_body(BLESS, "public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {")
        # Check the full tick body for the threshold logic rather than slicing a
        # sub-block that contains nested braces (the array initializer).
        self.assertIn(
            "for (double threshold : thresholds) if (suffering >= threshold) level++;",
            tick,
        )
        self.assertIn(
            'stack.getOrCreateTag().putInt(LEVEL, Math.min(6, Math.max(1, level + 1)));',
            tick,
        )
        self.assertIn("double suffering = SuperpositionHandler.getSufferingFraction(player) * 100;", tick)

    def test_healing_requires_level_above_1_and_health_below_90_percent(self):
        tick = method_body(BLESS, "public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {")
        heal_block = block_from(
            tick, "if (level > 1 && entity.tickCount % 20 == 0 && entity.getHealth() < entity.getMaxHealth() * 0.9F)"
        )
        self.assertIn(
            "float delta = entity.getMaxHealth() * 0.9F - entity.getHealth();", heal_block
        )
        self.assertIn(
            "entity.heal(Math.max(delta / 20 * Math.min(0.25F * (level - 1), 1.25F), 0.5F));",
            heal_block,
        )

    def test_victim_damage_reduction_scales_to_25_percent(self):
        hooks = method_body(
            HOOKS,
            "public static float modifyDamage(LivingEntity victim, DamageSource source, float amount) {",
        )
        bless_section = hooks[
            hooks.find(
                "SuperpositionHandler.hasCurio(victim, EnigmaticAddons.BLESS_RING)"
            ) :
        ]
        bless_section = bless_section[: bless_section.find("}")]
        self.assertIn(
            "amount *= 1.0F - 0.25F * Math.min(0.2F * level, 1.0F);", bless_section
        )

    def test_blessed_attacker_damage_increase_scales_to_25_percent(self):
        hooks = method_body(
            HOOKS,
            "public static float modifyDamage(LivingEntity victim, DamageSource source, float amount) {",
        )
        bless_attack_section = hooks[
            hooks.find("BlessRing.isBlessed(player)") :
        ]
        bless_attack_section = bless_attack_section[: bless_attack_section.find("}")]
        self.assertIn(
            "amount *= 1.0F + 0.2F * Math.min(0.25F * (level - 1), 1.0F);",
            bless_attack_section,
        )

    def test_can_equip_requires_player_not_cursed_not_broken_ring(self):
        can_equip = method_body(
            BLESS,
            "public boolean canEquip(ItemStack stack, SlotReference slot, LivingEntity entity) {",
        )
        self.assertIn("entity instanceof Player player", can_equip)
        self.assertIn("!SuperpositionHandler.isTheCursedOne(player)", can_equip)
        self.assertIn(
            "!SuperpositionHandler.hasCurio(player, EnigmaticAddons.BROKEN_RING)",
            can_equip,
        )
        self.assertIn("super.canEquip(stack, slot, entity)", can_equip)

    def test_can_unequip_requires_bound_relics(self):
        self.assertIn(
            "SuperpositionHandler.canUnequipBoundRelics(player)",
            method_body(
                BLESS,
                "public boolean canUnequip(ItemStack stack, SlotReference slot, LivingEntity entity) {",
            ),
        )

    def test_betrayal_duration_five_replaces_with_broken_ring(self):
        update = block_from(
            BLESS, "private static void updateBetrayal(ItemStack stack, Player player, SlotReference slot)"
        )
        self.assertIn("if (duration >= 5) {", update)
        self.assertIn(
            'slot.inventory().setItem(slot.index(), new ItemStack(EnigmaticAddons.BROKEN_RING));',
            update,
        )


class BrokenRingTest(unittest.TestCase):
    """Broken Ring: mutual exclusion with Bless Ring (cannot equip while blessed)."""

    def test_can_equip_requires_player_and_not_blessed(self):
        can_equip = method_body(
            BROKEN,
            "public boolean canEquip(ItemStack stack, SlotReference slot, LivingEntity entity) {",
        )
        self.assertIn("entity instanceof Player player", can_equip)
        self.assertIn("!BlessRing.isBlessed(player)", can_equip)
        self.assertIn("super.canEquip(stack, slot, entity)", can_equip)

    def test_can_unequip_requires_bound_relics(self):
        self.assertIn(
            "SuperpositionHandler.canUnequipBoundRelics(player)",
            method_body(
                BROKEN,
                "public boolean canUnequip(ItemStack stack, SlotReference slot, LivingEntity entity) {",
            ),
        )


class RevivalLeafTest(unittest.TestCase):
    """Revival Leaf: wither immunity, fire/projectile resistance, cooldown state, poison-on-hit."""

    def test_cooldown_is_200_when_reduced_else_320(self):
        self.assertIn(
            "return player != null && reducedCooldowns.test(player) ? 200 : 320;",
            REVIVAL,
        )

    def test_immunity_list_includes_wither(self):
        self.assertIn('immunityList.add(DamageTypes.WITHER);', REVIVAL)

    def test_resistance_fire_types_use_2_0_multiplier(self):
        for damage_type in (
            "DamageTypes.IN_FIRE",
            "DamageTypes.ON_FIRE",
            "DamageTypes.LAVA",
            "DamageTypes.HOT_FLOOR",
            "DamageTypes.FIREBALL",
        ):
            self.assertIn(f"resistanceList.put({damage_type}, () -> 2.0F);", REVIVAL)

    def test_resistance_mob_projectile_uses_1_5_multiplier(self):
        self.assertIn(
            'resistanceList.put(DamageTypes.MOB_PROJECTILE, () -> 1.5F);', REVIVAL
        )

    def test_modify_damage_wither_is_zero(self):
        hooks = method_body(
            HOOKS,
            "public static float modifyDamage(LivingEntity victim, DamageSource source, float amount) {",
        )
        revival_section = hooks[
            hooks.find("SuperpositionHandler.hasCurio(victim, EnigmaticAddons.REVIVAL_LEAF)") :
        ]
        revival_section = revival_section[: revival_section.find("}")]
        self.assertIn("if (source.is(DamageTypes.WITHER)) return 0.0F;", revival_section)
        self.assertIn("amount *= 0.5F;", revival_section)
        self.assertIn("amount /= 1.5F;", revival_section)

    def test_after_damage_poisons_victim_when_attacker_has_revival_leaf(self):
        after = method_body(
            HOOKS,
            "public static void afterDamage(LivingEntity victim, DamageSource source, boolean accepted) {",
        )
        revival_section = block_from(
            after,
            "if (!victim.level().isClientSide && amount > 0 && source.getEntity() instanceof LivingEntity attacker"
            + "\n                && SuperpositionHandler.hasCurio(attacker, EnigmaticAddons.REVIVAL_LEAF)) {",
        )
        self.assertIn(
            "victim.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.POISON, 160, 1));",
            revival_section,
        )
        self.assertIn("amount > 0", after)

    def test_tick_removes_hunger_wither_poison(self):
        tick = method_body(
            REVIVAL, "public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {"
        )
        self.assertIn("entity.removeEffect(MobEffects.HUNGER);", tick)
        self.assertIn("entity.removeEffect(MobEffects.WITHER);", tick)
        self.assertIn("entity.removeEffect(MobEffects.POISON);", tick)
        self.assertIn("entity.level().isClientSide", tick)

    def test_trigger_active_ability_requires_no_spellstone_cooldown(self):
        ability = method_body(
            REVIVAL, "public void triggerActiveAbility(Level level, ServerPlayer player, ItemStack stack) {"
        )
        self.assertIn(
            "if (SuperpositionHandler.hasSpellstoneCooldown(player)) return;", ability
        )
        self.assertIn("if (xp <= 10) return;", ability)


class ScorchedCharmTest(unittest.TestCase):
    """Scorched Charm: fire clearing, lava healing, fire damage immunity, lifesteal on hit."""

    def test_tick_clears_fire_and_heals_in_lava(self):
        tick = method_body(
            SCORCHED, "public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {"
        )
        self.assertIn("if (entity.isOnFire()) entity.clearFire();", tick)
        self.assertIn(
            "if (entity.isInLava() && entity.tickCount % 20 == 0) entity.heal(2.0F);",
            tick,
        )
        self.assertIn("entity.level().isClientSide", tick)

    def test_modify_damage_immune_to_fire_types(self):
        hooks = method_body(
            HOOKS,
            "public static float modifyDamage(LivingEntity victim, DamageSource source, float amount) {",
        )
        scorched_section = hooks[
            hooks.find("SuperpositionHandler.hasCurio(victim, EnigmaticAddons.SCORCHED_CHARM)") :
        ]
        scorched_section = scorched_section[: scorched_section.find("}")]
        # Source wraps the condition across two lines; check each conjunct.
        self.assertIn(
            "if (source.is(DamageTypes.IN_FIRE) || source.is(DamageTypes.ON_FIRE)", scorched_section
        )
        self.assertIn(
            "|| source.is(DamageTypes.HOT_FLOOR) || source.is(DamageTypes.LAVA)) return 0.0F;",
            scorched_section,
        )
        self.assertIn(
            "victim.getRandom().nextFloat() < (victim.isInLava() ? 0.2F : 0.1F)", scorched_section
        )

    def test_after_damage_attacker_heals_when_victim_on_fire(self):
        after = method_body(
            HOOKS,
            "public static void afterDamage(LivingEntity victim, DamageSource source, boolean accepted) {",
        )
        scorched_section = block_from(
            after,
            "if (!victim.level().isClientSide && amount > 0 && victim.isOnFire()"
            + "\n                && source.getEntity() instanceof LivingEntity attacker"
            + "\n                && SuperpositionHandler.hasCurio(attacker, EnigmaticAddons.SCORCHED_CHARM)) {",
        )
        self.assertIn("attacker.heal(amount * 0.2F);", scorched_section)


class ThunderScrollTest(unittest.TestCase):
    """Thunder Scroll: storm buffs, lightning immunity, 20% strike-on-hit, modifier cleanup."""

    def test_strike_chance_is_0_2(self):
        self.assertIn("public static final float STRIKE_CHANCE = 0.2F;", THUNDER)

    def test_tick_grants_speed_and_strength_while_thundering(self):
        tick = method_body(
            THUNDER, "public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {"
        )
        self.assertIn("if (!entity.level().isThundering()) {", tick)
        self.assertIn(
            'new AttributeModifier(SPEED_ID, "Thunder bonus", amount, AttributeModifier.Operation.MULTIPLY_TOTAL)',
            tick,
        )
        self.assertIn(
            'new AttributeModifier(STRENGTH_ID, "Thunder bonus", amount, AttributeModifier.Operation.MULTIPLY_TOTAL)',
            tick,
        )
        self.assertIn("double amount = 0.2;", tick)

    def test_modify_damage_immune_to_lightning_bolt(self):
        hooks = method_body(
            HOOKS,
            "public static float modifyDamage(LivingEntity victim, DamageSource source, float amount) {",
        )
        thunder_section = hooks[
            hooks.find("SuperpositionHandler.hasCurio(victim, EnigmaticAddons.THUNDER_SCROLL)") :
        ]
        thunder_section = thunder_section[: thunder_section.find("}")]
        # Source wraps the condition across two lines: `if (hasCurio(...) && source.is(LIGHTNING_BOLT)) return 0.0F;`
        self.assertIn(
            "&& source.is(DamageTypes.LIGHTNING_BOLT)) return 0.0F;", thunder_section
        )

    def test_after_damage_strikes_attacker_with_20_percent_chance(self):
        after = method_body(
            HOOKS,
            "public static void afterDamage(LivingEntity victim, DamageSource source, boolean accepted) {",
        )
        thunder_section = block_from(
            after,
            "if (!victim.level().isClientSide && amount > 0"
            + "\n                && victim instanceof Player wearer"
            + "\n                && ThunderScroll.has(wearer)"
            + "\n                && source.getEntity() instanceof LivingEntity attacker"
            + "\n                && attacker != victim"
            + "\n                && victim.getRandom().nextFloat() < ThunderScroll.STRIKE_CHANCE"
            + "\n                && victim.level() instanceof ServerLevel serverLevel) {",
        )
        self.assertIn("ThunderScroll.strike(serverLevel, attacker);", thunder_section)

    def test_strike_creates_lightning_bolt_at_attacker(self):
        strike = method_body(THUNDER, "public static void strike(ServerLevel serverLevel, LivingEntity attacker) {")
        self.assertIn("EntityType.LIGHTNING_BOLT.create(serverLevel)", strike)
        self.assertIn("bolt.moveTo(attacker.getX(), attacker.getY(), attacker.getZ());", strike)
        self.assertIn("serverLevel.addFreshEntity(bolt);", strike)

    def test_on_unequip_removes_speed_and_strength_modifiers(self):
        on_unequip = method_body(
            THUNDER, "public void onUnequip(ItemStack stack, SlotReference slot, LivingEntity entity) {"
        )
        self.assertIn("speed.removeModifier(SPEED_ID);", on_unequip)
        self.assertIn("strength.removeModifier(STRENGTH_ID);", on_unequip)


class ServerSideGuardsTest(unittest.TestCase):
    """Server-side guards: every combat-relevant tick/afterDamage gates on !isClientSide."""

    def test_all_trinket_ticks_guard_client_side(self):
        for source, name in (
            (NIGHT, "NightScroll"),
            (BLESS, "BlessRing"),
            (REVIVAL, "RevivalLeaf"),
            (SCORCHED, "ScorchedCharm"),
            (THUNDER, "ThunderScroll"),
        ):
            with self.subTest(trinket=name):
                tick = method_body(
                    source, "public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {"
                )
                self.assertIn(
                    "isClientSide", tick,
                    f"{name}.tick is missing a server-side isClientSide guard",
                )

    def test_modify_damage_is_server_only_through_before_damage(self):
        self.assertIn(
            "if (victim.level().isClientSide) return;",
            method_body(
                HOOKS,
                "public static void beforeDamage(LivingEntity victim) {",
            ),
        )
        self.assertIn(
            "HURT_START_HEALTH.get().push(victim.getHealth());",
            method_body(HOOKS, "public static void beforeDamage(LivingEntity victim) {"),
        )

    def test_after_damage_is_server_only(self):
        after = method_body(
            HOOKS,
            "public static void afterDamage(LivingEntity victim, DamageSource source, boolean accepted) {",
        )
        self.assertIn("if (victim.level().isClientSide) return;", after)

    def test_accepted_hit_gate_short_circuits_all_accepted_effects(self):
        after = method_body(
            HOOKS,
            "public static void afterDamage(LivingEntity victim, DamageSource source, boolean accepted) {",
        )
        gate = after.find("if (!accepted || amount <= 0.0F) return;")
        self.assertNotEqual(gate, -1)
        # Every accepted-hit effect must appear after the gate in the same method.
        accepted_tail = after[gate:]
        self.assertIn(
            "player.heal(amount * 0.08F * NightScroll.strength(player));", accepted_tail
        )
        self.assertIn(
            "victim.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.POISON, 160, 1));",
            accepted_tail,
        )
        self.assertIn("attacker.heal(amount * 0.2F);", accepted_tail)
        self.assertIn("ThunderScroll.strike(serverLevel, attacker);", accepted_tail)

    def test_hunter_damage_reduction_excluded_for_bypasses_armor(self):
        hooks = method_body(
            HOOKS,
            "public static float modifyDamage(LivingEntity victim, DamageSource source, float amount) {",
        )
        hunter_guard = hooks[
            hooks.find("!source.is(net.minecraft.tags.DamageTypeTags.BYPASSES_ARMOR)") :
        ]
        hunter_guard = hunter_guard[: hunter_guard.find("}")]
        self.assertIn("var hunter = SuperpositionHandler.getCurioStack(victim, EnigmaticAddons.HUNTER_SCROLL);", hunter_guard)
        self.assertIn(
            "amount = Math.max(0, amount - HunterScroll.countBonus(hunter));",
            hunter_guard,
        )
        self.assertIn(
            "amount *= Math.max(0, 1 - 0.01F * HunterScroll.speciesBonus(hunter));",
            hunter_guard,
        )


class UpstreamParityGapTest(unittest.TestCase):
    """Upstream-facing checks; failures identify behavior not covered by port checks above."""

    def test_scorched_charm_rarity_matches_upstream(self):
        upstream = read_upstream("contents/items/ScorchedCharm.java")
        self.assertIn("Rarity.EPIC", upstream)
        self.assertIn("Rarity.EPIC", SCORCHED)

    def test_scorched_charm_fire_resistance_property_matches_upstream(self):
        upstream = read_upstream("contents/items/ScorchedCharm.java")
        self.assertIn(".fireResistant()", upstream)
        self.assertIn(".fireResistant()", SCORCHED)

    def test_scorched_charm_cursed_and_blessed_interfaces_match_upstream(self):
        upstream = read_upstream("contents/items/ScorchedCharm.java")
        self.assertIn("implements ICursed, IBlessed", upstream)
        self.assertIn("implements ICursed, IBlessed", SCORCHED)

    def test_scorched_charm_retains_lava_movement_behavior(self):
        upstream = read_upstream("contents/items/ScorchedCharm.java")
        self.assertIn("entity.setOnGround(true)", upstream)
        self.assertIn("entity.getDeltaMovement().add(0.0, entity.isCrouching() ? -0.01 : 0.07, 0.0)", upstream)
        self.assertIn("entity.setOnGround(true)", SCORCHED)
        self.assertRegex(
            SCORCHED,
            r"entity\.setDeltaMovement\(\s*entity\.getDeltaMovement\(\)\s*"
            r"\.add\(0\.0,\s*entity\.isCrouching\(\) \? -0\.01 : 0\.07,\s*0\.0\)\s*\)",
        )

    def test_thunder_scroll_keeps_upstream_cursed_interface(self):
        upstream = read_upstream("contents/items/ThunderScroll.java")
        self.assertIn("implements ICursed, IBlessed", upstream)
        self.assertIn("implements ICursed, IBlessed", THUNDER)

    def test_thunder_scroll_keeps_upstream_equip_eligibility(self):
        upstream = read_upstream("contents/items/ThunderScroll.java")
        self.assertIn("SuperAddonHandler.isOKOne(player)", upstream)
        self.assertIn("SuperAddonHandler.isOKOne(player)", THUNDER)

    def test_thunder_scroll_keeps_upstream_damage_formula(self):
        upstream = read_upstream("contents/items/ThunderScroll.java")
        self.assertIn("public static float modify(LivingEntity target, float damage)", upstream)
        self.assertIn("public static float modify(LivingEntity target, float damage)", THUNDER)

    def test_revival_leaf_keeps_upstream_poisoned_nearby_marker(self):
        upstream = read_upstream("contents/items/RevivalLeaf.java")
        self.assertIn('putBoolean("RevivingPoisoned", true)', upstream)
        self.assertIn('putBoolean("RevivingPoisoned", true)', REVIVAL)

    def test_revival_leaf_keeps_upstream_flight_behavior(self):
        upstream = read_upstream("contents/items/RevivalLeaf.java")
        self.assertIn("player.addDeltaMovement(new Vec3(0, -0.012F, 0))", upstream)
        self.assertIn("player.addDeltaMovement(new Vec3(0, -0.012F, 0))", REVIVAL)


if __name__ == "__main__":
    unittest.main()
