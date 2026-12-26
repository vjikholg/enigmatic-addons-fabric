package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import net.minecraft.server.level.ServerPlayer;

public final class TheBless {

    public static boolean hasBlessRing(ServerPlayer player) {
        return SuperpositionHandler.hasCurio(player, EnigmaticAddons.BLESS_RING);
    }

    public static boolean hasBrokenRing(ServerPlayer player) {
        return SuperpositionHandler.hasCurio(player, EnigmaticAddons.BROKEN_RING);
    }

}