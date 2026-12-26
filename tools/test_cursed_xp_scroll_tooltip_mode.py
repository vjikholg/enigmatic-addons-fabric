from pathlib import Path
import json
import os
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (
    ROOT / "src/main/java/dev/prominence/enigmaticaddons/CursedXPScroll.java"
).read_text(encoding="utf-8")
DEPENDENCY_JAR = (
    Path(os.environ.get("PROMINENCE_MODS_DIR", ROOT / "local-mods"))
    / "enigmaticlegacy-1.20.1-fabric-1.0.0.jar"
)
TOOLTIP_KEYS = (
    "tooltip.enigmaticlegacy.xpTomeDeactivated",
    "tooltip.enigmaticlegacy.xpTomeAbsorption",
    "tooltip.enigmaticlegacy.xpTomeExtraction",
    "tooltip.enigmaticlegacy.xpTomeMode",
)


def tooltip_method_source():
    start = SOURCE.find("public void appendHoverText(")
    if start < 0:
        return ""
    # Walk braces so the extracted body covers the whole method.
    open_brace = SOURCE.find("{", start)
    depth = 0
    for index in range(open_brace, len(SOURCE)):
        if SOURCE[index] == "{":
            depth += 1
        elif SOURCE[index] == "}":
            depth -= 1
            if depth == 0:
                return SOURCE[start : index + 1]
    return SOURCE[start:]


def modeled_tooltip_mode(is_active, absorption_mode):
    if not is_active:
        return "tooltip.enigmaticlegacy.xpTomeDeactivated"
    if absorption_mode is None or absorption_mode:
        return "tooltip.enigmaticlegacy.xpTomeAbsorption"
    return "tooltip.enigmaticlegacy.xpTomeExtraction"


class CursedXPScrollTooltipModeTest(unittest.TestCase):
    def test_append_hover_text_uses_expected_mode_keys(self):
        method = tooltip_method_source()
        self.assertTrue(method)
        for key in TOOLTIP_KEYS[:3]:
            self.assertIn(f'Component.translatable("{key}")', method)
        self.assertIn(
            'Component.translatable("tooltip.enigmaticlegacy.xpTomeMode", mode)',
            method,
        )

    def test_tooltip_reads_nbt_without_creating_it(self):
        method = tooltip_method_source()
        self.assertIn("CompoundTag tag = stack.getTag();", method)
        self.assertNotIn("getOrCreateTag", method)
        self.assertIn("tag == null", method)

    def test_tooltip_uses_default_false_active_and_default_true_absorption(self):
        method = tooltip_method_source()
        self.assertIn("if (tag == null || !tag.getBoolean(\"IsActive\")) {", method)
        self.assertIn("} else if (isAbsorptionMode(tag)) {", method)
        self.assertNotIn("tag.getBoolean(\"AbsorptionMode\")", method)

    def test_tooltip_mode_selection_matches_upstream_behavior(self):
        self.assertEqual(
            modeled_tooltip_mode(False, None),
            "tooltip.enigmaticlegacy.xpTomeDeactivated",
        )
        self.assertEqual(
            modeled_tooltip_mode(False, False),
            "tooltip.enigmaticlegacy.xpTomeDeactivated",
        )
        self.assertEqual(
            modeled_tooltip_mode(True, None),
            "tooltip.enigmaticlegacy.xpTomeAbsorption",
        )
        self.assertEqual(
            modeled_tooltip_mode(True, True),
            "tooltip.enigmaticlegacy.xpTomeAbsorption",
        )
        self.assertEqual(
            modeled_tooltip_mode(True, False),
            "tooltip.enigmaticlegacy.xpTomeExtraction",
        )
        method = tooltip_method_source()
        self.assertIn(
            'list.add(Component.translatable("tooltip.enigmaticlegacy.xpTomeMode", mode));',
            method,
        )

    def test_tooltip_adds_no_unimplemented_mechanic_claims(self):
        method = tooltip_method_source()
        for forbidden in (
            "xpTome1",
            "xpTomeStoredXP",
            "xpTomeUnits",
            "currentKeybind",
            "damageBoostLimit",
            "healBoostLimit",
            "KRBoostLimit",
            "holdShift",
            "xpCollectionRange",
        ):
            self.assertNotIn(forbidden, method)

    def test_mode_state_equip_restriction_and_server_xp_handling_unchanged(self):
        self.assertIn("public boolean canEquip(ItemStack stack, SlotReference slot, LivingEntity entity)", SOURCE)
        self.assertIn("SuperpositionHandler.isTheCursedOne(player)", SOURCE)
        self.assertIn("if (!(entity instanceof ServerPlayer player) || player.tickCount % 20 != 0) return;", SOURCE)
        self.assertIn('tag.putBoolean("IsActive", !tag.getBoolean("IsActive"));', SOURCE)
        self.assertIn('tag.putBoolean("AbsorptionMode", !isAbsorptionMode(tag));', SOURCE)

    @unittest.skipUnless(DEPENDENCY_JAR.is_file(), "local dependency jar unavailable")
    def test_dependency_language_file_defines_tooltip_keys(self):
        with zipfile.ZipFile(DEPENDENCY_JAR) as jar:
            translations = json.loads(
                jar.read("assets/enigmaticlegacy/lang/en_us.json").decode("utf-8")
            )
        for key in TOOLTIP_KEYS:
            self.assertIn(key, translations)
        self.assertIn("%1$s", translations["tooltip.enigmaticlegacy.xpTomeMode"])


if __name__ == "__main__":
    unittest.main()
