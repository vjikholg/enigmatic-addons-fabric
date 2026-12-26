package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.core.registries.Registries;
import net.minecraft.tags.DamageTypeTags;

import java.util.ArrayDeque;
import java.util.Deque;

public final class AddonItemHooks {
    private static final ThreadLocal<Deque<Float>> HURT_START_HEALTH =
            ThreadLocal.withInitial(ArrayDeque::new);
    private static final ThreadLocal<Boolean> SHARING_DAMAGE = new ThreadLocal<>();

    private AddonItemHooks() {}

    public static DamageSource retagFalseJustice(LivingEntity victim, DamageSource source) {
        boolean cursedAttacker = source.getEntity() instanceof Player attacker
                && SuperpositionHandler.isTheCursedOne(attacker)
                && SuperpositionHandler.hasItem(attacker, EnigmaticAddons.FALSE_JUSTICE);
        boolean cursedVictim = victim instanceof Player player
                && SuperpositionHandler.isTheCursedOne(player)
                && SuperpositionHandler.hasItem(player, EnigmaticAddons.FALSE_JUSTICE);
        if (!cursedAttacker && !cursedVictim) return source;
        var holder = victim.level().registryAccess().registryOrThrow(Registries.DAMAGE_TYPE)
                .getHolderOrThrow(net.minecraft.resources.ResourceKey.create(Registries.DAMAGE_TYPE,
                        new net.minecraft.resources.ResourceLocation("enigmaticaddons", "false_justice")));
        return new DamageSource(holder, source.getDirectEntity(), source.getEntity());
    }

    public static void beforeDamage(LivingEntity victim) {
        if (victim.level().isClientSide) return;
        HURT_START_HEALTH.get().push(victim.getHealth());
    }

    public static float modifyDamage(LivingEntity victim, DamageSource source, float amount) {
        if (!source.is(net.minecraft.tags.DamageTypeTags.BYPASSES_ARMOR)) {
            var hunter = SuperpositionHandler.getCurioStack(victim, EnigmaticAddons.HUNTER_SCROLL);
            if (hunter != null) {
                amount = Math.max(0, amount - HunterScroll.countBonus(hunter));
                amount *= Math.max(0, 1 - 0.01F * HunterScroll.speciesBonus(hunter));
            }
        }
        amount = TotemOfMalice.raidDamage(victim, source, amount);
        if (victim instanceof net.minecraft.world.entity.player.Player player
                && SuperpositionHandler.hasCurio(player, EnigmaticAddons.NIGHT_SCROLL) && NightScroll.active(player)) {
            amount *= 1.0F - 0.16F * NightScroll.strength(player);
        }
        if (SuperpositionHandler.hasCurio(victim, EnigmaticAddons.BLESS_RING)) {
            int level = BlessRing.level(SuperpositionHandler.getCurioStack(victim, EnigmaticAddons.BLESS_RING));
            amount *= 1.0F - 0.25F * Math.min(0.2F * level, 1.0F);
        }
        if (SuperpositionHandler.hasCurio(victim, EnigmaticAddons.BROKEN_RING)) amount *= 0.9F;
        if (source.getEntity() instanceof net.minecraft.world.entity.player.Player player && BlessRing.isBlessed(player)) {
            int level = BlessRing.level(SuperpositionHandler.getCurioStack(player, EnigmaticAddons.BLESS_RING));
            if (level > 1) amount *= 1.0F + 0.2F * Math.min(0.25F * (level - 1), 1.0F);
        }
        if (SuperpositionHandler.hasCurio(victim, EnigmaticAddons.REVIVAL_LEAF)) {
            if (source.is(DamageTypes.WITHER)) return 0.0F;
            if (source.is(DamageTypes.IN_FIRE) || source.is(DamageTypes.ON_FIRE) || source.is(DamageTypes.LAVA)
                    || source.is(DamageTypes.HOT_FLOOR) || source.is(DamageTypes.FIREBALL)) amount *= 0.5F;
            if (source.is(DamageTypes.MOB_PROJECTILE)) amount /= 1.5F;
        }
        if (SuperpositionHandler.hasCurio(victim, EnigmaticAddons.SCORCHED_CHARM)) {
            if (source.is(DamageTypes.IN_FIRE) || source.is(DamageTypes.ON_FIRE)
                    || source.is(DamageTypes.HOT_FLOOR) || source.is(DamageTypes.LAVA)) return 0.0F;
            if (victim.getRandom().nextFloat() < (victim.isInLava() ? 0.2F : 0.1F)) return 0.0F;
        }
        if (SuperpositionHandler.hasCurio(victim, EnigmaticAddons.THUNDER_SCROLL)
                && source.is(DamageTypes.LIGHTNING_BOLT)) return 0.0F;
        if (SuperpositionHandler.hasCurio(victim, EnigmaticAddons.LOST_ENGINE)) {
            if (source.is(DamageTypes.FALL) || source.is(DamageTypes.EXPLOSION)
                    || source.is(DamageTypes.PLAYER_EXPLOSION) || source.is(DamageTypes.CACTUS)
                    || source.is(DamageTypes.SWEET_BERRY_BUSH)) return 0.0F;
            if (source.is(DamageTypes.MAGIC) || source.is(DamageTypes.WITHER)
                    || source.is(DamageTypes.DRAGON_BREATH)) amount *= 2.5F;
            if (source.is(DamageTypes.LIGHTNING_BOLT)) amount *= 2.0F;
        }
        if (source.getEntity() instanceof OwnableEntity ownable
                && ownable.getOwner() instanceof Player owner
                && SuperpositionHandler.hasCurio(owner, EnigmaticAddons.SANGUINARY_HANDBOOK)) {
            amount *= (float) (1.0D + SanguinaryHandbook.DAMAGE_MULTIPLIER);
        }
        if (source.getEntity() instanceof net.minecraft.world.entity.player.Player attacker
                && SuperpositionHandler.hasCurio(attacker, EnigmaticAddons.HELL_BLADE_CHARM)) {
            boolean nemesis = source.is(DamageTypes.MAGIC) || source.is(DamageTypes.INDIRECT_MAGIC)
                    || source.is(DamageTypes.WITHER) || source.is(DamageTypes.DRAGON_BREATH);
            amount *= nemesis ? 2.0F : 1.5F;
        }
        if (SuperpositionHandler.hasCurio(victim, EnigmaticAddons.HELL_BLADE_CHARM)) amount *= 0.9F;
        if (victim instanceof Player earthWearer
                && SuperpositionHandler.hasCurio(earthWearer, EnigmaticAddons.EARTH_PROMISE)
                && !earthWearer.getCooldowns().isOnCooldown(EnigmaticAddons.EARTH_PROMISE)) {
            float damage = amount;
            if (SuperpositionHandler.isTheCursedOne(earthWearer)) damage *= 0.75F;
            if (earthWearer.isAlive() && !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)
                    && damage >= earthWearer.getHealth() * 0.8F) {
                earthWearer.getCooldowns().addCooldown(EnigmaticAddons.EARTH_PROMISE, EarthPromise.COOLDOWN);
                earthWearer.addEffect(new net.minecraft.world.effect.MobEffectInstance(
                        AddonGameplay.PURE_RESISTANCE, 100, 4));
                return 0.0F;
            }
            amount = damage;
        }
        if (SuperpositionHandler.hasCurio(victim, EnigmaticAddons.QUARTZ_RING)
                && (source.is(DamageTypes.MAGIC) || source.is(DamageTypes.INDIRECT_MAGIC)
                || source.is(DamageTypes.WITHER) || source.is(DamageTypes.DRAGON_BREATH))) {
            amount *= 0.7F;
        }
        return amount;
    }

    public static float shareIllusionLanternDamage(LivingEntity victim, DamageSource source, float amount) {
        if (victim.level().isClientSide || Boolean.TRUE.equals(SHARING_DAMAGE.get()) || amount <= 0.0F
                || !(victim instanceof Player wearer)
                || !SuperpositionHandler.hasCurio(wearer, EnigmaticAddons.ILLUSION_LANTERN)
                || source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)
                || source.is(DamageTypeTags.BYPASSES_RESISTANCE)
                || source.is(DamageTypeTags.BYPASSES_ARMOR)
                || source.is(DamageTypeTags.BYPASSES_ENCHANTMENTS)
                || source.is(DamageTypeTags.BYPASSES_EFFECTS)) {
            return amount;
        }

        var recipients = victim.level().getEntitiesOfClass(LivingEntity.class, wearer.getBoundingBox().inflate(8.0),
                entity -> entity.isAlive()
                        && !(entity instanceof OwnableEntity ownable && ownable.getOwner() == wearer)
                        && entity != source.getEntity()
                        && entity != wearer
                        && !wearer.isAlliedTo(entity)
                        && !SuperpositionHandler.hasCurio(entity, EnigmaticAddons.ILLUSION_LANTERN));
        int count = recipients.size();
        if (count == 0) return amount;

        float baseDamage = amount / ((count + 1.0F) * (count + 1.0F));
        SHARING_DAMAGE.set(true);
        try {
            var magicType = wearer.level().registryAccess()
                    .registryOrThrow(Registries.DAMAGE_TYPE)
                    .getHolderOrThrow(DamageTypes.MAGIC);
            DamageSource sharedSource = new DamageSource(magicType, wearer);
            for (LivingEntity recipient : recipients) {
                recipient.hurt(sharedSource, baseDamage * count);
            }
        } finally {
            SHARING_DAMAGE.remove();
        }
        return baseDamage * (2 * count + 1);
    }

    public static void afterDamage(LivingEntity victim, DamageSource source, boolean accepted) {
        if (victim.level().isClientSide) return;
        Deque<Float> healthStack = HURT_START_HEALTH.get();
        float amount = 0.0F;
        if (!healthStack.isEmpty()) {
            amount = Math.max(0.0F, healthStack.pop() - victim.getHealth());
            if (healthStack.isEmpty()) HURT_START_HEALTH.remove();
        }
        if (!accepted || amount <= 0.0F) return;
        if (source.getEntity() instanceof net.minecraft.world.entity.player.Player player
                && SuperpositionHandler.isTheCursedOne(player) && SuperpositionHandler.hasCurio(player, EnigmaticAddons.NIGHT_SCROLL)) {
            player.heal(amount * 0.08F * NightScroll.strength(player));
        }
        if (!victim.level().isClientSide && amount > 0 && source.getEntity() instanceof LivingEntity attacker
                && SuperpositionHandler.hasCurio(attacker, EnigmaticAddons.REVIVAL_LEAF)) {
            victim.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.POISON, 160, 1));
        }
        if (!victim.level().isClientSide && amount > 0 && victim.isOnFire()
                && source.getEntity() instanceof LivingEntity attacker
                && SuperpositionHandler.hasCurio(attacker, EnigmaticAddons.SCORCHED_CHARM)) {
            attacker.heal(amount * 0.2F);
        }
        if (!victim.level().isClientSide && amount > 0
                && source.getEntity() instanceof Player blade
                && SuperpositionHandler.hasCurio(blade, EnigmaticAddons.HELL_BLADE_CHARM)) {
            float threshold = SuperpositionHandler.isTheCursedOne(blade) ? 0.5F : 0.75F;
            if (victim.getHealth() <= amount * threshold && !victim.getType().toString().contains("dummy")) {
                float victimHealth = victim.getHealth();
                blade.heal(victimHealth * 0.8F);
            }
        }
        if (!victim.level().isClientSide && amount > 0
                && victim instanceof Player wearer
                && ThunderScroll.has(wearer)
                && source.getEntity() instanceof LivingEntity attacker
                && attacker != victim
                && victim.getRandom().nextFloat() < ThunderScroll.STRIKE_CHANCE
                && victim.level() instanceof ServerLevel serverLevel) {
            ThunderScroll.strike(serverLevel, attacker);
        }
    }
}
