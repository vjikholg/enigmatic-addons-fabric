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
        self.assertIn("CombatTracker;recordDamage", MIXIN)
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
            docs.index("14. On a disposable server"):docs.index("15. While wearing the Chaos Elytra")
        ]
        self.assertNotIn("Illusion Lantern sharing remains disabled", lifesteal_section)
        self.assertIn("Illusion Lantern sharing uses the", lifesteal_section)
        self.assertIn("`LivingEntity.actuallyHurt` integration described in test 13", lifesteal_section)
        self.assertIn("require live-server verification", lifesteal_section)


if __name__ == "__main__":
    unittest.main()
