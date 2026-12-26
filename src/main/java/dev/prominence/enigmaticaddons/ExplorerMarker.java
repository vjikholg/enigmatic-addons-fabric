package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.block.entity.RandomizableContainerBlockEntity;

/** Loot-container marker pulse used by Explorer Scroll. */
public final class ExplorerMarker {
    private ExplorerMarker() {}

    public static void trigger(ServerLevel level, ServerPlayer player) {
        if (player.getCooldowns().isOnCooldown(EnigmaticAddons.EXPLORER_SCROLL)) return;
        player.playNotifySound(SoundEvents.EXPERIENCE_ORB_PICKUP, SoundSource.PLAYERS, 1.0F, 1.0F);
        player.getCooldowns().addCooldown(EnigmaticAddons.EXPLORER_SCROLL, 320);
        BlockPos center = player.blockPosition();
        for (BlockPos pos : BlockPos.betweenClosed(center.offset(5, 5, 5), center.offset(-5, -5, -5))) {
            if (level.getBlockEntity(pos) instanceof RandomizableContainerBlockEntity container
                    && container.saveWithoutMetadata().contains("LootTable")) {
                mark(level, pos, player);
            }
        }
    }

    public static void mark(ServerLevel level, BlockPos pos, ServerPlayer player) {
        level.sendParticles(player, ParticleTypes.GLOW, true, pos.getX() + 0.5, pos.getY() + 0.5,
                pos.getZ() + 0.5, 4, 0.25, 0.25, 0.25, 0.0);
    }
}
