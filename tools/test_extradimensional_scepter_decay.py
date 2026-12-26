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
LOCK_MIXIN = (
    ROOT
    / "src/main/java/dev/prominence/enigmaticaddons/mixin/PermanentItemEntityMixin.java"
).read_text(encoding="utf-8")
MIXIN_CONFIG = (
    ROOT / "src/main/resources/enigmaticaddons.gameplay.mixins.json"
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
        self.assertIn("if (counter > threshold) {", decay)
        self.assertIn("convertOverchargedTarget(target, threshold);", decay)
        self.assertIn("return;", decay)

    def test_malformed_counter_fails_closed(self):
        reader = method_body("private static int readCombatCounter(")
        self.assertIn("return -1;", reader)
        self.assertIn("if (parsed < 0) return -1;", reader)
        self.assertIn("if (found && parsed != value) return -1;", reader)
        self.assertIn("if (before < 0) continue;", method_body("public void onUseTick("))
        self.assertIn("if (counter <= 0) return;", method_body("public static void tickCombatCounter("))

    def test_overcharge_candidates_match_upstream_filter_limit_order_and_include_charged_target(self):
        conversion = method_body("private static void convertOverchargedTarget(")
        for expected in (
            "target instanceof Player",
            "target.getBoundingBox().inflate(10)",
            "target.canAttack(candidate)",
            "!(candidate instanceof Player)",
            "target.getHealth() * 1.4 > candidate.getHealth()",
            "candidates.sort",
            "Math.min(5, candidates.size())",
            "if (!selected.contains(target)) selected.add(target);",
        ):
            self.assertIn(expected, conversion)

        candidates = [("far", 30), ("near-low", 10), ("near-high", 20), ("self", 15)]
        candidates.sort(key=lambda entry: -entry[1])
        selected = candidates[:3]
        charged = ("charged", 12)
        if charged not in selected:
            selected.append(charged)
        self.assertEqual([name for name, _ in selected], ["far", "near-high", "self", "charged"])
        self.assertLessEqual(len(selected), 6)

    def test_overcharge_builds_expected_eye_payload_and_lock_duration(self):
        conversion = method_body("private static void convertOverchargedTarget(")
        lock = method_body("private static PermanentItemEntity createLock(")
        for expected in (
            "new PermanentItemEntity",
            "EnigmaticItems.EXTRADIMENSIONAL_EYE",
            "ExtradimensionalLockSpace",
            "ExtradimensionalLockTimer",
            "Math.floor(Math.sqrt(threshold - 200) * 4) + 120",
        ):
            self.assertIn(expected, conversion + lock + SOURCE)

        def duration(threshold):
            return math.floor(math.sqrt(threshold - 200) * 4) + 120

        self.assertEqual(duration(200), 120)
        self.assertEqual(duration(1000), 120 + math.floor(math.sqrt(800) * 4))

    def test_failed_lock_insert_preserves_original_target_and_success_discards_after_insert(self):
        conversion = method_body("private static void convertOverchargedTarget(")
        insert = conversion.find("level.addFreshEntity(lock)")
        discard = conversion.find("candidate.discard();", insert)
        self.assertNotEqual(insert, -1)
        self.assertNotEqual(discard, -1)
        self.assertLess(insert, discard)
        self.assertIn("if (!level.addFreshEntity(lock))", conversion)
        failure = conversion[conversion.find("if (!level.addFreshEntity(lock))"):discard]
        self.assertIn("continue;", failure)

    def test_lock_expiry_keeps_lock_until_restored_entity_is_added(self):
        self.assertIn("ExtradimensionalScepter.tickLock(", LOCK_MIXIN)
        self.assertIn('"PermanentItemEntityMixin"', MIXIN_CONFIG)
        expiry = method_body("private static void releaseExpiredLock(")
        insert = expiry.find("level.addFreshEntity(restored)")
        discard = expiry.find("lock.discard();", insert)
        self.assertNotEqual(insert, -1)
        self.assertNotEqual(discard, -1)
        self.assertLess(insert, discard)
        self.assertIn("if (!level.addFreshEntity(restored))", expiry)
        self.assertIn("return;", expiry[expiry.find("if (!level.addFreshEntity(restored))"):discard])
        self.assertIn("catch (RuntimeException", expiry)
        self.assertIn("lock.getItem()", expiry)

    def test_counter_state_is_removed_from_payload_without_mutating_original_before_insert(self):
        conversion = method_body("private static void convertOverchargedTarget(")
        create_lock = method_body("private static PermanentItemEntity createLock(")
        self.assertIn("removeCounterTags(entityData);", create_lock)
        self.assertIn("private static void removeCounterTags(CompoundTag entityData)", SOURCE)
        insert = conversion.find("level.addFreshEntity(lock)")
        discard = conversion.find("candidate.discard();", insert)
        self.assertLess(insert, discard)
        self.assertNotIn("removeTag", MIXIN.split("addons$infectedTick", 1)[1].split("}", 1)[0])

    def test_combat_charge_and_damage_use_pre_increment_counter(self):
        body = method_body("public void onUseTick(")
        # Safe gates preserved: combat mode only, no retained capture, server mutates.
        self.assertIn("!isCombatMode(stack) || hasStoredEntityState(stack)", body)
        self.assertIn("if (level.isClientSide() || targets.isEmpty()) return;", body)
        # Upstream Helper.validTarget(..., 5.0F): creative bypass or user health * 5.
        self.assertIn("((Player) user).getAbilities().instabuild || user.getHealth() * 5.0 > target.getHealth()", body)
        # Charge is added from the counter read before this tick's damage check.
        self.assertIn("int before = readCombatCounter(target);", body)
        self.assertIn("if (before < 0) continue;", body)
        self.assertIn("writeCombatCounter(target, before > Integer.MAX_VALUE - increment", body)
        self.assertIn("? Integer.MAX_VALUE : before + increment);", body)
        self.assertIn("int threshold = Math.max((int) Math.floor(target.getHealth() * 20.0), 200);", body)
        self.assertIn("if (before > threshold / 2)", body)
        # Upstream hurt source is FELL_OUT_OF_WORLD attributed to the user, not a melee hit.
        self.assertIn("DamageTypes.FELL_OUT_OF_WORLD, user", body)
        self.assertIn("level.damageSources().source(", body)
        self.assertNotIn("playerAttack", body)
        self.assertIn("(float) (attack / 4.0)", body)

    def test_std_math_matches_expected_combat_charge_and_damage_examples(self):
        def increment(user_health, attack):
            return 2 * math.floor(math.sqrt(max((user_health + attack) * 5.0, 0.0)))

        def tick(counter, target_health, user_health, attack):
            threshold = max(math.floor(target_health * 20), 200)
            damaged = counter > threshold // 2  # checked on pre-increment counter
            return counter + increment(user_health, attack), damaged, attack / 4.0

        self.assertEqual(increment(20.0, 2.5), 20)  # 2*floor(sqrt(112.5))
        self.assertEqual(increment(10.0, 1.0), 14)  # 2*floor(sqrt(55))
        self.assertEqual(increment(0.0, 0.0), 0)
        # Health 10 -> threshold 200; damage only when pre-increment counter > 100.
        self.assertEqual(tick(90, 10.0, 20.0, 2.5), (110, False, 0.625))
        self.assertEqual(tick(100, 10.0, 20.0, 2.5), (120, False, 0.625))
        self.assertEqual(tick(101, 10.0, 20.0, 2.5), (121, True, 0.625))
        self.assertEqual(tick(110, 10.0, 20.0, 2.5), (130, True, 0.625))
        # Health 50 -> threshold 1000; half is 500, damage is attack/4.
        self.assertEqual(tick(500, 50.0, 10.0, 8.0), (518, False, 2.0))
        self.assertEqual(tick(501, 50.0, 10.0, 8.0), (519, True, 2.0))

    def test_combat_use_costs_match_upstream_defaults(self):
        # Upstream Helper.getOverheatCooldown: creative 20, else configured default 150.
        # This port has no config, so the non-creative branch keeps the 150 default.
        self.assertIn(
            "return player.getAbilities().instabuild ? 20 : 150;",
            method_body("private static int overheatCooldown("),
        )

        def overheat(creative):
            return 20 if creative else 150

        def release_cooldown(creative, elapsed):
            return overheat(creative) // 5 + elapsed // 5

        # Representative outcomes: elapsed 40 and full use (100 ticks).
        self.assertEqual(release_cooldown(False, 40), 38)   # survival: 150/5 + 40/5
        self.assertEqual(release_cooldown(True, 40), 12)    # creative: 20/5 + 40/5
        self.assertEqual(release_cooldown(False, 0), 30)
        self.assertEqual(release_cooldown(True, 0), 4)
        self.assertEqual((overheat(False), overheat(True)), (150, 20))  # finishUsingItem

        release = method_body("public void releaseUsing(")
        self.assertIn("int elapsed = getUseDuration(stack) - timeLeft;", release)
        self.assertIn("stack.hurtAndBreak(elapsed / 8, player", release)
        self.assertIn(
            "player.getCooldowns().addCooldown(this, overheatCooldown(player) / 5 + elapsed / 5);",
            release,
        )
        self.assertIn("hasStoredEntityState(stack)", release)
        finish = method_body("public ItemStack finishUsingItem(")
        self.assertIn("stack.hurtAndBreak(getUseDuration(stack) / 8, player", finish)  # 100/8 = 12
        self.assertIn("player.getCooldowns().addCooldown(this, overheatCooldown(player));", finish)
        self.assertEqual(100 // 8, 12)

    def test_std_math_matches_expected_decay_to_removal_examples(self):
        def decay_steps(health, counter):
            threshold = max(math.floor(health * 20), 200)
            decrement = max(1, math.ceil(math.pow(threshold, 0.3)))
            steps = []
            while 0 < counter <= threshold:
                counter = max(0, counter - decrement)
                steps.append(counter)
            return decrement, steps

        # Threshold floor 200 -> decrement ceil(200^0.3)=5; counter 12 clears in 3 ticks.
        self.assertEqual(decay_steps(10.0, 12), (5, [7, 2, 0]))
        self.assertEqual(decay_steps(10.0, 200), (5, list(range(195, -1, -5))))
        # Health 50 -> threshold 1000 -> decrement ceil(1000^0.3)=8.
        self.assertEqual(decay_steps(50.0, 20), (8, [12, 4, 0]))
        # Over threshold enters conversion instead of the decay path.
        self.assertEqual(decay_steps(10.0, 201), (5, []))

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
        # Over threshold remains overcharged until an entity lock is successfully inserted.
        self.assertEqual(decay(10.0, 201, 100), 201)


if __name__ == "__main__":
    unittest.main()
