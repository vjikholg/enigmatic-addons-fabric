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

    def test_impact_is_not_inferred_without_server_boost_state(self):
        self.assertIn("no server-authoritative", SOURCE)
        self.assertIn("boost-state packet/API", SOURCE)
        self.assertNotIn("chaosDescending", SOURCE)
        self.assertNotIn("TransientPlayerData", SOURCE)

    def test_impact_blockers_and_ordinary_fall_safety_are_documented(self):
        docs = (ROOT / "docs/runtime-smoke-tests.md").read_text(encoding="utf-8")
        section = docs.split("\n15a.", 1)[0].split("\n15.", 1)[1]
        for expected in (
            "isElytraBoosting()",
            "no boost-state packet or server-readable transient flag",
            "no equivalent server fall-event",
            "descending-power exponent/cooldown values",
            "no impact attack runs, including on ordinary falls",
        ):
            self.assertIn(expected, section)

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
