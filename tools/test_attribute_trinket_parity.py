"""Parity tests for the attribute-trinket registered items.

Scope (Fabric port ids, all under ``enigmaticaddons:``):
    quartz_ring (QUARTZ_RING), adventure_charm (ADVENTURE_CHARM),
    explorer_scroll (EXPLORER_SCROLL), despair_insignia (DESPAIR_INSIGNIA)

Upstream (Forge) reference, read-only:
    G:/projects/enigmatic-addons-upstream-reference/src/main/java/auviotre/enigmatic/addon/
      contents/items/{QuartzRing,AdventureCharm,ExplorerScroll,DespairInsignia}.java
      registries/EnigmaticAddonItems.java
      handlers/AddonEventHandler.java (Quartz Ring magic resistance)
    src/main/resources/data/curios/tags/items/{ring,charm,scroll}.json

Fabric port:
    src/main/java/dev/prominence/enigmaticaddons/EnigmaticAddons.java
    AttributeTrinket.java, AddonItemHooks.java
    src/main/resources/data/trinkets/tags/items/**

Dependency semantics used by the port:
    com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio.getDefaultProperties()
    is stacksTo(1) + Rarity.COMMON; its onEquip/onUnequip are no-ops and
    canUnequip defaults to true.

These tests extract the declared modifiers and evaluate representative
attribute calculations and equip/remove lifecycles against the upstream
defaults and source-linked operations. Assertions fail on regressions; a
passing source check does not replace live gameplay verification.
"""

import hashlib
import json
import os
from pathlib import Path
import re
import unittest
import uuid


ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/dev/prominence/enigmaticaddons"
RESOURCES = ROOT / "src/main/resources"
UPSTREAM_ROOT = Path(
    os.environ.get("ENIGMATIC_ADDONS_UPSTREAM", "G:/projects/enigmatic-addons-upstream-reference")
)
UPSTREAM_JAVA = UPSTREAM_ROOT / "src/main/java/auviotre/enigmatic/addon"


def read_port(name):
    return (JAVA / name).read_text(encoding="utf-8")


REGISTRATION = read_port("EnigmaticAddons.java")
ATTRIBUTE_TRINKET = read_port("AttributeTrinket.java")
ADDON_ITEM_HOOKS = read_port("AddonItemHooks.java")
QUARTZ_RING_PORT = read_port("QuartzRing.java")
ADVENTURE_CHARM_PORT = read_port("AdventureCharm.java")
EXPLORER_SCROLL_PORT = read_port("ExplorerScroll.java")
DESPAIR_INSIGNIA_PORT = read_port("DespairInsignia.java")

UPSTREAM_REGISTRY = (UPSTREAM_JAVA / "registries/EnigmaticAddonItems.java").read_text(
    encoding="utf-8"
)
UPSTREAM_HANDLER = (UPSTREAM_JAVA / "handlers/AddonEventHandler.java").read_text(
    encoding="utf-8"
)
UPSTREAM_QUARTZ = (UPSTREAM_JAVA / "contents/items/QuartzRing.java").read_text(
    encoding="utf-8"
)
UPSTREAM_ADVENTURE = (UPSTREAM_JAVA / "contents/items/AdventureCharm.java").read_text(
    encoding="utf-8"
)
UPSTREAM_EXPLORER = (UPSTREAM_JAVA / "contents/items/ExplorerScroll.java").read_text(
    encoding="utf-8"
)
UPSTREAM_DESPAIR = (UPSTREAM_JAVA / "contents/items/DespairInsignia.java").read_text(
    encoding="utf-8"
)

ITEMS = {
    "QUARTZ_RING": {
        "id": "quartz_ring",
        "upstream_class": "QuartzRing",
        "rarity": "UNCOMMON",
        "upstream_tag": ("curios", "ring"),
        "port_tag": ("offhand", "ring"),
    },
    "ADVENTURE_CHARM": {
        "id": "adventure_charm",
        "upstream_class": "AdventureCharm",
        "rarity": "UNCOMMON",
        "upstream_tag": ("curios", "charm"),
        "port_tag": ("chest", "charm"),
    },
    "EXPLORER_SCROLL": {
        "id": "explorer_scroll",
        "upstream_class": "ExplorerScroll",
        "rarity": "COMMON",
        "upstream_tag": ("curios", "scroll"),
        "port_tag": ("chest", "scroll"),
    },
    "DESPAIR_INSIGNIA": {
        "id": "despair_insignia",
        "upstream_class": "DespairInsignia",
        "rarity": "RARE",
        "upstream_tag": ("curios", "charm"),
        "port_tag": ("chest", "charm"),
    },
}

# Upstream defaults from onConfig / getAttributeModifiers, normalized to
# (Attributes.<NAME> suffix, resolved amount, Operation suffix).
EXPECTED_BONUSES = {
    "QUARTZ_RING": [
        ("ARMOR", 2.0, "ADDITION"),
        ("LUCK", 1.5, "ADDITION"),
    ],
    "ADVENTURE_CHARM": [
        ("ATTACK_DAMAGE", 2.0, "ADDITION"),
        ("ATTACK_SPEED", 0.1, "MULTIPLY_TOTAL"),  # 10% asModifier() == 0.10
    ],
    "EXPLORER_SCROLL": [
        ("MOVEMENT_SPEED", 0.08, "MULTIPLY_BASE"),
    ],
    "DESPAIR_INSIGNIA": [
        ("ATTACK_DAMAGE", 4.0, "ADDITION"),
        ("ATTACK_SPEED", 0.16, "MULTIPLY_TOTAL"),  # 16% asModifier() == 0.16
        ("MOVEMENT_SPEED", 0.05, "MULTIPLY_TOTAL"),  # 5% asModifier() == 0.05
        ("KNOCKBACK_RESISTANCE", -0.05, "MULTIPLY_TOTAL"),
    ],
}

BONUS_PATTERN = re.compile(
    r"new\s+AttributeTrinket\.Bonus\(\s*Attributes\.(\w+)\s*,\s*"
    r"(-?(?:\d+(?:\.\d*)?|\.\d+))\s*,\s*"
    r"((?:AttributeModifier\.Operation\.)?[A-Z_]+)\s*\)"
)
ITEM_PATTERN = re.compile(
    r"public static final ItemBaseCurio (?P<field>[A-Z_]+) = new AttributeTrinket\("
    r"\s*Rarity\.(?P<rarity>[A-Z_]+)\s*,(?P<body>.*?)\);",
    re.DOTALL,
)


def parse_port_items():
    parsed = {}
    for match in ITEM_PATTERN.finditer(REGISTRATION):
        field = match.group("field")
        bonuses = []
        for bonus in BONUS_PATTERN.finditer(match.group("body")):
            attribute, amount, operation = bonus.groups()
            operation = operation.replace("AttributeModifier.Operation.", "")
            bonuses.append((attribute, float(amount), operation))
        parsed[field] = {
            "rarity": match.group("rarity"),
            "bonuses": bonuses,
            "block": match.group(0),
        }
    return parsed


PORT_ITEMS = parse_port_items()


def port_runtime_sources():
    """All port Java sources other than copied upstream item shells/docs."""
    excluded = {
        "QuartzRing.java",
        "AdventureCharm.java",
        "ExplorerScroll.java",
        "DespairInsignia.java",
        "EnigmaticAddons.java",
        "AddonDiagnostics.java",
    }
    return [
        (path.name, path.read_text(encoding="utf-8"))
        for path in JAVA.rglob("*.java")
        if path.name not in excluded
    ]


def calculate_attribute(base_value, modifiers, attribute):
    """Minecraft 1.20.1 AttributeInstance.calculateValue() ordering."""
    value = base_value
    for attr, amount, operation in modifiers:
        if attr == attribute and operation == "ADDITION":
            value += amount
    base_after_addition = value
    for attr, amount, operation in modifiers:
        if attr == attribute and operation == "MULTIPLY_BASE":
            value += base_after_addition * amount
    for attr, amount, operation in modifiers:
        if attr == attribute and operation == "MULTIPLY_TOTAL":
            value *= 1.0 + amount
    return value


def java_name_uuid(text):
    """Java UUID.nameUUIDFromBytes (MD5, version 3, IETF variant)."""
    digest = bytearray(hashlib.md5(text.encode("utf-8")).digest()[:16])
    digest[6] = (digest[6] & 0x0F) | 0x30
    digest[8] = (digest[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(digest)))


def port_modifier_uuids(field, slot_uuid="00000000-0000-0000-0000-000000000001"):
    bonuses = PORT_ITEMS[field]["bonuses"]
    return [
        java_name_uuid(f"{slot_uuid}:enigmaticaddons:{index}")
        for index in range(len(bonuses))
    ]


class RegistrationAndRarityTest(unittest.TestCase):
    def test_registered_ids_trinket_registration_and_slots_match_upstream(self):
        for field, spec in ITEMS.items():
            item_id = spec["id"]
            with self.subTest(field=field, item_id=item_id):
                self.assertIn(
                    f'this.register("{item_id}", {spec["upstream_class"]}::new);',
                    UPSTREAM_REGISTRY,
                )
                self.assertIn(f'registerTrinket("{item_id}", {field});', REGISTRATION)

                upstream_tag = (
                    UPSTREAM_ROOT
                    / "src/main/resources/data"
                    / spec["upstream_tag"][0]
                    / "tags/items"
                    / f"{spec['upstream_tag'][1]}.json"
                )
                upstream_values = json.loads(
                    upstream_tag.read_text(encoding="utf-8")
                )["values"]
                self.assertIn(f"enigmaticaddons:{item_id}", upstream_values)

                group, slot = spec["port_tag"]
                port_tag = (
                    RESOURCES
                    / "data/trinkets/tags/items"
                    / group
                    / f"{slot}.json"
                )
                port_values = [
                    value if isinstance(value, str) else value.get("id")
                    for value in json.loads(port_tag.read_text(encoding="utf-8"))["values"]
                ]
                self.assertIn(f"enigmaticaddons:{item_id}", port_values)

    def test_all_four_items_are_AttributeTrinket_instances(self):
        for field in ITEMS:
            with self.subTest(field=field):
                self.assertIn(field, PORT_ITEMS)
                self.assertTrue(
                    re.search(
                        rf"public static final ItemBaseCurio {field} = new AttributeTrinket\(",
                        REGISTRATION,
                    )
                )

    def test_basic_rarity_matches_upstream(self):
        for field, spec in ITEMS.items():
            with self.subTest(field=field):
                self.assertIn(field, PORT_ITEMS)
                self.assertEqual(
                    PORT_ITEMS[field]["rarity"],
                    spec["rarity"],
                    f"{field} rarity must match upstream {spec['rarity']}",
                )

    def test_despair_insignia_fire_resistance_matches_upstream(self):
        self.assertIn(
            "super(ItemBaseCurio.getDefaultProperties().rarity(Rarity.RARE).fireResistant());",
            UPSTREAM_DESPAIR,
        )
        self.assertIn(
            ".fireResistant()",
            PORT_ITEMS["DESPAIR_INSIGNIA"]["block"],
            "Despair Insignia is fire-resistant upstream but lacks .fireResistant() in the port",
        )


class AttributeModifierParityTest(unittest.TestCase):
    def test_declared_bonus_operations_and_values_match_upstream(self):
        for field, expected in EXPECTED_BONUSES.items():
            with self.subTest(field=field):
                self.assertEqual(PORT_ITEMS[field]["bonuses"], expected)

    def test_upstream_operation_and_value_source_links(self):
        source_links = {
            "QUARTZ_RING": [
                (UPSTREAM_QUARTZ, 'getDouble("DefaultArmor", 2)'),
                (UPSTREAM_QUARTZ, 'getPerhaps("MagicResistance", 30)'),
                (UPSTREAM_QUARTZ, "double luck = 1.5;"),
                (
                    UPSTREAM_QUARTZ,
                    'attributes.put(Attributes.ARMOR, new AttributeModifier('
                    'UUID.fromString("3b312dce-5f84-c7e5-fa4b-8021a74c3d96"), '
                    '"Armor bonus", defaultArmorBonus.getValue(), '
                    "AttributeModifier.Operation.ADDITION));",
                ),
                (
                    UPSTREAM_QUARTZ,
                    'attributes.put(Attributes.LUCK, new AttributeModifier('
                    'UUID.fromString("233c2c66-ef0c-4036-8101-6540abc9bf47"), '
                    '"Luck Bonus", luck, AttributeModifier.Operation.ADDITION));',
                ),
            ],
            "ADVENTURE_CHARM": [
                (UPSTREAM_ADVENTURE, 'getDouble("AttackDamageModifier", 2)'),
                (UPSTREAM_ADVENTURE, 'getPerhaps("AttackSpeedMultiplier", 10)'),
                (UPSTREAM_ADVENTURE, "attackSpeedMultiplier.getValue().asModifier()"),
                (
                    UPSTREAM_ADVENTURE,
                    'attributes.put(Attributes.ATTACK_DAMAGE, new AttributeModifier('
                    'UUID.fromString("6ec66ba8-46e7-487a-8bd1-82eeac5dd4ab"), '
                    '"Attack Damage Bonus", attackDamageModifier.getValue(), '
                    "AttributeModifier.Operation.ADDITION));",
                ),
                (
                    UPSTREAM_ADVENTURE,
                    'attributes.put(Attributes.ATTACK_SPEED, new AttributeModifier('
                    'UUID.fromString("131a7a69-ba19-47a7-9ad5-7ce2965a8d6b"), '
                    '"Attack Speed Bonus", attackSpeedMultiplier.getValue().asModifier(), '
                    "AttributeModifier.Operation.MULTIPLY_TOTAL));",
                ),
            ],
            "EXPLORER_SCROLL": [
                (UPSTREAM_EXPLORER, "super(ItemBaseCurio.getDefaultProperties());"),
                (
                    UPSTREAM_EXPLORER,
                    'builder.put(Attributes.MOVEMENT_SPEED, new AttributeModifier('
                    'uuid, "Explorer Bonus", 0.08, '
                    "AttributeModifier.Operation.MULTIPLY_BASE));",
                ),
            ],
            "DESPAIR_INSIGNIA": [
                (UPSTREAM_DESPAIR, 'getDouble("AttackDamageModifier", 4)'),
                (UPSTREAM_DESPAIR, 'getPerhaps("AttackSpeedMultiplier", 16)'),
                (UPSTREAM_DESPAIR, 'getPerhaps("MovementSpeedMultiplier", 5)'),
                (
                    UPSTREAM_DESPAIR,
                    'attributes.put(Attributes.ATTACK_DAMAGE, new AttributeModifier('
                    'UUID.fromString("6776b12a-e8b9-4053-a7d1-8d3712443318"), '
                    '"Attack Damage Bonus", attackDamageModifier.getValue(), '
                    "AttributeModifier.Operation.ADDITION));",
                ),
                (
                    UPSTREAM_DESPAIR,
                    'attributes.put(Attributes.ATTACK_SPEED, new AttributeModifier('
                    'UUID.fromString("881fd974-05bf-494c-ba42-c9718e275a01"), '
                    '"Attack Speed Bonus", attackSpeedMultiplier.getValue().asModifier(), '
                    "AttributeModifier.Operation.MULTIPLY_TOTAL));",
                ),
                (
                    UPSTREAM_DESPAIR,
                    'attributes.put(Attributes.MOVEMENT_SPEED, new AttributeModifier('
                    'UUID.fromString("d3f24c58-05f3-4fa3-81c7-f90ff5ef98bc"), '
                    '"Speed Bonus", speedMultiplier.getValue().asModifier(), '
                    "AttributeModifier.Operation.MULTIPLY_TOTAL));",
                ),
                (
                    UPSTREAM_DESPAIR,
                    'attributes.put(Attributes.KNOCKBACK_RESISTANCE, new AttributeModifier('
                    'UUID.fromString("28532b8c-20d0-43fc-846c-1c60c074824c"), '
                    '"Knockback Decrease", -0.05, '
                    "AttributeModifier.Operation.MULTIPLY_TOTAL));",
                ),
            ],
        }
        for field, snippets in source_links.items():
            for source, snippet in snippets:
                with self.subTest(field=field, snippet=snippet[:48]):
                    self.assertIn(snippet, source)

    def test_representative_attribute_calculations(self):
        quartz = EXPECTED_BONUSES["QUARTZ_RING"]
        self.assertAlmostEqual(calculate_attribute(0.0, quartz, "ARMOR"), 2.0)
        self.assertAlmostEqual(calculate_attribute(0.0, quartz, "LUCK"), 1.5)

        adventure = EXPECTED_BONUSES["ADVENTURE_CHARM"]
        self.assertAlmostEqual(calculate_attribute(1.0, adventure, "ATTACK_DAMAGE"), 3.0)
        self.assertAlmostEqual(calculate_attribute(4.0, adventure, "ATTACK_SPEED"), 4.4)

        explorer = EXPECTED_BONUSES["EXPLORER_SCROLL"]
        self.assertAlmostEqual(
            calculate_attribute(0.1, explorer, "MOVEMENT_SPEED"), 0.108, places=9
        )

        despair = EXPECTED_BONUSES["DESPAIR_INSIGNIA"]
        self.assertAlmostEqual(calculate_attribute(1.0, despair, "ATTACK_DAMAGE"), 5.0)
        self.assertAlmostEqual(calculate_attribute(4.0, despair, "ATTACK_SPEED"), 4.64)
        self.assertAlmostEqual(
            calculate_attribute(0.1, despair, "MOVEMENT_SPEED"), 0.105, places=9
        )
        # Knockback resistance is MULTIPLY_TOTAL by -0.05 (a x0.95 factor).
        self.assertAlmostEqual(
            calculate_attribute(1.0, despair, "KNOCKBACK_RESISTANCE"), 0.95, places=9
        )

    def test_quartz_magic_resistance_parity(self):
        # Upstream AddonEventHandler: 1 - 30% => x0.7 for the four damage types.
        self.assertIn(
            "QUARTZ_RING.resistanccList.stream().anyMatch(event.getSource()::is)",
            UPSTREAM_HANDLER,
        )
        self.assertIn(
            "event.setAmount(event.getAmount() * (1 - QuartzRing.magicResistance.getValue().asModifier(false)));",
            UPSTREAM_HANDLER,
        )
        self.assertIn("DamageTypes.MAGIC", UPSTREAM_QUARTZ)
        self.assertIn("DamageTypes.WITHER", UPSTREAM_QUARTZ)
        self.assertIn("DamageTypes.DRAGON_BREATH", UPSTREAM_QUARTZ)
        self.assertIn("DamageTypes.INDIRECT_MAGIC", UPSTREAM_QUARTZ)
        self.assertIn("amount *= 0.7F;", ADDON_ITEM_HOOKS)
        for damage_type in ("MAGIC", "INDIRECT_MAGIC", "WITHER", "DRAGON_BREATH"):
            with self.subTest(damage_type=damage_type):
                self.assertIn(f"DamageTypes.{damage_type}", ADDON_ITEM_HOOKS)


class EquipRemoveInvariantTest(unittest.TestCase):
    def test_attribute_trinket_returns_fresh_deterministic_modifiers(self):
        self.assertIn("this.bonuses = bonuses.clone();", ATTRIBUTE_TRINKET)
        self.assertIn("Multimap<Attribute, AttributeModifier> result = HashMultimap.create();", ATTRIBUTE_TRINKET)
        self.assertIn(
            'UUID id = UUID.nameUUIDFromBytes((uuid + ":enigmaticaddons:" + i)'
            ".getBytes(StandardCharsets.UTF_8));",
            ATTRIBUTE_TRINKET,
        )
        self.assertIn(
            'result.put(bonus.attribute(), new AttributeModifier(id, '
            '"Enigmatic Addons bonus", bonus.amount(), bonus.operation()));',
            ATTRIBUTE_TRINKET,
        )
        self.assertNotIn("public void onEquip", ATTRIBUTE_TRINKET)
        self.assertNotIn("public void onUnequip", ATTRIBUTE_TRINKET)

    def test_modifier_uuids_are_stable_per_slot_and_unique_per_bonus(self):
        slot_a = "11111111-1111-1111-1111-111111111111"
        slot_b = "22222222-2222-2222-2222-222222222222"
        for field in ITEMS:
            with self.subTest(field=field):
                first = port_modifier_uuids(field, slot_a)
                second = port_modifier_uuids(field, slot_a)
                other_slot = port_modifier_uuids(field, slot_b)
                self.assertEqual(first, second)
                self.assertEqual(len(first), len(PORT_ITEMS[field]["bonuses"]))
                self.assertEqual(len(first), len(set(first)))
                self.assertTrue(set(first).isdisjoint(other_slot))
                self.assertTrue(all(value[14] == "3" for value in first))

    def test_equip_and_remove_restores_baseline_for_each_item(self):
        baseline = {
            "ARMOR": 5.0,
            "LUCK": 1.0,
            "ATTACK_DAMAGE": 1.0,
            "ATTACK_SPEED": 4.0,
            "MOVEMENT_SPEED": 0.1,
            "KNOCKBACK_RESISTANCE": 0.5,
        }
        slot_uuid = "33333333-3333-3333-3333-333333333333"
        for field, item in PORT_ITEMS.items():
            with self.subTest(field=field):
                modifiers = item["bonuses"]
                ids = port_modifier_uuids(field, slot_uuid)
                active = {
                    (attribute, modifier_uuid): (amount, operation)
                    for (attribute, amount, operation), modifier_uuid in zip(
                        modifiers, ids
                    )
                }
                touched = {attribute for attribute, _ in active}
                equipped = {}
                for attribute, base_value in baseline.items():
                    equipped_modifiers = [
                        (attr, amount, operation)
                        for (attr, _), (amount, operation) in active.items()
                        if attr == attribute
                    ]
                    equipped[attribute] = calculate_attribute(
                        base_value, equipped_modifiers, attribute
                    )
                for attribute in touched:
                    self.assertNotAlmostEqual(
                        equipped[attribute],
                        baseline[attribute],
                        msg=f"{field} must modify {attribute} while equipped",
                    )

                # Unequip removes modifiers through the same deterministic
                # (attribute, UUID) keys, leaving no residual modifier state.
                removal_keys = {
                    (attribute, modifier_uuid)
                    for (attribute, _, _), modifier_uuid in zip(modifiers, ids)
                }
                self.assertEqual(set(active), removal_keys)
                for key in removal_keys:
                    active.pop(key)
                self.assertEqual(active, {})
                removed = {
                    attribute: calculate_attribute(
                        base_value,
                        [
                            (attr, amount, operation)
                            for (attr, _), (amount, operation) in active.items()
                            if attr == attribute
                        ],
                        attribute,
                    )
                    for attribute, base_value in baseline.items()
                }
                self.assertEqual(removed, baseline)


class QuartzRingConditionalTest(unittest.TestCase):
    def test_luck_bonus_doubles_with_artificial_flower(self):
        self.assertIn("ARTIFICIAL_FLOWER", UPSTREAM_QUARTZ)
        self.assertIn("luck *= 2;", UPSTREAM_QUARTZ)
        self.assertEqual(1.5 * 2, 3.0)
        # Port AttributeTrinket bonuses are fixed at registration; no condition
        # exists for the upstream Artificial Flower doubling.
        port_sources = "\n".join(
            [ATTRIBUTE_TRINKET, REGISTRATION, QUARTZ_RING_PORT]
        )
        self.assertIn(
            "ARTIFICIAL_FLOWER",
            port_sources,
            "Quartz Ring luck is fixed at +1.5 in the port; upstream doubles it "
            "to +3.0 while the wearer has an Artificial Flower",
        )


class AdventureCharmParityTest(unittest.TestCase):
    def test_charm_slot_modifier_matches_upstream(self):
        self.assertIn(
            'CuriosApi.addSlotModifier(attributes, "charm", '
            'UUID.fromString("4f9d6bf4-49b5-47ed-8796-b0c75e53aa91"), '
            "1.0, AttributeModifier.Operation.ADDITION);",
            UPSTREAM_ADVENTURE,
        )
        self.assertIn(
            "addSlotModifier",
            ATTRIBUTE_TRINKET,
            "Adventure Charm grants +1 charm slot upstream; the port "
            "AttributeTrinket has no slot-modifier bonus",
        )

    def test_equip_mutual_exclusion_and_hardcore_swap_match_upstream(self):
        self.assertIn(
            "!SuperpositionHandler.hasCurio(context.entity(), EnigmaticAddonItems.DESPAIR_INSIGNIA)",
            UPSTREAM_ADVENTURE,
        )
        self.assertIn("getLevelData().isHardcore()", UPSTREAM_ADVENTURE)
        self.assertIn("OmniconfigHandler.maxSoulCrystalLoss.getValue()", UPSTREAM_ADVENTURE)
        self.assertIn(
            "EnigmaticAddonItems.DESPAIR_INSIGNIA.getDefaultInstance()",
            UPSTREAM_ADVENTURE,
        )
        for method in ("canEquip", "onEquip"):
            with self.subTest(method=method):
                self.assertIn(
                    method,
                    ATTRIBUTE_TRINKET,
                    f"Adventure Charm port lacks upstream {method} behavior "
                    "(Despair Insignia mutual exclusion / hardcore swap)",
                )


class ExplorerScrollParityTest(unittest.TestCase):
    def test_equipped_fall_distance_reduction_matches_upstream(self):
        self.assertIn(
            "if (SuperpositionHandler.hasCurio(entity, EnigmaticAddonItems.EXPLORER_SCROLL)) {",
            UPSTREAM_EXPLORER,
        )
        self.assertIn(
            "event.setDistance(event.getDistance() - 1.2F);",
            UPSTREAM_EXPLORER,
        )
        matching_runtime = [
            name
            for name, source in port_runtime_sources()
            if "EXPLORER_SCROLL" in source and "1.2F" in source
        ]
        self.assertTrue(
            matching_runtime,
            "Explorer Scroll reduces fall distance by 1.2F while equipped "
            "upstream; no port runtime code applies that reduction",
        )

    def test_equipped_trigger_and_cooldown_match_upstream(self):
        self.assertIn(
            "player.getCooldowns().addCooldown(EnigmaticAddonItems.EXPLORER_SCROLL, cooldown.getValue());",
            UPSTREAM_EXPLORER,
        )
        self.assertIn("new ExplorerMarker(level, pos, player)", UPSTREAM_EXPLORER)
        port_runtime = "\n".join(source for _, source in port_runtime_sources())
        self.assertIn(
            "ExplorerMarker",
            port_runtime,
            "Explorer Scroll loot-container marker/trigger behavior is absent from the port",
        )


class DespairInsigniaParityTest(unittest.TestCase):
    def test_charm_slot_modifier_matches_upstream(self):
        self.assertIn(
            'CuriosApi.addSlotModifier(attributes, "charm", '
            'UUID.fromString("c1fb4eb8-b251-40be-9f5a-8f9fbe337905"), '
            "1.0, AttributeModifier.Operation.ADDITION);",
            UPSTREAM_DESPAIR,
        )
        self.assertIn(
            "addSlotModifier",
            ATTRIBUTE_TRINKET,
            "Despair Insignia grants +1 charm slot upstream; the port "
            "AttributeTrinket has no slot-modifier bonus",
        )

    def test_equip_rules_and_cooldown_unequip_lock_match_upstream(self):
        self.assertIn(
            "!SuperpositionHandler.hasCurio(entity, EnigmaticAddonItems.ADVENTURE_CHARM)",
            UPSTREAM_DESPAIR,
        )
        self.assertIn("int multiplier = SuperpositionHandler.isTheCursedOne(player) ? 2 : 1;", UPSTREAM_DESPAIR)
        self.assertIn("player.getCooldowns().addCooldown(this, 600 * multiplier);", UPSTREAM_DESPAIR)
        self.assertIn("return !player.getCooldowns().isOnCooldown(this);", UPSTREAM_DESPAIR)
        self.assertIn(
            "public boolean canEquipFromUse(SlotContext context, ItemStack stack) {\n        return false;",
            UPSTREAM_DESPAIR,
        )
        for method, detail in (
            ("canEquip", "mutual exclusion with Adventure Charm"),
            ("onEquip", "600-tick (x2 cursed) equip cooldown"),
            ("canUnequip", "block unequip while cooldown is active"),
            ("canEquipFromUse", "cannot equip directly from use"),
        ):
            with self.subTest(method=method):
                self.assertIn(
                    method,
                    ATTRIBUTE_TRINKET,
                    f"Despair Insignia port lacks upstream {method} behavior: {detail}",
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
