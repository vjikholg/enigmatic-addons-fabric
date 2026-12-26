from pathlib import Path
import unittest


SOURCE = (
    Path(__file__).resolve().parents[1]
    / "src/main/java/dev/prominence/enigmaticaddons/entities/SoulFlameBall.java"
).read_text(encoding="utf-8")


class SoulFlameDamageProgressionTest(unittest.TestCase):
    def test_per_target_level_uses_persistent_fabric_attachment(self):
        self.assertIn(
            "AttachmentRegistry.createPersistent(\n"
            "                    new ResourceLocation(EnigmaticAddons.MOD_ID, \"illusion_soul_level\"), Codec.INT)",
            SOURCE,
        )
        self.assertIn("victim.getAttachedOrElse(ILLUSION_SOUL_LEVEL, 0)", SOURCE)
        self.assertIn("victim.setAttached(ILLUSION_SOUL_LEVEL, level + 1)", SOURCE)

    def test_damage_scales_with_level_and_owner_max_health(self):
        self.assertIn(
            "float damage = Math.min(2.0F + level, owner.getMaxHealth() * 0.75F);",
            SOURCE,
        )
        self.assertIn("victim.hurt(damageSources().indirectMagic(this, owner), damage)", SOURCE)
        self.assertNotIn("4.0F", SOURCE)

    def test_level_advances_only_after_accepted_hit_and_cannot_overflow(self):
        self.assertIn(
            "if (damage <= 0.0F || !victim.hurt(damageSources().indirectMagic(this, owner), damage))",
            SOURCE,
        )
        self.assertIn("if (level < Integer.MAX_VALUE)", SOURCE)
        self.assertIn("Math.max(0, victim.getAttachedOrElse(ILLUSION_SOUL_LEVEL, 0))", SOURCE)

    def test_owner_exclusion_and_safe_hit_behavior_are_preserved(self):
        self.assertIn("if (victim == owner) return;", SOURCE)
        self.assertIn("return !ownedBy(entity) && super.canHitEntity(entity);", SOURCE)
        self.assertNotIn("invulnerableTime", SOURCE)
        self.assertNotIn("getPersistentData", SOURCE)

    def test_projectile_still_discards_after_impact(self):
        self.assertIn(
            "applyImpactDamage(victim, livingOwner);\n"
            "            }\n"
            "            discard();\n"
            "            return;",
            SOURCE,
        )


if __name__ == "__main__":
    unittest.main()
