package dev.prominence.enigmaticaddons.mixin;

import dev.prominence.enigmaticaddons.TotemOfMalice;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(LivingEntity.class)
abstract class TotemProtectionMixin {
    @Inject(method = "checkTotemDeathProtection", at = @At("RETURN"), cancellable = true)
    private void enigmaticaddons$tryMaliceTotem(DamageSource source, CallbackInfoReturnable<Boolean> result) {
        if (!result.getReturnValue() && (Object) this instanceof ServerPlayer player
                && TotemOfMalice.protect(player, source)) {
            result.setReturnValue(true);
        }
    }

}
