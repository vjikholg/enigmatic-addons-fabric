from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (
    ROOT / "src/main/java/dev/prominence/enigmaticaddons/CursedXPScroll.java"
).read_text(encoding="utf-8")


def modeled_absorption_mode(stored):
    # Mirrors isAbsorptionMode(CompoundTag) in CursedXPScroll.java.
    return True if stored is None else bool(stored)


class CursedXPScrollAbsorptionModeTest(unittest.TestCase):
    def test_absent_absorption_mode_defaults_to_true(self):
        self.assertIn(
            'return !tag.contains("AbsorptionMode") || tag.getBoolean("AbsorptionMode");',
            SOURCE,
        )
        self.assertTrue(modeled_absorption_mode(None))

    def test_explicit_false_and_true_are_preserved(self):
        self.assertFalse(modeled_absorption_mode(False))
        self.assertTrue(modeled_absorption_mode(True))

    def test_first_normal_use_toggles_default_absorption_on_to_off(self):
        self.assertIn(
            'tag.putBoolean("AbsorptionMode", !isAbsorptionMode(tag));',
            SOURCE,
        )
        self.assertNotIn('tag.putBoolean("AbsorptionMode", !tag.getBoolean("AbsorptionMode"));', SOURCE)
        first_toggle = not modeled_absorption_mode(None)
        self.assertFalse(first_toggle)

    def test_equipped_tick_uses_default_true_absorption_check(self):
        tick = SOURCE[SOURCE.find("public void tick("):]
        self.assertIn("if (isAbsorptionMode(tag)) {", tick)
        self.assertNotIn('tag.getBoolean("AbsorptionMode")', tick)

    def test_is_active_still_defaults_false_and_public_api_is_unchanged(self):
        self.assertIn('tag.putBoolean("IsActive", !tag.getBoolean("IsActive"));', SOURCE)
        self.assertIn('if (!tag.getBoolean("IsActive")) return;', SOURCE)
        for signature in (
            "public CursedXPScroll()",
            "public static int storedXp(ItemStack stack)",
            "public static double levelModifier(ItemStack stack)",
            "public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand)",
            "public void tick(ItemStack stack, SlotReference slot, LivingEntity entity)",
        ):
            self.assertIn(signature, SOURCE)

    def test_server_side_only_xp_mutation_safety_is_preserved(self):
        self.assertIn(
            "if (!(entity instanceof ServerPlayer player) || player.tickCount % 20 != 0) return;",
            SOURCE,
        )
        self.assertIn("int amount = Math.min(5, Math.min(available, MAX_STORED_XP - stored));", SOURCE)
        self.assertIn("if (amount > 0) {", SOURCE)
        self.assertIn("} else if (stored > 0) {", SOURCE)
        self.assertIn("int amount = Math.min(5, stored);", SOURCE)
        self.assertIn("return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);", SOURCE)


if __name__ == "__main__":
    unittest.main()
