package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import dev.emi.trinkets.api.TrinketsApi;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Rarity;

import static dev.prominence.enigmaticaddons.AttributeTrinket.Bonus;
import static net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation.ADDITION;
import static net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation.MULTIPLY_TOTAL;

public final class EnigmaticAddons implements ModInitializer {
    public static final String MOD_ID = "enigmaticaddons";
    public static final ItemBaseCurio HUNTER_SCROLL = new HunterScroll();
    public static final ItemBaseCurio NIGHT_SCROLL = new NightScroll();
    public static final ItemBaseCurio BLESS_RING = new BlessRing();
    public static final ItemBaseCurio BROKEN_RING = new BrokenRing();
    public static final ItemBaseCurio REVIVAL_LEAF = new RevivalLeaf();
    public static final Item PRIMEVAL_CUBE = new Item(new Item.Properties().stacksTo(1).rarity(Rarity.EPIC).fireResistant());
    public static final ItemBaseCurio SURVIVOR_SCROLL = new SurvivorScroll();
    public static final ItemBaseCurio QUARTZ_RING = new AttributeTrinket(Rarity.UNCOMMON,
            new Bonus(Attributes.ARMOR, 2, ADDITION), new Bonus(Attributes.LUCK, 1.5, ADDITION));
    public static final ItemBaseCurio SCORCHED_CHARM = new ScorchedCharm();
    public static final ItemBaseCurio ADVENTURE_CHARM = new AttributeTrinket(Rarity.UNCOMMON,
            new Bonus(Attributes.ATTACK_DAMAGE, 2, ADDITION), new Bonus(Attributes.ATTACK_SPEED, 0.1, MULTIPLY_TOTAL));
    public static final ItemBaseCurio EXPLORER_SCROLL = new AttributeTrinket(Rarity.COMMON,
            new Bonus(Attributes.MOVEMENT_SPEED, 0.08, AttributeModifier.Operation.MULTIPLY_BASE));
    public static final ItemBaseCurio DESPAIR_INSIGNIA = new AttributeTrinket(Rarity.EPIC,
            new Bonus(Attributes.ATTACK_DAMAGE, 4, ADDITION), new Bonus(Attributes.ATTACK_SPEED, 0.16, MULTIPLY_TOTAL),
            new Bonus(Attributes.MOVEMENT_SPEED, 0.05, MULTIPLY_TOTAL), new Bonus(Attributes.KNOCKBACK_RESISTANCE, -0.05, MULTIPLY_TOTAL));

    private static Item registerItem(String name, Item item) {
        return Registry.register(BuiltInRegistries.ITEM, new ResourceLocation(MOD_ID, name), item);
    }

    private static void registerTrinket(String name, ItemBaseCurio item) {
        registerItem(name, item);
        TrinketsApi.registerTrinket(item, item);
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
        registerItem("bless_potion", new AddonPotion(AddonPotion.Kind.BLESS));
        registerItem("astral_potion", new AddonPotion(AddonPotion.Kind.ASTRAL));
        registerItem("ichoroot", new Ichoroot());
        registerItem("ichor_droplet", new Item(new Item.Properties().rarity(Rarity.UNCOMMON)));
        registerItem("pure_heart", new PureHeart());
        registerItem("earth_heart_fragment", new Item(new Item.Properties().rarity(Rarity.UNCOMMON)));
        net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents.END_SERVER_TICK.register(server -> {
            for (net.minecraft.server.level.ServerPlayer player : server.getPlayerList().getPlayers()) {
                int ticks = com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler.getPersistentInteger(player, "CosmicPotion", 0);
                if (ticks > 0) com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler.setPersistentInteger(player, "CosmicPotion", ticks - 1);
            }
        });
        net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents.AFTER_DEATH.register((victim, source) -> {
            if (victim instanceof net.minecraft.world.entity.monster.Monster
                    && source.getEntity() instanceof net.minecraft.world.entity.LivingEntity attacker) {
                var stack = com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler.getCurioStack(attacker, HUNTER_SCROLL);
                if (stack != null) HunterScroll.recordKill(stack, victim);
            }
        });
        AddonLoot.register();
        ItemGroupEvents.modifyEntriesEvent(CreativeModeTabs.TOOLS_AND_UTILITIES)
                .register(entries -> entries.accept(SURVIVOR_SCROLL));
    }
}






