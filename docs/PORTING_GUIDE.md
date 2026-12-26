# Enigmatic Addons — Fabric porting guide (for local LLM workers)

This project is a Forge 1.20.1 -> Fabric 1.20.1 port of Auviotre's Enigmatic Addons.
Upstream reference (read-only): `G:/projects/enigmatic-addons-upstream-reference`

## Hard rules

- Package: `dev.prominence.enigmaticaddons`
- Java source root: `src/main/java/dev/prominence/enigmaticaddons/`
- Java 17, Mojang official mappings (`net.minecraft.world.*`).
- NEVER import `net.minecraftforge.*` or `top.theillusivec4.curios.*` or `org.spongepowered.*`.
- NEVER use Forge annotations (`@OnlyIn`, `@SubscribeEvent`, `@Mod`, etc.).
- Do not edit `build.gradle` or `settings.gradle`.
- Do not add new dependencies.
- Keep existing code style: 4-space indent, `public final class X`, short methods.
- All new item classes must live in `dev.prominence.enigmaticaddons`.

## Base classes and helpers already available

From the Enigmatic Legacy Fabric port (`com.aizistral.enigmaticlegacy.*`):

- `com.aizistral.enigmaticlegacy.items.generic.ItemBase` — plain item.
  - constructor: `super(getDefaultProperties()....)` (static helper returns Item.Properties).
- `com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio` — trinket item.
- `com.aizistral.enigmaticlegacy.helpers.ItemLoreHelper` — `addLocalizedString(list, key, ...)`.
- `com.aizistral.enigmaticlegacy.helpers.ItemNBTHelper` — NBT read/write helpers.
- `com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler` — `hasCurio(entity, item)`,
  `getCurioStack(entity, item)`, `isTheCursedOne(player)`, `setPersistentBoolean(...)`.
- `com.aizistral.enigmaticlegacy.api.items.ICursed` — marker interface (cursed-only items).
- `com.aizistral.enigmaticlegacy.fabric.TrinketsCompat` — Trinkets bridge helpers.

Local (this mod) helpers:

- `dev.prominence.enigmaticaddons.IBlessed` — marker interface (blessed-only items).
- `dev.prominence.enigmaticaddons.AddonGameplay` — registered effects:
  `DRAGON_BREATH`, `FROZEN_HEART`, `PURE_RESISTANCE`, `ICHOR_CORROSION`, `ICHOR_CURSE`.
- `dev.prominence.enigmaticaddons.AddonItemHooks` — damage hooks called by mixins.
- `dev.prominence.enigmaticaddons.AttributeTrinket` — simple attribute trinket helper.

## Forge -> Fabric replacements used by this port

| Forge / Curios | Fabric / Trinkets |
| --- | --- |
| `top.theillusivec4.curios.api.SlotContext` | `dev.emi.trinkets.api.SlotReference` |
| `curioTick(SlotContext, ItemStack)` | `tick(ItemStack, SlotReference, LivingEntity)` |
| `onEquip(SlotContext, ItemStack, ItemStack)` | `onEquip(ItemStack, SlotReference, LivingEntity)` |
| `canEquip(SlotContext, ItemStack)` | `canEquip(ItemStack, SlotReference, LivingEntity)` |
| `canUnequip(SlotContext, ItemStack)` | `canUnequip(ItemStack, SlotReference, LivingEntity)` |
| `getAttributeModifiers(SlotContext, UUID, ItemStack)` | `getModifiers(ItemStack, SlotReference, LivingEntity, UUID)` |
| `MinecraftForge.EVENT_BUS.register(this)` + `@SubscribeEvent` | Fabric API events (`ServerLivingEntityEvents`, `ServerTickEvents`, `PlayerEvents`, ...) or shared mixins |
| `@OnlyIn(Dist.CLIENT)` | delete; tooltip code is already client-side |
| `level.isClientSide` | same (`net.minecraft.world.level.Level#isClientSide`) |
| `CuriosApi.getCuriosInventory(player)` | `TrinketsCompat` helpers |

Look at already-ported classes for exact patterns before writing new code:
`BlessRing.java`, `ForgerGem.java`, `ForgerCrystal.java`, `NightScroll.java`, `VoidTome.java`, `AddonDragonBow.java`.

## Registers

`EnigmaticAddons.java` holds all items. Use:

- `registerItem("id", new ClassName());` — plain item.
- `registerTrinket("id", new ClassName());` — `ItemBaseCurio` subclass.
  (`registerTrinket` also calls `TrinketsApi.registerTrinket(item, item)`.)
- For a new field: `public static final ItemBaseCurio NAME = new ClassName();`

## Translation keys

The port keeps all tooltips in `src/main/resources/assets/enigmaticaddons/lang/en_us.json`.
Copy the key names from upstream `en_us.json` (`tooltip.enigmaticaddons.*`).
Note: in the upstream Korean-origin text the `§`-like control characters are already stripped in this project.
Use plain strings only.

## Item model files

`src/main/resources/assets/enigmaticaddons/models/item/<id>.json` is required for every new item:

```json
{ "parent": "item/generated", "textures": { "layer0": "enigmaticaddons:item/<id>" } }
```

## Build / verification

Compile with:

```
.\gradlew.bat compileJava -PprominenceModsDir="G:/projects/prominence-ii-local/mods" --console=plain
```

A change is only accepted if compilation succeeds.
The full server smoke test is run separately from `G:/projects/enigmatic-ports-smoke`.
