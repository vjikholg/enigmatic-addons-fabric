package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.config.OmniconfigHandler;
import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.registries.EnigmaticItems;
import com.aizistral.enigmaticlegacy.items.CursedRing;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.loot.v2.LootTableEvents;
import net.fabricmc.fabric.api.object.builder.v1.trade.TradeOfferHelper;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.monster.Ghast;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.Level;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.level.storage.loot.BuiltInLootTables;
import net.minecraft.world.level.storage.loot.entries.LootItem;
import net.minecraft.world.level.storage.loot.functions.SetItemCountFunction;
import net.minecraft.world.level.storage.loot.providers.number.UniformGenerator;

final class AddonLoot {
    private AddonLoot() {}

    static void register() {
        Item fragment = getItem("earth_heart_fragment");
        Item ichor = getItem("ichor_droplet");
        LootTableEvents.MODIFY.register((resourceManager, lootManager, id, table, source) -> {
            if (SuperpositionHandler.getOverworldDungeons().contains(id)
                    && !SuperpositionHandler.getWaterDungeons().contains(id)
                    && !BuiltInLootTables.PILLAGER_OUTPOST.equals(id)) {
                table.pool(SuperpositionHandler.constructLootPool("earth_bonus", -1F, 1F,
                        LootItem.lootTableItem(fragment).apply(SetItemCountFunction.setCount(UniformGenerator.between(1, 2)))));
            }

            if (OmniconfigHandler.customDungeonLootEnabled.getValue() && SuperpositionHandler.getNetherDungeons().contains(id)) {
                table.pool(SuperpositionHandler.constructLootPool("ichor", -6F, 2F,
                        LootItem.lootTableItem(ichor).apply(SetItemCountFunction.setCount(UniformGenerator.between(1, 3)))));
            }
        });

        ServerLivingEntityEvents.AFTER_DEATH.register((victim, source) -> {
            if (!(source.getEntity() instanceof ServerPlayer player)
                    || !SuperpositionHandler.isTheCursedOne(player)
                    || !victim.level().getGameRules().getBoolean(GameRules.RULE_DOMOBLOOT)) {
                return;
            }

            var position = victim.blockPosition();
            if (victim instanceof Monster && victim.level().dimension() == Level.OVERWORLD
                    && position.getY() <= 0 && !victim.level().canSeeSky(position)) {
                int chance = 30 + EnchantmentHelper.getMobLooting(player) * 15;
                if (victim.getRandom().nextInt(1000) < chance) {
                    victim.spawnAtLocation(fragment);
                }
            }
            if (victim instanceof Ghast && CursedRing.enableSpecialDrops.getValue()) {
                if (victim.getRandom().nextInt(100) < 60) {
                    victim.spawnAtLocation(ichor);
                }
                if (victim.getRandom().nextInt(100) < 40) {
                    victim.spawnAtLocation(ichor);
                }
            }
        });

        TradeOfferHelper.registerWanderingTraderOffers(2, offers -> {
            offers.add((trader, random) -> new MerchantOffer(
                    new ItemStack(fragment), new ItemStack(Items.EMERALD, 20),
                    new ItemStack(EnigmaticItems.EARTH_HEART), 1, 5, 0.2F));
            offers.add((trader, random) -> new MerchantOffer(
                    new ItemStack(Items.EMERALD, 4), new ItemStack(fragment), 2, 5, 0.25F));
        });
    }

    private static Item getItem(String path) {
        return BuiltInRegistries.ITEM.getOptional(new ResourceLocation(EnigmaticAddons.MOD_ID, path)).orElseThrow();
    }
}
