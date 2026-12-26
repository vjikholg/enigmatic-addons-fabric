package dev.prominence.enigmaticaddons.mixin;

import dev.prominence.enigmaticaddons.AddonGameplay;
import dev.prominence.enigmaticaddons.ChaosElytra;
import dev.prominence.enigmaticaddons.ExtradimensionalScepter;
import dev.prominence.enigmaticaddons.FrostEnchantment;
import dev.prominence.enigmaticaddons.AddonItemHooks;
import dev.prominence.enigmaticaddons.CurseBoost;
import dev.prominence.enigmaticaddons.EnigmaticAddons;
import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import dev.prominence.enigmaticaddons.IchorSprite;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(LivingEntity.class)
public abstract class LivingEntityMixin {
    @Inject(method = "tick", at = @At("HEAD"))
    private void addons$infectedTick(CallbackInfo ci) {
        LivingEntity self = (LivingEntity) (Object) this;
        ExtradimensionalScepter.tickCombatCounter(self);
        if (!self.level().isClientSide && self.getTags().contains("enigmaticaddons_ichor_infected"))
            AddonGameplay.updateInfectedHealth(self);
    }

    @Inject(method = "canFreeze", at = @At("RETURN"), cancellable = true)
    private void addons$freeze(CallbackInfoReturnable<Boolean> result) {
        LivingEntity self = (LivingEntity) (Object) this;
        if (self.hasEffect(AddonGameplay.FROZEN_HEART)) result.setReturnValue(false);
    }

    @ModifyVariable(method = "hurt", at = @At("HEAD"), index = 1, argsOnly = true)
    private DamageSource addons$falseJusticeSource(DamageSource source) {
        return AddonItemHooks.retagFalseJustice((LivingEntity) (Object) this, source);
    }

    @ModifyVariable(method = "hurt", at = @At("HEAD"), argsOnly = true, ordinal = 0)
    private float addons$damage(float amount, DamageSource source, float originalAmount) {
        LivingEntity self = (LivingEntity) (Object) this;
        if (source.getEntity() instanceof Player player) CurseBoost.onEncounter(self, player);
        amount = AddonItemHooks.modifyDamage(self, source, amount);
        MobEffectInstance resistance = self.getEffect(AddonGameplay.PURE_RESISTANCE);
        if (resistance != null) {
            int amplifier = resistance.getAmplifier();
            if (self.getRandom().nextInt(5) <= amplifier) return 0;
            amount *= Math.max(0, 0.2F * (4 - amplifier));
        }
        MobEffectInstance corrosion = self.getEffect(AddonGameplay.ICHOR_CORROSION);
        if (corrosion != null) amount *= 1 + (corrosion.getAmplifier() + 1) * 0.1F;
        int curses = 0;
        for (var armor : self.getArmorSlots()) curses += EnchantmentHelper.getItemEnchantmentLevel(FrostEnchantment.REDEMPTION, armor);
        return amount * (1 + Math.min(0.9F, curses * 0.04F));
    }

    @ModifyVariable(
            method = "actuallyHurt",
            at = @At(
                    value = "INVOKE",
                    target = "Lnet/minecraft/world/damagesource/CombatTracker;recordDamage(Lnet/minecraft/world/damagesource/DamageSource;F)V"
            ),
            ordinal = 0
    )
    private float addons$shareIllusionLanternDamage(float amount, DamageSource source, float originalAmount) {
        return AddonItemHooks.shareIllusionLanternDamage((LivingEntity) (Object) this, source, amount);
    }

    @ModifyVariable(method = "causeFallDamage", at = @At("HEAD"), argsOnly = true, ordinal = 0)
    private float addons$explorerFall(float distance) {
        LivingEntity self = (LivingEntity) (Object) this;
        if (SuperpositionHandler.hasCurio(self, EnigmaticAddons.EXPLORER_SCROLL)) {
            distance -= 1.2F;
        }
        return Math.max(0.0F, distance);
    }

    @Inject(method = "causeFallDamage", at = @At("HEAD"), cancellable = true)
    private void addons$chaosElytraFall(float distance, float damageMultiplier, DamageSource source,
                                         CallbackInfoReturnable<Boolean> result) {
        LivingEntity self = (LivingEntity) (Object) this;
        if (self instanceof Player player && ChaosElytra.handleFallDamage(player)) {
            result.setReturnValue(false);
        }
    }

    @Inject(method = "hurt", at = @At("HEAD"))
    private void addons$beforeDamage(DamageSource source, float amount, CallbackInfoReturnable<Boolean> result) {
        AddonItemHooks.beforeDamage((LivingEntity) (Object) this);
    }

    @Inject(method = "hurt", at = @At("RETURN"))
    private void addons$afterDamage(DamageSource source, float amount, CallbackInfoReturnable<Boolean> result) {
        AddonItemHooks.afterDamage((LivingEntity) (Object) this, source, result.getReturnValue());
    }

    @Inject(method = "die", at = @At("HEAD"), cancellable = true)
    private void addons$ichorInfection(DamageSource source, CallbackInfo ci) {
        LivingEntity self = (LivingEntity) (Object) this;
        if (self.level().isClientSide || !(self instanceof Monster monster) || !self.level().dimension().equals(Level.NETHER)
                || !self.getTags().contains("enigmaticaddons_natural_spawn")
                || self.getTags().contains("enigmaticaddons_ichor_infected")
                || !(source.getEntity() instanceof LivingEntity attacker) || !attacker.hasEffect(AddonGameplay.ICHOR_CURSE)
                || monster.getTarget() != attacker || !monster.hasLineOfSight(attacker)) return;
        self.addTag("enigmaticaddons_ichor_infected");
        if (self.level() instanceof ServerLevel server) {
            int amplifier = attacker.getEffect(AddonGameplay.ICHOR_CURSE).getAmplifier();
            int count = self.getRandom().nextInt(1, 3 + amplifier / 2);
            for (int i = 0; i < count; i++) {
                IchorSprite sprite = IchorSprite.TYPE.create(server);
                if (sprite == null) continue;
                sprite.setPos(self.getEyePosition());
                sprite.setOwner(monster);
                server.addFreshEntity(sprite);
                server.sendParticles(ParticleTypes.EXPLOSION, sprite.getX(), sprite.getY(), sprite.getZ(), 1, 0, 0, 0, 0);
            }
        }
        self.setHealth(self.getMaxHealth() * 0.75F);
        self.addEffect(new MobEffectInstance(AddonGameplay.PURE_RESISTANCE, 200, 3));
        ci.cancel();
    }
}
