package dev.prominence.enigmaticaddons;

import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.player.Player;

import java.util.function.Predicate;

/** Client-only accessors kept separate so dedicated servers never load client player classes. */
public final class ClientPlayerUtil {
    private ClientPlayerUtil() {
    }

    public static boolean testPlayer(Predicate<Player> predicate) {
        Player player = Minecraft.getInstance().player;
        return player != null && predicate.test(player);
    }
}
