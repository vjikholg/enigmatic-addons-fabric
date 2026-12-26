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

    def test_illusion_lantern_sharing_remains_disabled(self):
        after = HOOKS[HOOKS.index("public static void afterDamage("):]
        self.assertIn("Illusion Lantern damage sharing is intentionally disabled", after)


if __name__ == "__main__":
    unittest.main()
