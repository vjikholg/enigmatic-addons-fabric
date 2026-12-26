from pathlib import Path
import unittest


SOURCE = (
    Path(__file__).resolve().parents[1]
    / "src/main/java/dev/prominence/enigmaticaddons/entities/SoulFlameBall.java"
).read_text(encoding="utf-8")


class SoulFlamePersistenceTest(unittest.TestCase):
    def test_fired_state_is_saved_and_legacy_saves_are_inferred_from_target(self):
        self.assertIn('tag.putBoolean("Fired", isFired());', SOURCE)
        self.assertIn('tag.contains("Fired")', SOURCE)
        self.assertIn(': targetId != null);', SOURCE)
        self.assertIn('targetId = tag.hasUUID("Target") ? tag.getUUID("Target") : null;', SOURCE)

    def test_missing_or_dead_saved_target_is_removed_without_retargeting(self):
        self.assertIn('if (target == null || !target.isAlive()) {', SOURCE)
        self.assertIn('discard();', SOURCE)

    def test_owner_lifecycle_still_removes_projectile(self):
        self.assertIn('if (owner == null || !owner.isAlive() || ++life > 1200)', SOURCE)


if __name__ == "__main__":
    unittest.main()
