from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (
    ROOT / "src/main/java/dev/prominence/enigmaticaddons/ChaosElytra.java"
).read_text(encoding="utf-8")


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
