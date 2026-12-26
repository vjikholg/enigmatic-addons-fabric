package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.mojang.brigadier.Command;
import dev.emi.trinkets.api.TrinketsApi;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.Item;

import java.util.ArrayList;
import java.util.List;

final class AddonDiagnostics {
    private static final List<Item> REQUIRED_TRINKETS = List.of(
            EnigmaticAddons.QUARTZ_RING,
            EnigmaticAddons.ADVENTURE_CHARM,
            EnigmaticAddons.EXPLORER_SCROLL,
            EnigmaticAddons.DESPAIR_INSIGNIA
    );
    private static final List<String> REQUIRED_ITEMS = List.of(
            "bless_potion", "astral_potion", "ichoroot", "ichor_droplet",
            "pure_heart", "earth_heart_fragment", "bless_amplifier", "false_justice",
            "forger_crystal", "forger_gem", "ichor_curse_bottle", "sacred_crystal",
            "sanguinary_handbook", "the_bless", "the_repentance"
    );
    private AddonDiagnostics() {}

    static void register() {
        CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) ->
                dispatcher.register(Commands.literal("enigmaticaddons")
                        .then(Commands.literal("selftest")
                                .requires(source -> source.hasPermission(2))
                                .executes(context -> run(context.getSource().getPlayerOrException())))));
    }

    private static int run(ServerPlayer player) {
        List<String> failures = new ArrayList<>();
        for (String id : REQUIRED_ITEMS) {
            if (net.minecraft.core.registries.BuiltInRegistries.ITEM
                    .getOptional(new ResourceLocation(EnigmaticAddons.MOD_ID, id)).isEmpty()) {
                failures.add("missing item " + id);
            }
        }
        for (Item item : REQUIRED_TRINKETS) {
            if (TrinketsApi.getTrinket(item) == TrinketsApi.getDefaultTrinket()) {
                failures.add("not registered as Trinket: " + item);
            }
        }
        int previous = SuperpositionHandler.getPersistentInteger(player, "CosmicPotion", 0);
        int afterOne;
        int afterTwo;
        try {
            SuperpositionHandler.setPersistentInteger(player, "CosmicPotion", 2);
            afterOne = AddonPotion.tickCosmicCooldown(player);
            afterTwo = AddonPotion.tickCosmicCooldown(player);
        } finally {
            if (previous <= 0) SuperpositionHandler.removePersistentTag(player, "CosmicPotion");
            else SuperpositionHandler.setPersistentInteger(player, "CosmicPotion", previous);
        }
        if (afterOne != 1 || afterTwo != 0) {
            failures.add("cooldown decrement expected 2 -> 1 -> 0, got 2 -> " + afterOne + " -> " + afterTwo);
        }

        if (failures.isEmpty()) {
            player.sendSystemMessage(Component.literal(
                    "Enigmatic Addons self-test passed: restored item ids, trinket registrations, and cooldown ticks. Client textures are not checked by this server command."));
            return Command.SINGLE_SUCCESS;
        }
        player.sendSystemMessage(Component.literal("Enigmatic Addons self-test failed: " + String.join("; ", failures)));
        return 0;
    }
}
