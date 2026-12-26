from pathlib import Path
import math
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (
    ROOT
    / "src/main/java/dev/prominence/enigmaticaddons/ExtradimensionalScepter.java"
).read_text(encoding="utf-8")
MIXIN = (
    ROOT
    / "src/main/java/dev/prominence/enigmaticaddons/mixin/LivingEntityMixin.java"
).read_text(encoding="utf-8")


def method_body(signature):
    start = SOURCE.find(signature)
    assert start != -1, f"missing method signature {signature}"
    brace = SOURCE.find("{", start)
    depth = 0
    for index in range(brace, len(SOURCE)):
        if SOURCE[index] == "{":
            depth += 1
        elif SOURCE[index] == "}":
            depth -= 1
            if depth == 0:
                return SOURCE[brace:index + 1]
    raise AssertionError(f"unterminated method {signature}")


class ExtradimensionalScepterDecayTest(unittest.TestCase):
    def test_decay_is_wired_from_living_entity_tick_mixin(self):
        self.assertIn('@Inject(method = "tick", at = @At("HEAD"))', MIXIN)
        self.assertIn("ExtradimensionalScepter.tickCombatCounter(self);", MIXIN)
        self.assertNotIn("ServerTickEvents", SOURCE)
        self.assertNotIn("END_WORLD_TICK", SOURCE)
        self.assertNotIn("getAllEntities", SOURCE)
        self.assertNotIn("tickWorld", SOURCE)
        self.assertIn("public static void tickCombatCounter(LivingEntity target)", SOURCE)

    def test_decay_matches_upstream_formula_and_cleanup(self):
        decay = method_body("public static void tickCombatCounter(")
        self.assertIn("target.level().isClientSide() || !target.isAlive()", decay)
        self.assertIn(
            "int threshold = Math.max(Mth.floor(target.getHealth() * 20.0F), 200);",
            decay,
        )
        self.assertIn(
            "int decrement = Math.max(1, Mth.ceil(Math.pow(threshold, 0.3)));",
            decay,
        )
        self.assertIn("int next = Math.max(0, counter - decrement);", decay)
        self.assertIn("if (next == 0) removeCombatCounter(target);", decay)
        self.assertIn("else writeCombatCounter(target, next);", decay)
        self.assertIn("if (counter > threshold) return;", decay)

    def test_malformed_counter_fails_closed(self):
        reader = method_body("private static int readCombatCounter(")
        self.assertIn("return -1;", reader)
        self.assertIn("if (parsed < 0) return -1;", reader)
        self.assertIn("if (found && parsed != value) return -1;", reader)
        self.assertIn("if (before < 0) continue;", method_body("public void onUseTick("))
        self.assertIn("if (counter <= 0) return;", method_body("public static void tickCombatCounter("))

    def test_tick_path_does_not_convert_delete_or_duplicate_entities(self):
        self.assertNotIn("new PermanentItemEntity", SOURCE)
        self.assertNotIn("EnigmaticItems.EXTRADIMENSIONAL_EYE", SOURCE)
        decay = method_body("public static void tickCombatCounter(")
        self.assertNotIn(".discard()", decay)
        self.assertNotIn("addFreshEntity", decay)
        self.assertNotIn("removeTag", MIXIN.split("addons$infectedTick", 1)[1].split("}", 1)[0])
        self.assertNotIn("putInt", MIXIN)

    def test_std_math_matches_expected_decay_examples(self):
        # Threshold and decrement values derived from the upstream formula.
        def decay(health, counter, ticks):
            threshold = max(math.floor(health * 20), 200)
            for _ in range(ticks):
                if counter <= 0 or counter > threshold:
                    break
                counter = max(
                    0, counter - max(1, math.ceil(math.pow(threshold, 0.3)))
                )
            return counter

        self.assertEqual(decay(10.0, 0, 1), 0)
        self.assertEqual(decay(10.0, 5, 1), 0)
        self.assertEqual(decay(10.0, 200, 1), 200 - math.ceil(200 ** 0.3))
        self.assertEqual(decay(50.0, 1000, 1), 1000 - math.ceil(1000 ** 0.3))
        # Over threshold is never decayed because conversion is not ported.
        self.assertEqual(decay(10.0, 201, 100), 201)


if __name__ == "__main__":
    unittest.main()
