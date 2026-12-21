package dev.prominence.enigmaticaddons.mixin;

import com.aizistral.enigmaticlegacy.entities.PermanentItemEntity;
import com.aizistral.enigmaticlegacy.registries.EnigmaticBlocks;
import com.aizistral.enigmaticlegacy.registries.EnigmaticItems;
import dev.prominence.enigmaticaddons.EnigmaticAddons;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import java.util.List;

@Mixin(ItemEntity.class)
public abstract class ItemEntityMixin {
    @Inject(method = "tick", at = @At("HEAD"))
    private void enigmaticaddons$tickCube(CallbackInfo ci) {
        ItemEntity entity = (ItemEntity) (Object) this;
        if (!(entity.level() instanceof ServerLevel level) || !entity.getItem().is(EnigmaticAddons.PRIMEVAL_CUBE)) return;
        ItemStack stack = entity.getItem();
        BlockPos pos = entity.blockPosition();
        if (!stack.getOrCreateTag().getBoolean("CubeActive")) {
            if (!entity.onGround() || !level.isEmptyBlock(pos) || !level.isEmptyBlock(pos.above())
                    || !level.getBlockState(pos.below()).is(EnigmaticBlocks.ASTRAL_BLOCK)) return;
            level.removeBlock(pos.below(), false);
            stack.getOrCreateTag().putBoolean("CubeActive", true);
            entity.setNoGravity(true);
            entity.setGlowingTag(true);
            entity.setDeltaMovement(0, 0, 0);
        }
        int ticks = stack.getOrCreateTag().getInt("CubeTicks") + 1;
        stack.getOrCreateTag().putInt("CubeTicks", ticks);
        entity.setPickUpDelay(20);
        entity.setDeltaMovement(entity.getDeltaMovement().add(0, 0.001 + 0.0002 * ticks, 0));
        if (level.random.nextInt(3) == 0) {
            level.sendParticles(ParticleTypes.END_ROD, entity.getX(), entity.getY(), entity.getZ(), 1, 0, 0, 0, 0.02);
        }
        if (ticks < 45) return;
        List<Item> stones = List.of(EnigmaticItems.GOLEM_HEART, EnigmaticItems.EYE_OF_NEBULA,
                EnigmaticItems.BLAZING_CORE, EnigmaticItems.VOID_PEARL,
                EnigmaticItems.OCEAN_STONE, EnigmaticItems.ANGEL_BLESSING);
        Item result = stones.get(level.random.nextInt(stones.size()));
        PermanentItemEntity output = new PermanentItemEntity(level, entity.getX(), entity.getY(), entity.getZ(), new ItemStack(result));
        output.setGlowingTag(true);
        level.sendParticles(ParticleTypes.FLASH, entity.getX(), entity.getY(0.5), entity.getZ(), 1, 0, 0, 0, 0);
        level.sendParticles(ParticleTypes.END_ROD, entity.getX(), entity.getY(0.5), entity.getZ(), 24, 0, 0, 0, 0.25);
        level.playSound(null, entity.blockPosition(), SoundEvents.BEACON_ACTIVATE, SoundSource.AMBIENT, 5.0F, 1.5F);
        level.addFreshEntity(output);
        entity.discard();
    }
}
