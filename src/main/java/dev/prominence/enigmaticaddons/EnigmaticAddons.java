package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import dev.emi.trinkets.api.TrinketsApi;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;

import static net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation.ADDITION;
import static net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation.MULTIPLY_TOTAL;

public final class EnigmaticAddons implements ModInitializer {
    public static final String MOD_ID = "enigmaticaddons";
    public static final ItemBaseCurio HUNTER_SCROLL = new HunterScroll();
    public static final ItemBaseCurio NIGHT_SCROLL = new NightScroll();
    public static final ItemBaseCurio BLESS_RING = new BlessRing();
    public static final ItemBaseCurio BROKEN_RING = new BrokenRing();
    public static final ItemBaseCurio REVIVAL_LEAF = new RevivalLeaf();
    public static final Item PRIMEVAL_CUBE = new PrimevalCube();
    public static final ItemBaseCurio SURVIVOR_SCROLL = new SurvivorScroll();
    public static final ItemBaseCurio QUARTZ_RING = new AttributeTrinket(Rarity.UNCOMMON,
            new AttributeTrinket.Bonus(Attributes.ARMOR, 2, ADDITION),
            new AttributeTrinket.Bonus(Attributes.LUCK, 1.5, ADDITION));
    public static final ItemBaseCurio SCORCHED_CHARM = new ScorchedCharm();
    public static final ItemBaseCurio ADVENTURE_CHARM = new AttributeTrinket(Rarity.UNCOMMON,
            new AttributeTrinket.Bonus(Attributes.ATTACK_DAMAGE, 2, ADDITION),
            new AttributeTrinket.Bonus(Attributes.ATTACK_SPEED, 0.1, MULTIPLY_TOTAL));
    public static final ItemBaseCurio EXPLORER_SCROLL = new AttributeTrinket(Rarity.COMMON,
            new AttributeTrinket.Bonus(Attributes.MOVEMENT_SPEED, 0.08, AttributeModifier.Operation.MULTIPLY_BASE));
    public static final ItemBaseCurio DESPAIR_INSIGNIA = new AttributeTrinket(Rarity.RARE,
            new AttributeTrinket.Bonus(Attributes.ATTACK_DAMAGE, 4, ADDITION),
            new AttributeTrinket.Bonus(Attributes.ATTACK_SPEED, 0.16, MULTIPLY_TOTAL),
            new AttributeTrinket.Bonus(Attributes.MOVEMENT_SPEED, 0.05, MULTIPLY_TOTAL),
            new AttributeTrinket.Bonus(Attributes.KNOCKBACK_RESISTANCE, -0.05, MULTIPLY_TOTAL)).fireResistant();
    public static final ItemBaseCurio EARTH_PROMISE = new EarthPromise();
    public static final ItemBaseCurio LOST_ENGINE = new LostEngine();
    public static final ItemBaseCurio ILLUSION_LANTERN = new IllusionLantern();
    public static final ItemBaseCurio CURSED_XP_SCROLL = new CursedXPScroll();
    public static final ItemBaseCurio CHAOS_ELYTRA = new ChaosElytra();
    public static final Item EXTRADIMENSIONAL_SCEPTER = new ExtradimensionalScepter();
    public static final Item SOUL_FLAME_BALL = new SoulFlameBall();
    public static final ItemBaseCurio THUNDER_SCROLL = new ThunderScroll();
    public static final ItemBaseCurio HELL_BLADE_CHARM = new HellBladeCharm();
    public static final Item BLESS_POTION = new AddonPotion(AddonPotion.Kind.BLESS);
    public static final Item ASTRAL_POTION = new AddonPotion(AddonPotion.Kind.ASTRAL);
    public static final Item ICHOROOT = new Ichoroot();
    public static final Item ICHOR_DROPLET = new Item(new Item.Properties().rarity(net.minecraft.world.item.Rarity.UNCOMMON));
    public static final Item PURE_HEART = new PureHeart();
    public static final Item EARTH_HEART_FRAGMENT = new Item(new Item.Properties().rarity(net.minecraft.world.item.Rarity.UNCOMMON));
    public static final Item BLESS_AMPLIFIER = new BlessAmplifier();
    public static final Item FALSE_JUSTICE = new FalseJustice();
    public static final ItemBaseCurio FORGER_CRYSTAL = new ForgerCrystal();
    public static final ItemBaseCurio FORGER_GEM = new ForgerGem();
    public static final Item ICHOR_CURSE_BOTTLE = new IchorCurseBottle();
    public static final Item SACRED_CRYSTAL = new SacredCrystal();
    public static final Item SANGUINARY_HANDBOOK = new SanguinaryHandbook();
    public static final Item THE_BLESS = new TheBless();
    public static final Item THE_REPENTANCE = new TheRepentance();
    public static final Item BLESS_STONE = new BlessStone();

    private static Item registerItem(String name, Item item) {
        return Registry.register(BuiltInRegistries.ITEM, new ResourceLocation(MOD_ID, name), item);
    }

    private static ItemBaseCurio registerTrinket(String name, ItemBaseCurio item) {
        TrinketsApi.registerTrinket(item, item);
        ResourceLocation id = new ResourceLocation(MOD_ID, name);
        if (BuiltInRegistries.ITEM.containsKey(id)) return item;
        return (ItemBaseCurio) registerItem(name, item);
    }

    @Override
    public void onInitialize() {
        AddonGameplay.register();
        IchorSprite.register();
        AddonCrafting.register();
        registerTrinket("hunter_scroll", HUNTER_SCROLL);
        registerTrinket("night_scroll", NIGHT_SCROLL);
        registerTrinket("bless_ring", BLESS_RING);
        registerTrinket("broken_ring", BROKEN_RING);
        registerTrinket("revival_leaf", REVIVAL_LEAF);
        registerItem("primeval_cube", PRIMEVAL_CUBE);
        registerTrinket("survivor_scroll", SURVIVOR_SCROLL);
        registerTrinket("quartz_ring", QUARTZ_RING);
        registerTrinket("scorched_charm", SCORCHED_CHARM);
        registerTrinket("adventure_charm", ADVENTURE_CHARM);
        registerTrinket("explorer_scroll", EXPLORER_SCROLL);
        registerTrinket("despair_insignia", DESPAIR_INSIGNIA);
        registerTrinket("earth_promise", EARTH_PROMISE);
        registerTrinket("lost_engine", LOST_ENGINE);
        registerTrinket("illusion_lantern", ILLUSION_LANTERN);
        registerTrinket("cursed_xp_scroll", CURSED_XP_SCROLL);
        registerTrinket("chaos_elytra", CHAOS_ELYTRA);
        registerItem("extradimensional_scepter", EXTRADIMENSIONAL_SCEPTER);
        registerItem("soul_flame_ball", SOUL_FLAME_BALL);
        Registry.register(BuiltInRegistries.ENTITY_TYPE,
                new ResourceLocation(MOD_ID, "soul_flame_ball"),
                dev.prominence.enigmaticaddons.entities.SoulFlameBall.TYPE);
        registerTrinket("thunder_scroll", THUNDER_SCROLL);
        registerTrinket("hell_blade_charm", HELL_BLADE_CHARM);
        registerItem("bless_potion", BLESS_POTION);
        registerItem("astral_potion", ASTRAL_POTION);
        registerItem("ichoroot", ICHOROOT);
        registerItem("ichor_droplet", ICHOR_DROPLET);
        registerItem("pure_heart", PURE_HEART);
        registerItem("earth_heart_fragment", EARTH_HEART_FRAGMENT);
        registerItem("bless_amplifier", BLESS_AMPLIFIER);
        registerItem("false_justice", FALSE_JUSTICE);
        registerItem("forger_crystal", FORGER_CRYSTAL);
        registerTrinket("forger_crystal", FORGER_CRYSTAL);
        registerItem("forger_gem", FORGER_GEM);
        registerTrinket("forger_gem", FORGER_GEM);
        registerItem("ichor_curse_bottle", ICHOR_CURSE_BOTTLE);
        registerItem("sacred_crystal", SACRED_CRYSTAL);
        registerItem("sanguinary_handbook", SANGUINARY_HANDBOOK);
        registerItem("the_bless", THE_BLESS);
        registerItem("the_repentance", THE_REPENTANCE);
        registerItem("bless_stone", BLESS_STONE);
        registerDiagnostics();
        AddonLoot.register();
        ItemGroupEvents.modifyEntriesEvent(CreativeModeTabs.TOOLS_AND_UTILITIES)
                .register(entries -> {
                    entries.accept(SURVIVOR_SCROLL);
                    entries.accept(BLESS_STONE);
                });
    }

    private static void registerDiagnostics() {
        AddonDiagnostics.register();
    }
}
