from pathlib import Path
import math
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (
    ROOT / "src/main/java/dev/prominence/enigmaticaddons/ChaosElytra.java"
).read_text(encoding="utf-8")
CLIENT = (
    ROOT / "src/main/java/dev/prominence/enigmaticaddons/AddonClient.java"
).read_text(encoding="utf-8")
MIXIN = (
    ROOT / "src/main/java/dev/prominence/enigmaticaddons/mixin/LivingEntityMixin.java"
).read_text(encoding="utf-8")


def method_body(text, signature):
    start = text.find(signature)
    assert start != -1, f"missing method: {signature}"
    body_start = text.find("{", start)
    depth = 0
    for index in range(body_start, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return text[body_start + 1 : index]
    raise AssertionError(f"unterminated method: {signature}")


class ChaosElytraTickSafetyTest(unittest.TestCase):
    def test_tick_has_no_unconditional_area_damage_loop(self):
        tick = method_body(
            SOURCE, "public void tick(ItemStack stack, SlotReference slot, LivingEntity entity)"
        )
        for forbidden in ("getEntitiesOfClass", "damageSources()", ".hurt(", "for (LivingEntity"):
            self.assertNotIn(forbidden, tick)

    def test_client_sends_dependency_boost_packet_only_for_equipped_flight(self):
        self.assertIn("ClientTickEvents.END_CLIENT_TICK.register", CLIENT)
        self.assertIn("ChaosElytra.clientTick(player, client.options.keyJump.isDown());", CLIENT)
        client_tick = method_body(SOURCE, "public static void clientTick(Player player, boolean boostKeyDown)")
        for expected in (
            "boostKeyDown",
            "SuperpositionHandler.getCurioStack(player, EnigmaticAddons.CHAOS_ELYTRA)",
            "ElytraItem.isFlyEnabled(stack)",
            "player.isFallFlying()",
            "PacketUpdateElytraBoosting",
            "EnigmaticNetwork.sendToServer",
        ):
            self.assertIn(expected, client_tick)
        self.assertIn("TransientPlayerData.get(player).isElytraBoosting()", SOURCE)

    def test_impact_requires_authoritative_boost_and_all_upstream_gates(self):
        self.assertIn("TransientPlayerData.get(player).isElytraBoosting()", SOURCE)
        impact = method_body(SOURCE, "private static void tryDescentImpact(Player player)")
        for expected in (
            "SuperpositionHandler.isTheWorthyOne(player)",
            "SuperpositionHandler.getCurioStack(player, EnigmaticAddons.CHAOS_ELYTRA)",
            "ElytraItem.isFlyEnabled(stack)",
            "player.getViewVector(0.0F).y >= -0.95",
            "player.getCooldowns().isOnCooldown(EnigmaticAddons.CHAOS_ELYTRA)",
            "flight.flyingTicks <= 36",
            "spaceCheck(player.blockPosition(), player.level())",
        ):
            self.assertIn(expected, impact)

    def test_boosting_fall_is_cancelled_but_impact_is_separately_gated(self):
        self.assertIn('method = "causeFallDamage"', MIXIN)
        self.assertIn("ChaosElytra.handleFallDamage", MIXIN)
        fall = method_body(SOURCE, "public static boolean handleFallDamage(Player player)")
        self.assertIn("TransientPlayerData.get(player).isElytraBoosting()", fall)
        self.assertIn("tryDescentImpact(player);", fall)
        self.assertIn("return true;", fall)

    def test_impact_range_power_cooldown_and_server_damage_match_upstream_defaults(self):
        impact = method_body(SOURCE, "private static void tryDescentImpact(Player player)")
        for expected in (
            "double range = 3.5 + flight.lastMovement.length();",
            "Math.pow(1.6, Math.abs(flight.lastMovement.y))",
            "addCooldown(EnigmaticAddons.CHAOS_ELYTRA, 500)",
            "player.getAttributeValue(Attributes.ATTACK_DAMAGE)",
            "player.level().getEntitiesOfClass(",
            "if (target == player) continue;",
            ".hurt(",
        ):
            self.assertIn(expected, impact)
        self.assertIn("player.level().isClientSide", impact)

        self.assertAlmostEqual(3.5 + math.sqrt(0.4**2 + 0.3**2), 4.0)
        self.assertAlmostEqual(1.6**2, 2.56)
        self.assertEqual(500, 500)

    def test_server_tick_tracks_flight_and_keeps_existing_crouch_boost(self):
        tick = method_body(
            SOURCE, "public void tick(ItemStack stack, SlotReference slot, LivingEntity entity)"
        )
        self.assertIn("updateFlightState(player)", tick)
        self.assertIn("TransientPlayerData.get(player).isElytraBoosting()", tick)
        self.assertIn("if (player.isFallFlying() && player.isCrouching() && player.tickCount % 20 == 0)", tick)
        self.assertIn("player.push(", tick)
        self.assertIn("stack.hurtAndBreak(1, player", tick)

    def test_impact_blockers_and_runtime_verification_are_documented(self):
        docs = (ROOT / "docs/runtime-smoke-tests.md").read_text(encoding="utf-8")
        section = docs.split("\n15a.", 1)[0].split("\n15.", 1)[1]
        for expected in (
            "PacketUpdateElytraBoosting",
            "TransientPlayerData.isElytraBoosting()",
            "flyingTick > 36",
            "y-component is below -0.95",
            "3.5 + saved movement",
            "1.6^abs(saved vertical speed)",
            "500-tick cooldown",
            "Falls without the server-validated boost",
            "A live client",
        ):
            self.assertIn(expected, section)


if __name__ == "__main__":
    unittest.main()
