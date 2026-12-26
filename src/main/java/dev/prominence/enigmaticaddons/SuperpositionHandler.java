package dev.prominence.enigmaticaddons;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;

public final class SuperpositionHandler {

    public static boolean hasCurio(ServerPlayer player, String name) {
        // Check if player has curio code here
        return false;
    }

    public static ItemStack getCurioStack(ServerPlayer player, String name) {
        // Get curio stack code here
        return null;
    }

    public static void setPersistentInteger(ServerPlayer player, String name, int value) {
        // Set persistent integer code here
    }

    public static int getPersistentInteger(ServerPlayer player, String name, int defaultValue) {
        // Get persistent integer code here
        return 0;
    }

}