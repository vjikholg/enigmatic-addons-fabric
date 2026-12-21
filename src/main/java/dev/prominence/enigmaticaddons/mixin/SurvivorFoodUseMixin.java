package dev.prominence.enigmaticaddons.mixin;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import dev.prominence.enigmaticaddons.EnigmaticAddons;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.UseAnim;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(LivingEntity.class)
abstract class SurvivorFoodUseMixin {
    @Redirect(method = "startUsingItem", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/item/ItemStack;getUseDuration()I"))
    private int enigmaticaddons$shortenFoodUse(ItemStack stack) {
        int duration = stack.getUseDuration();
        LivingEntity wearer = (LivingEntity) (Object) this;
        UseAnim animation = stack.getUseAnimation();
        if ((stack.isEdible() || animation == UseAnim.EAT || animation == UseAnim.DRINK)
                && wearer.getHealth() < wearer.getMaxHealth() * 0.4F
                && SuperpositionHandler.hasCurio(wearer, EnigmaticAddons.SURVIVOR_SCROLL)) {
            return Math.max(1, duration * 3 / 4);
        }
        return duration;
    }
}
