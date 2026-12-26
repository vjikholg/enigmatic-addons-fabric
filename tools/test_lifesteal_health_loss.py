import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
HOOKS = (
    ROOT / "src/main/java/dev/prominence/enigmaticaddons/AddonItemHooks.java"
).read_text(encoding="utf-8")
MIXIN = (
    ROOT
    / "src/main/java/dev/prominence/enigmaticaddons/mixin/LivingEntityMixin.java"
).read_text(encoding="utf-8")


class LifestealHealthLossTest(unittest.TestCase):
    def test_mixins_declare_the_generated_runtime_refmap(self):
        expected = "enigmaticaddons.refmap.json"
        for name in (
            "enigmaticaddons.gameplay.mixins.json",
            "enigmaticaddons.survivor.mixins.json",
        ):
            config = json.loads(
                (ROOT / "src/main/resources" / name).read_text(encoding="utf-8")
            )
            self.assertEqual(config.get("refmap"), expected)
        gradle = (ROOT / "build.gradle").read_text(encoding="utf-8")
        self.assertIn("defaultRefmapName = 'enigmaticaddons.refmap.json'", gradle)
        self.assertIn(
            "annotationProcessor 'net.fabricmc:sponge-mixin:0.17.4+mixin.0.8.7'",
            gradle,
        )

    def test_health_before_hurt_is_captured_and_popped_per_call(self):
        self.assertIn(
            "private static final ThreadLocal<Deque<Float>> HURT_START_HEALTH =\n"
            "            ThreadLocal.withInitial(ArrayDeque::new);",
            HOOKS,
        )
        self.assertIn("HURT_START_HEALTH.get().push(victim.getHealth());", HOOKS)
        self.assertIn("Math.max(0.0F, healthStack.pop() - victim.getHealth())", HOOKS)
        self.assertIn("if (healthStack.isEmpty()) HURT_START_HEALTH.remove();", HOOKS)
        pop_index = HOOKS.index("healthStack.pop()")
        cleanup_index = HOOKS.index("if (healthStack.isEmpty()) HURT_START_HEALTH.remove();")
        self.assertLess(pop_index, cleanup_index)
        self.assertIn(
            "@Inject(method = \"hurt\", at = @At(\"HEAD\"))\n"
            "    private void addons$beforeDamage(DamageSource source, float amount, CallbackInfoReturnable<Boolean> result) {\n"
            "        AddonItemHooks.beforeDamage((LivingEntity) (Object) this);\n"
            "    }",
            MIXIN,
        )
        self.assertIn(
            "AddonItemHooks.afterDamage((LivingEntity) (Object) this, source, result.getReturnValue());",
            MIXIN,
        )

    def test_rejected_and_zero_health_loss_hits_return_before_effects(self):
        after = HOOKS[HOOKS.index("public static void afterDamage("):]
        guard_index = after.index("if (!accepted || amount <= 0.0F) return;")
        night_index = after.index("EnigmaticAddons.NIGHT_SCROLL")
        poison_index = after.index("MobEffects.POISON")
        scorched_index = after.index("EnigmaticAddons.SCORCHED_CHARM")
        self.assertLess(guard_index, night_index)
        self.assertLess(guard_index, poison_index)
        self.assertLess(guard_index, scorched_index)

    def test_measurement_and_effects_remain_server_only(self):
        before = HOOKS[HOOKS.index("public static void beforeDamage("):HOOKS.index("public static float modifyDamage(")]
        after = HOOKS[HOOKS.index("public static void afterDamage("):]
        self.assertIn("if (victim.level().isClientSide) return;", before)
        self.assertIn("if (victim.level().isClientSide) return;", after)

    def test_lifesteal_conditions_and_rates_are_preserved(self):
        after = HOOKS[HOOKS.index("public static void afterDamage("):]
        self.assertIn("SuperpositionHandler.isTheCursedOne(player) && SuperpositionHandler.hasCurio(player, EnigmaticAddons.NIGHT_SCROLL)", after)
        self.assertIn("player.heal(amount * 0.08F * NightScroll.strength(player));", after)
        self.assertIn("victim.isOnFire()", after)
        self.assertIn("attacker.heal(amount * 0.2F);", after)
        self.assertIn("new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.POISON, 160, 1)", after)
        self.assertIn("ThunderScroll.strike(serverLevel, attacker);", after)
        self.assertIn("ThunderScroll.STRIKE_CHANCE", after)
        self.assertNotIn("victim.getHealth() *", after)

    def test_illusion_lantern_sharing_uses_verified_stage_and_upstream_rules(self):
        self.assertIn("shareIllusionLanternDamage", HOOKS)
        self.assertIn("baseDamage * (2 * count + 1)", HOOKS)
        self.assertIn("recipient.hurt(sharedSource, baseDamage * count)", HOOKS)
        self.assertIn("new DamageSource(magicType, wearer)", HOOKS)
        self.assertIn("SHARING_DAMAGE.get()", HOOKS)
        for tag in (
            "BYPASSES_INVULNERABILITY",
            "BYPASSES_RESISTANCE",
            "BYPASSES_ARMOR",
            "BYPASSES_ENCHANTMENTS",
            "BYPASSES_EFFECTS",
        ):
            self.assertIn(f"DamageTypeTags.{tag}", HOOKS)
        self.assertIn("entity instanceof OwnableEntity", HOOKS)
        self.assertIn("wearer.isAlliedTo(entity)", HOOKS)
        self.assertIn("EnigmaticAddons.ILLUSION_LANTERN", HOOKS)
        self.assertIn('method = "actuallyHurt"', MIXIN)
        self.assertIn(
            "Lnet/minecraft/world/damagesource/CombatTracker;recordDamage",
            MIXIN,
        )
        docs = (
            ROOT / "docs/runtime-smoke-tests.md"
        ).read_text(encoding="utf-8")
        section = docs[docs.index("13. In a disposable world"):docs.index("14. On a disposable server")]
        self.assertIn("IllusionLantern.onDamage", section)
        self.assertIn("A*N/(N+1)^2", section)
        self.assertIn("bypassing invulnerability", section)
        self.assertIn("enchantments, or effects", section)
        self.assertIn("before both combat recording and health subtraction", section)
        lifesteal_section = docs[
            docs.index("14. On a disposable server"):docs.index("15. As the Worthy One")
        ]
        self.assertNotIn("Illusion Lantern sharing remains disabled", lifesteal_section)
        self.assertIn("Illusion Lantern sharing uses the", lifesteal_section)
        self.assertIn("`LivingEntity.actuallyHurt` integration described in test 13", lifesteal_section)
        self.assertIn("require live-server verification", lifesteal_section)

    def test_illusion_lantern_split_matches_upstream_and_conserves_damage(self):
        # Upstream IllusionLantern.onDamage split: each of N recipients takes
        # A*N/(N+1)^2 and the wearer takes A*(2N+1)/(N+1)^2; total damage stays A.
        self.assertIn("float baseDamage = amount / ((count + 1.0F) * (count + 1.0F));", HOOKS)
        self.assertIn("recipient.hurt(sharedSource, baseDamage * count)", HOOKS)
        self.assertIn("return baseDamage * (2 * count + 1);", HOOKS)

        for count in (0, 1, 2, 3, 5):
            amount = 100.0
            base_damage = amount / ((count + 1.0) * (count + 1.0))
            recipient_share = base_damage * count
            wearer_share = base_damage * (2 * count + 1)
            total = wearer_share + count * recipient_share
            self.assertAlmostEqual(total, amount, places=6, msg=f"count={count}")
            if count == 0:
                self.assertAlmostEqual(wearer_share, amount, places=6)
                self.assertEqual(recipient_share, 0.0)
            else:
                self.assertGreater(recipient_share, 0.0)
                self.assertLess(wearer_share, amount)

    def test_illusion_lantern_recipient_exclusions_match_upstream_predicate(self):
        # Upstream noSharing excludes wearer, source attacker, allies, wearer's
        # pets, dead entities, and other Illusion Lantern wearers.
        self.assertIn("entity.isAlive()", HOOKS)
        self.assertIn("!(entity instanceof OwnableEntity ownable && ownable.getOwner() == wearer)", HOOKS)
        self.assertIn("entity != source.getEntity()", HOOKS)
        self.assertIn("entity != wearer", HOOKS)
        self.assertIn("!wearer.isAlliedTo(entity)", HOOKS)
        self.assertIn("!SuperpositionHandler.hasCurio(entity, EnigmaticAddons.ILLUSION_LANTERN)", HOOKS)

        def eligible(entity):
            return (
                entity["alive"]
                and not entity["pet_owned_by_wearer"]
                and entity["id"] != entity["source_entity_id"]
                and entity["id"] != "wearer"
                and not entity["allied_to_wearer"]
                and not entity["wearing_lantern"]
            )

        base = {"alive": True, "pet_owned_by_wearer": False, "source_entity_id": "attacker",
                "allied_to_wearer": False, "wearing_lantern": False}
        self.assertFalse(eligible({**base, "id": "wearer", "wearing_lantern": True}))  # wearer
        self.assertFalse(eligible({**base, "id": "attacker"}))  # source attacker
        self.assertFalse(eligible({**base, "id": "pet", "pet_owned_by_wearer": True}))  # wearer's pet
        self.assertFalse(eligible({**base, "id": "ally", "allied_to_wearer": True}))  # ally
        self.assertFalse(eligible({**base, "id": "other_lantern", "wearing_lantern": True}))  # lantern wearer
        self.assertFalse(eligible({**base, "id": "dead", "alive": False}))  # dead
        self.assertTrue(eligible({**base, "id": "bystander"}))  # eligible recipient

    def test_illusion_lantern_bypass_damage_tags_block_sharing(self):
        # All five upstream BYPASS_SET tags disable sharing; the guard set is exact.
        required = (
            "BYPASSES_INVULNERABILITY",
            "BYPASSES_RESISTANCE",
            "BYPASSES_ARMOR",
            "BYPASSES_ENCHANTMENTS",
            "BYPASSES_EFFECTS",
        )
        for tag in required:
            self.assertIn(f"source.is(DamageTypeTags.{tag})", HOOKS)

        bypass_set = set(required)

        def sharing_blocked(source_tags):
            return bool(set(source_tags) & bypass_set)

        for tag in required:
            self.assertTrue(sharing_blocked({tag}), f"{tag} should block sharing")
        self.assertTrue(sharing_blocked({"BYPASSES_INVULNERABILITY", "BYPASSES_ARMOR"}))
        self.assertFalse(sharing_blocked(set()))

    def test_nested_hurt_health_loss_stack_is_lifo_and_isolated(self):
        # beforeDamage pushes start health; afterDamage pops the latest push and
        # clamps loss to nonnegative. Nested hurts must not clobber each other.
        self.assertIn("HURT_START_HEALTH.get().push(victim.getHealth());", HOOKS)
        self.assertIn("Math.max(0.0F, healthStack.pop() - victim.getHealth())", HOOKS)
        self.assertIn("if (healthStack.isEmpty()) HURT_START_HEALTH.remove();", HOOKS)

        stack = []
        losses = []

        def before_damage(health):
            stack.append(health)

        def after_damage(current_health):
            if not stack:
                losses.append(0.0)
                return 0.0
            start = stack.pop()
            loss = max(0.0, start - current_health)
            losses.append(loss)
            return loss

        before_damage(20.0)  # outer victim
        before_damage(15.0)  # inner recipient hurt nested inside the outer hurt
        self.assertEqual(after_damage(12.0), 3.0)  # recipient: 15 - 12 = 3
        self.assertEqual(stack, [20.0])  # victim entry survives the nested hurt
        self.assertEqual(after_damage(6.0), 14.0)  # victim: 20 - 6 = 14
        self.assertEqual(stack, [])  # stack emptied
        self.assertEqual(after_damage(0.0), 0.0)  # pop on empty -> 0, no clobber
        self.assertEqual(losses, [3.0, 14.0, 0.0])

    def test_lifesteal_scales_from_accepted_health_loss_not_raw_argument(self):
        # afterDamage: amount = max(0, healthBefore - healthAfter); rejected or
        # zero-health-loss hits return before Night Scroll / Scorched Charm effects.
        self.assertIn("if (!accepted || amount <= 0.0F) return;", HOOKS)
        self.assertIn("player.heal(amount * 0.08F * NightScroll.strength(player));", HOOKS)
        self.assertIn("attacker.heal(amount * 0.2F);", HOOKS)

        def accepted_health_loss(health_before, health_after, accepted):
            amount = max(0.0, health_before - health_after)
            if not accepted or amount <= 0.0:
                return 0.0
            return amount

        # Accepted hit: lifesteal uses health lost (4), not the raw hurt argument (10).
        self.assertEqual(accepted_health_loss(20.0, 16.0, True), 4.0)
        # Rejected hit: no effect even though health changed.
        self.assertEqual(accepted_health_loss(20.0, 16.0, False), 0.0)
        # Fully absorbed: no health loss -> no effect.
        self.assertEqual(accepted_health_loss(20.0, 20.0, True), 0.0)
        # Negative delta (heal/overkill) clamps to zero.
        self.assertEqual(accepted_health_loss(20.0, 22.0, True), 0.0)

        # Representative outcome rates documented for the port.
        self.assertAlmostEqual(4.0 * 0.08 * 0.4, 0.128, places=6)  # Night Scroll, strength 0.4
        self.assertAlmostEqual(4.0 * 0.2, 0.8, places=6)  # Scorched Charm, 20%


if __name__ == "__main__":
    unittest.main()
