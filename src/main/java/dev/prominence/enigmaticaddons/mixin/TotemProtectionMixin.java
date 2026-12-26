package dev.prominence.enigmaticaddons.mixin;

import dev.prominence.enigmaticaddons.ForgerCrystal;
import dev.prominence.enigmaticaddons.TotemOfMalice;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(LivingEntity.class)
abstract class TotemProtectionMixin {
    @Inject(method = "checkTotemDeathProtection", at = @At("RETURN"), cancellable = true)
    private void enigmaticaddons$tryMaliceTotem(DamageSource source, CallbackInfoReturnable<Boolean> result) {
        if (!result.getReturnValue() && (Object) this instanceof ServerPlayer player) {
            if (TotemOfMalice.protect(player, source)) {
                result.setReturnValue(true);
                return;
            }
            if (ForgerCrystal.isPresent(player) && tryForgerCrystal(player)) {
                result.setReturnValue(true);
            }
        }
    }

    private static boolean tryForgerCrystal(Player player) {
        for (ItemStack stack : player.getInventory().items) {
            if (stack.getOrCreateTag().getBoolean("Unbreakable")) {
                stack.addTagElement("Unbreakable", net.minecraft.nbt.ByteTag.valueOf(false));
                player.setHealth(Math.max(2.0F, player.getMaxHealth() * 0.1F));
                player.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 900, 1));
                player.addEffect(new MobEffectInstance(MobEffects.ABSORPTION, 100, 1));
                player.addEffect(new MobEffectInstance(MobEffects.FIRE_RESISTANCE, 800, 0));
                return true;
            }
        }
        return false;
    }
}
