from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (
    ROOT / "src/main/java/dev/prominence/enigmaticaddons/CursedXPScroll.java"
).read_text(encoding="utf-8")


class CursedXPScrollCanEquipTest(unittest.TestCase):
    def test_imports_explicit_dependency_handler(self):
        self.assertIn(
            "import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;",
            SOURCE,
        )

    def test_overrides_trinkets_can_equip_and_preserves_super(self):
        self.assertIn(
            "public boolean canEquip(ItemStack stack, SlotReference slot, LivingEntity entity) {",
            SOURCE,
        )
        self.assertIn("super.canEquip(stack, slot, entity)", SOURCE)

    def test_requires_player_and_the_cursed_one(self):
        can_equip = SOURCE[
            SOURCE.find("public boolean canEquip(ItemStack stack, SlotReference slot, LivingEntity entity) {") :
        ]
        can_equip = can_equip[: can_equip.find("}")]
        self.assertIn("entity instanceof Player player", can_equip)
        self.assertIn("SuperpositionHandler.isTheCursedOne(player)", can_equip)


if __name__ == "__main__":
    unittest.main()
