from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (
    ROOT / "src/main/java/dev/prominence/enigmaticaddons/ChaosElytra.java"
).read_text(encoding="utf-8")


def method_body(signature):
    start = SOURCE.find(signature)
    assert start != -1, f"missing method: {signature}"
    body_start = SOURCE.find("{", start)
    depth = 0
    for index in range(body_start, len(SOURCE)):
        if SOURCE[index] == "{":
            depth += 1
        elif SOURCE[index] == "}":
            depth -= 1
            if depth == 0:
                return SOURCE[body_start + 1 : index]
    raise AssertionError(f"unterminated method: {signature}")


class ChaosElytraFlightTest(unittest.TestCase):
    def test_registers_fabric_custom_elytra_hook(self):
        self.assertIn(
            "EntityElytraEvents.CUSTOM.register(ChaosElytra::useCustomElytra);",
            SOURCE,
        )
        self.assertIn("import net.fabricmc.fabric.api.entity.event.v1.EntityElytraEvents;", SOURCE)

    def test_flight_requires_equipped_usable_trinket(self):
        self.assertIn(
            "SuperpositionHandler.getCurioStack(player, EnigmaticAddons.CHAOS_ELYTRA)",
            SOURCE,
        )
        self.assertIn("if (stack == null || !ElytraItem.isFlyEnabled(stack)) {", SOURCE)
        self.assertIn("return false;", SOURCE)

    def test_eligibility_rejects_non_players_and_non_worthy_players(self):
        flight = method_body("private static boolean useCustomElytra(")
        eligibility = flight[: flight.find("ItemStack stack =")]
        self.assertIn("!(entity instanceof Player player)", eligibility)
        self.assertIn("SuperpositionHandler.isTheWorthyOne(player)", eligibility)
        self.assertIn("return false;", eligibility)

    def test_eligibility_checks_worthy_gate_and_stack_boolean_before_durability(self):
        flight = method_body("private static boolean useCustomElytra(")
        worthy = flight.find("SuperpositionHandler.isTheWorthyOne(player)")
        curio = flight.find("SuperpositionHandler.getCurioStack(")
        fly_enabled = flight.find("ElytraItem.isFlyEnabled(stack)")
        durability = flight.find("stack.hurtAndBreak(")
        self.assertNotEqual(worthy, -1)
        self.assertNotEqual(curio, -1)
        self.assertNotEqual(fly_enabled, -1)
        self.assertNotEqual(durability, -1)
        self.assertLess(worthy, curio)
        self.assertLess(curio, fly_enabled)
        self.assertLess(fly_enabled, durability)

    def test_durability_and_flight_event_stay_inside_server_tick_gate(self):
        flight = method_body("private static boolean useCustomElytra(")
        gate = flight.find("if (tickElytra && !player.level().isClientSide) {")
        self.assertNotEqual(gate, -1)
        self.assertGreater(flight.find("stack.hurtAndBreak("), gate)
        self.assertGreater(flight.find("GameEvent.ELYTRA_GLIDE"), gate)
        self.assertLess(gate, flight.find("return true;"))

    def test_does_not_fake_or_require_chest_equipment(self):
        for forbidden in ("getItemBySlot(EquipmentSlot.CHEST)", "setItemSlot(EquipmentSlot.CHEST)", "Items.ELYTRA"):
            self.assertNotIn(forbidden, SOURCE)

    def test_leaves_flight_start_to_vanilla_and_fabric(self):
        # The hook must not start flight or send packets itself, which keeps
        # vanilla validation/server authority and avoids duplicate initiation.
        for forbidden in ("startFallFlying(", "ServerboundPlayerCommandPacket", "setSharedFlag("):
            self.assertNotIn(forbidden, SOURCE)

    def test_durability_and_events_are_server_only_and_gated(self):
        self.assertIn("if (tickElytra && !player.level().isClientSide) {", SOURCE)
        self.assertIn("int nextFlightTick = player.getFallFlyingTicks() + 1;", SOURCE)
        self.assertIn("if (nextFlightTick % 10 == 0) {", SOURCE)
        self.assertIn("if (nextFlightTick % 20 == 0) {", SOURCE)
        self.assertIn(
            "stack.hurtAndBreak(1, player, wearer -> wearer.broadcastBreakEvent(EquipmentSlot.CHEST));",
            SOURCE,
        )
        self.assertIn("player.gameEvent(GameEvent.ELYTRA_GLIDE);", SOURCE)

    def test_no_forge_curios_or_client_only_annotations(self):
        for forbidden in ("net.minecraftforge", "top.theillusivec4", "@OnlyIn"):
            self.assertNotIn(forbidden, SOURCE)


if __name__ == "__main__":
    unittest.main()
