package dev.prominence.enigmaticaddons.mixin;

import com.aizistral.enigmaticlegacy.entities.PermanentItemEntity;
import dev.prominence.enigmaticaddons.ExtradimensionalScepter;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(PermanentItemEntity.class)
public abstract class PermanentItemEntityMixin {
    @Inject(method = "tick", at = @At("HEAD"))
    private void enigmaticaddons$tickExtradimensionalLock(CallbackInfo ci) {
        ExtradimensionalScepter.tickLock((PermanentItemEntity) (Object) this);
    }

    @Inject(method = "isCurrentlyGlowing", at = @At("RETURN"), cancellable = true)
    private void enigmaticaddons$hideExtradimensionalLockGlow(CallbackInfoReturnable<Boolean> result) {
        PermanentItemEntity self = (PermanentItemEntity) (Object) this;
        if (ExtradimensionalScepter.isLock(self)) result.setReturnValue(false);
    }
}
