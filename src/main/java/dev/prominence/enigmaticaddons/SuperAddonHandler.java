package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import net.minecraft.world.entity.player.Player;

public final class SuperAddonHandler {
    private SuperAddonHandler() {}

    public static boolean isOKOne(Player player) {
        return BlessRing.hasBlessRing(player) || SuperpositionHandler.isTheCursedOne(player);
    }

    public static boolean isTheBlessedOne(Player player) {
        return BlessRing.hasBlessRing(player) && !SuperpositionHandler.isTheCursedOne(player);
    }
}
