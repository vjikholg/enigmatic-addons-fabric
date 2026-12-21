package dev.prominence.enigmaticaddons;

import dev.emi.trinkets.api.TrinketsApi;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;

public final class EnigmaticAddons implements ModInitializer {
    public static final String MOD_ID = "enigmaticaddons";
    public static final Item SURVIVOR_SCROLL = new SurvivorScroll();

    @Override
    public void onInitialize() {
        Registry.register(BuiltInRegistries.ITEM, new ResourceLocation(MOD_ID, "survivor_scroll"), SURVIVOR_SCROLL);
        TrinketsApi.registerTrinket(SURVIVOR_SCROLL, (SurvivorScroll) SURVIVOR_SCROLL);
        ItemGroupEvents.modifyEntriesEvent(CreativeModeTabs.TOOLS_AND_UTILITIES)
                .register(entries -> entries.accept(SURVIVOR_SCROLL));
    }
}
