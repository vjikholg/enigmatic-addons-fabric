package dev.prominence.enigmaticaddons.mixin;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import dev.prominence.enigmaticaddons.EarthPromise;
import dev.prominence.enigmaticaddons.EnigmaticAddons;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(Player.class)
abstract class MiningSpeedMixin {
    @Inject(method = "getDestroySpeed", at = @At("RETURN"), cancellable = true)
    private void enigmaticaddons$miningSpeed(BlockState state, CallbackInfoReturnable<Float> cir) {
        Player player = (Player) (Object) this;
        float modifier = 0.0F;
        if (SuperpositionHandler.hasCurio(player, EnigmaticAddons.EARTH_PROMISE)) {
            modifier += EarthPromise.miningBonus();
        }
        if (SuperpositionHandler.hasCurio(player, EnigmaticAddons.SURVIVOR_SCROLL)) {
            modifier += 0.1F;
        }
        if (modifier > 0.0F) cir.setReturnValue(cir.getReturnValueF() * (1.0F + modifier));
    }
}
