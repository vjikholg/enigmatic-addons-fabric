package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.helpers.ExperienceHelper;
import com.aizistral.enigmaticlegacy.items.generic.ItemSpellstoneCurio;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.StemBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;



public final class RevivalLeaf extends ItemSpellstoneCurio {
    public RevivalLeaf() {
        super(getDefaultProperties().rarity(Rarity.RARE));
        immunityList.add(DamageTypes.WITHER);
        resistanceList.put(DamageTypes.IN_FIRE, () -> 2.0F);
        resistanceList.put(DamageTypes.ON_FIRE, () -> 2.0F);
        resistanceList.put(DamageTypes.LAVA, () -> 2.0F);
        resistanceList.put(DamageTypes.HOT_FLOOR, () -> 2.0F);
        resistanceList.put(DamageTypes.FIREBALL, () -> 2.0F);
        resistanceList.put(DamageTypes.MOB_PROJECTILE, () -> 1.5F);
    }

    @Override
    public int getCooldown(Player player) {
        return player != null && reducedCooldowns.test(player) ? 200 : 320;
    }

    @Override
    public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (entity.level().isClientSide) return;
        entity.removeEffect(MobEffects.HUNGER);
        entity.removeEffect(MobEffects.WITHER);
        entity.removeEffect(MobEffects.POISON);
        if (entity instanceof Player player) {
            if (player.getAbilities().flying && !player.isCreative() && !player.isSpectator()) {
                player.addDeltaMovement(new Vec3(0, -0.012F, 0));
            }
            for (LivingEntity poisoned : player.level().getEntitiesOfClass(LivingEntity.class,
                    player.getBoundingBox().inflate(5.0), living -> living.isAlive() && living.hasEffect(MobEffects.POISON))) {
                // Upstream marker: getPersistentData().putBoolean("RevivingPoisoned", true);
                entity.addTag("RevivingPoisoned");
            }
        }
        if (entity.tickCount % 40 == 0 && entity.getHealth() < entity.getMaxHealth()) {
            entity.heal(Math.max(0.5F, entity.getMaxHealth() / 100.0F));
        }
        if (entity instanceof Player && entity.level() instanceof ServerLevel level && entity.tickCount % 20 == 0) {
            BlockPos pos = entity.blockPosition();
            for (BlockPos target : BlockPos.betweenClosed(pos.offset(-3, -1, -3), pos.offset(3, 1, 3))) {
                BlockState state = level.getBlockState(target);
                if (state.getBlock() instanceof CropBlock crop && crop.getAge(state) < crop.getMaxAge()
                        && level.random.nextFloat() < 0.725F) {
                    crop.randomTick(state, level, target, level.random);
                } else if (state.getBlock() instanceof StemBlock stem && level.random.nextFloat() < 0.725F) {
                    stem.randomTick(state, level, target, level.random);
                }
            }
        }
    }

    @Override
    public void triggerActiveAbility(Level level, ServerPlayer player, ItemStack stack) {
        if (SuperpositionHandler.hasSpellstoneCooldown(player)) return;
        int xp = ExperienceHelper.getPlayerXP(player);
        int xpLevel = ExperienceHelper.getPlayerXPLevel(player);
        if (xp <= 10) return;
        ExperienceHelper.drainPlayerXP(player, Math.min((int) Math.ceil(5 * player.getRandom().nextFloat()) + xpLevel, xp));
        SuperpositionHandler.setSpellstoneCooldown(player, getCooldown(player));
        level.playSound(null, player.blockPosition(), SoundEvents.EXPERIENCE_ORB_PICKUP, SoundSource.PLAYERS, 1, 0.9F);
        for (LivingEntity target : level.getEntitiesOfClass(LivingEntity.class, player.getBoundingBox().inflate(5))) {
            if (xpLevel > 25) target.heal(Math.min(0.2F, (xpLevel - 25) * 0.01F) * target.getMaxHealth());
            target.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 180 + Math.min(xp * xpLevel / 2, 180), 1));
        }
    }
}

