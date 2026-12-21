package dev.prominence.enigmaticaddons;

import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;
import net.minecraft.core.Registry;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.AreaEffectCloud;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.item.BowItem;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.alchemy.PotionUtils;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;

import java.util.ArrayList;
import java.util.List;

public final class AddonDragonBow extends BowItem {
    static final int MAX_EFFECTS = 4;
    static final String EFFECTS_TAG = "CustomPotionEffects";
    static final AddonDragonBow ITEM = new AddonDragonBow();
    public static final EntityType<BreathArrow> ARROW = EntityType.Builder
            .<BreathArrow>of(BreathArrow::new, MobCategory.MISC)
            .sized(0.5F, 0.5F).clientTrackingRange(4).updateInterval(20).build("enigmaticaddons:dragon_breath_arrow");

    private AddonDragonBow() {
        super(new Properties().rarity(Rarity.EPIC).durability(1024));
    }

    static void register() {
        Registry.register(BuiltInRegistries.ENTITY_TYPE, new ResourceLocation(EnigmaticAddons.MOD_ID, "dragon_breath_arrow"), ARROW);
        Registry.register(BuiltInRegistries.ITEM, new ResourceLocation(EnigmaticAddons.MOD_ID, "dragon_bow"), ITEM);
        ItemGroupEvents.modifyEntriesEvent(CreativeModeTabs.COMBAT).register(entries -> entries.accept(ITEM));
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        player.startUsingItem(hand);
        return InteractionResultHolder.consume(player.getItemInHand(hand));
    }

    @Override
    public void appendHoverText(ItemStack stack, Level level, List<Component> tooltip, TooltipFlag flag) {
        if (PotionUtils.getCustomEffects(stack).isEmpty()) {
            tooltip.add(Component.translatable("tooltip.enigmaticaddons.dragon_bow"));
        } else {
            PotionUtils.addPotionTooltip(stack, tooltip, 0.2F);
        }
    }

    @Override
    public void releaseUsing(ItemStack stack, Level level, LivingEntity user, int timeLeft) {
        if (!(user instanceof Player player) || level.isClientSide) {
            return;
        }
        float charge = (getUseDuration(stack) - timeLeft) / 32F;
        float power = Math.min((charge * charge + charge * 2F) / 3F, 1F);
        if (power < 0.1F) {
            return;
        }

        int multishot = EnchantmentHelper.getItemEnchantmentLevel(Enchantments.MULTISHOT, stack) > 0 ? 1 : 0;
        int punch = EnchantmentHelper.getItemEnchantmentLevel(Enchantments.PUNCH_ARROWS, stack);
        int damage = EnchantmentHelper.getItemEnchantmentLevel(Enchantments.POWER_ARROWS, stack);
        List<MobEffectInstance> effects = PotionUtils.getCustomEffects(stack);
        for (int shot = -multishot; shot <= multishot; shot++) {
            BreathArrow arrow = new BreathArrow(player, level, effects);
            arrow.shootFromRotation(player, player.getXRot(), player.getYRot(), 0, power * 3.6F, 1F);
            arrow.setDeltaMovement(arrow.getDeltaMovement().scale(0.95).add(0, 0.135 * shot, 0));
            arrow.setBaseDamage(arrow.getBaseDamage() + damage * 0.8);
            arrow.setKnockback(punch);
            level.addFreshEntity(arrow);
        }
        stack.hurtAndBreak(1, player, owner -> owner.broadcastBreakEvent(player.getUsedItemHand()));
        level.playSound(null, player.getX(), player.getY(), player.getZ(), SoundEvents.ARROW_SHOOT,
                SoundSource.PLAYERS, 1F, 2.5F / (player.getRandom().nextFloat() * 0.4F + 1.2F) + power * 0.5F);
        player.awardStat(Stats.ITEM_USED.get(this));
    }

    public static final class BreathArrow extends AbstractArrow {
        private final List<MobEffectInstance> effects = new ArrayList<>();

        private BreathArrow(EntityType<? extends BreathArrow> type, Level level) {
            super(type, level);
            setBaseDamage(getBaseDamage() * 2);
        }

        private BreathArrow(Player player, Level level, List<MobEffectInstance> effects) {
            super(ARROW, player, level);
            setBaseDamage(getBaseDamage() * 2);
            this.effects.addAll(effects);
        }

        @Override
        public void tick() {
            super.tick();
            if (level().isClientSide) {
                var motion = getDeltaMovement();
                int count = Math.max(1, Mth.ceil(motion.length() * 1.25));
                for (int i = 0; i < count; i++) {
                    var position = position().add(motion.scale((double) i / count));
                    level().addParticle(ParticleTypes.DRAGON_BREATH, position.x, position.y, position.z,
                            -motion.x * 0.1, -motion.y * 0.1, -motion.z * 0.1);
                }
            } else if (inGround && !isRemoved()) {
                summonCloud();
            }
        }

        @Override
        protected void onHit(HitResult result) {
            super.onHit(result);
            if (!level().isClientSide && result instanceof EntityHitResult hit && !ownedBy(hit.getEntity())) {
                hit.getEntity().invulnerableTime = 0;
                setPos(position().add(getDeltaMovement().scale(0.5)));
                summonCloud();
            }
        }

        private void summonCloud() {
            int damage = Mth.floor(Mth.ceil(Math.sqrt(getDeltaMovement().length()) * getBaseDamage()) / 4F);
            AreaEffectCloud cloud = new AreaEffectCloud(level(), getX(), getY(), getZ());
            if (getOwner() instanceof LivingEntity owner) {
                cloud.setOwner(owner);
            }
            cloud.setParticle(ParticleTypes.DRAGON_BREATH);
            cloud.setRadius(1.5F);
            cloud.setDuration(100);
            cloud.setRadiusOnUse(0.1F);
            cloud.setDurationOnUse(-1);
            cloud.setWaitTime(1);
            cloud.addEffect(new MobEffectInstance(AddonGameplay.DRAGON_BREATH, 1, damage));
            for (var effect : effects) {
                cloud.addEffect(new MobEffectInstance(effect.getEffect(), effect.getDuration() / 5, effect.getAmplifier()));
            }
            for (var target : level().getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(4, 2, 4))) {
                if (distanceToSqr(target) < 12 && target != getOwner()) {
                    cloud.setPos(target.getX(), target.getY(), target.getZ());
                    break;
                }
            }
            level().addFreshEntity(cloud);
            discard();
        }

        @Override
        protected ItemStack getPickupItem() {
            return ItemStack.EMPTY;
        }

        @Override
        public void addAdditionalSaveData(CompoundTag tag) {
            super.addAdditionalSaveData(tag);
            var list = new net.minecraft.nbt.ListTag();
            for (var effect : effects) {
                list.add(effect.save(new CompoundTag()));
            }
            tag.put(EFFECTS_TAG, list);
        }

        @Override
        public void readAdditionalSaveData(CompoundTag tag) {
            super.readAdditionalSaveData(tag);
            effects.clear();
            effects.addAll(PotionUtils.getCustomEffects(tag));
        }
    }
}
