from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (
    ROOT / "src/main/java/dev/prominence/enigmaticaddons/ChaosElytra.java"
).read_text(encoding="utf-8")


def tick_body():
    start = SOURCE.find("public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {")
    assert start != -1
    return SOURCE[start:]


class ChaosElytraTickSafetyTest(unittest.TestCase):
    def test_tick_has_no_unconditional_area_damage_loop(self):
        tick = tick_body()
        for forbidden in ("getEntitiesOfClass", "damageSources()", ".hurt(", "for (LivingEntity"):
            self.assertNotIn(forbidden, tick)

    def test_guarded_descent_damage_is_documented_as_unported(self):
        self.assertIn("guarded descent/fall events", SOURCE)
        self.assertIn("remains unported", SOURCE)

    def test_server_side_guard_is_retained(self):
        tick = tick_body()
        self.assertIn("if (!(entity instanceof Player player) || player.level().isClientSide) {", tick)
        self.assertIn("return;", tick)

    def test_crouch_flight_boost_and_durability_are_retained(self):
        tick = tick_body()
        self.assertIn(
            "if (player.isFallFlying() && player.isCrouching() && player.tickCount % 20 == 0) {",
            tick,
        )
        self.assertIn("if (player.isSprinting()) {", tick)
        self.assertIn("player.push(", tick)
        self.assertIn(
            "stack.hurtAndBreak(1, player, wearer -> wearer.broadcastBreakEvent(EquipmentSlot.CHEST));",
            tick,
        )


if __name__ == "__main__":
    unittest.main()
