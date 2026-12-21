package dev.prominence.enigmaticaddons;

import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.world.Difficulty;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.monster.Vex;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.minecraft.nbt.CompoundTag;
import java.util.UUID;
import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;

public final class IchorSprite extends Vex {
    public static final EntityType<IchorSprite> TYPE = EntityType.Builder.<IchorSprite>of(IchorSprite::new, MobCategory.MISC)
            .sized(0.6F, 1.1F).clientTrackingRange(8).build("enigmaticaddons:ichor_sprite");
    private int charge;
    private int ageWithoutOwner;
    private UUID ownerId;

    public IchorSprite(EntityType<? extends Vex> type, net.minecraft.world.level.Level level) { super(type, level); }

    public static void register() {
        CobwebBall.register();
        Registry.register(BuiltInRegistries.ENTITY_TYPE, new ResourceLocation(EnigmaticAddons.MOD_ID, "ichor_sprite"), TYPE);
        AttributeSupplier.Builder attributes = Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 32)
                .add(Attributes.MOVEMENT_SPEED, 0.16).add(Attributes.FLYING_SPEED, 0.15)
                .add(Attributes.ATTACK_DAMAGE, 4).add(Attributes.FOLLOW_RANGE, 48);
        FabricDefaultAttributeRegistry.register(TYPE, attributes);
    }

    @Override protected void registerGoals() {}

    @Override public void setOwner(Mob owner) {
        super.setOwner(owner);
        ownerId = owner == null ? null : owner.getUUID();
    }

    @Override public Mob getOwner() {
        Mob owner = super.getOwner();
        if (owner != null && !owner.isRemoved()) return owner;
        if (ownerId != null && level() instanceof ServerLevel server && server.getEntity(ownerId) instanceof Mob mob) {
            super.setOwner(mob);
            return mob;
        }
        return null;
    }

    @Override public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (ownerId != null) tag.putUUID("IchorOwner", ownerId);
    }

    @Override public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.hasUUID("IchorOwner")) ownerId = tag.getUUID("IchorOwner");
    }

    @Override public void tick() {
        super.tick();
        if (!(level() instanceof ServerLevel server)) return;
        Mob owner = getOwner();
        if (owner == null || !owner.isAlive()) {
            if (++ageWithoutOwner > 24) discard();
            return;
        }
        ageWithoutOwner = 0;
        LivingEntity target = owner.getTarget();
        if (target == null || !target.isAlive()) target = owner.getLastHurtByMob();
        if (target == null || !target.isAlive()) target = owner.getLastHurtMob();
        if (target == owner || target == this || target != null && !target.isAlive()) target = null;
        setTarget(target);
        if (target == null) {
            charge = 0;
            if (distanceToSqr(owner) > 9) moveControl.setWantedPosition(owner.getX(), owner.getY(0.7), owner.getZ(), 1);
            else if (tickCount % 5 == 0) {
                float healing = Math.min(Math.max(0.1F, (owner.getMaxHealth() - owner.getHealth()) * 0.1F), Math.max(getHealth() / 5, 0.5F));
                owner.heal(healing);
                if (tickCount % 40 == 0 && random.nextBoolean()) owner.addEffect(new MobEffectInstance(AddonGameplay.PURE_RESISTANCE, 100));
            }
            return;
        }
        getLookControl().setLookAt(target, 90, 90);
        double distance = distanceToSqr(target);
        if (distance > 49 || distance < 9) {
            Vec3 offset = position().subtract(target.position());
            Vec3 destination = distance < 9 ? position().add(offset.normalize().scale(3)) : target.position().add(0, target.getBbHeight() * 0.7, 0);
            moveControl.setWantedPosition(destination.x, destination.y, destination.z, 1);
        }
        if (distance < 64 && hasLineOfSight(target)) {
            if (++charge >= 64) {
                MobEffectInstance corrosion = target.getEffect(AddonGameplay.ICHOR_CORROSION);
                float damage = 1 + (corrosion == null ? 0 : (corrosion.getAmplifier() + 1) * 0.4F);
                if (level().getDifficulty() == Difficulty.HARD) damage += 2;
                if (target instanceof Player player && SuperpositionHandler.isTheCursedOne(player)) damage *= 1.6F;
                if (target.hurt(damageSources().indirectMagic(this, this), damage)) {
                    int amplifier = corrosion != null && random.nextBoolean() ? corrosion.getAmplifier() + 1 : 0;
                    target.addEffect(new MobEffectInstance(AddonGameplay.ICHOR_CORROSION, 600, amplifier), this);
                }
                server.sendParticles(ParticleTypes.CRIT, target.getX(), target.getY(0.5), target.getZ(), 8, 0.2, 0.2, 0.2, 0);
                charge = 0;
            }
        } else charge = 0;
    }

    @Override public boolean hurt(DamageSource source, float amount) {
        if (source.getEntity() == getOwner()) return false;
        if (charge >= 60 && source.getEntity() != null && !level().isClientSide) {
            for (int i = 0; i < 10; i++) {
                double x = getX() + (random.nextDouble() * 2 - 1) * 1.6;
                double y = getY() + (random.nextDouble() * 2 - 1) * 0.6;
                double z = getZ() + (random.nextDouble() * 2 - 1) * 1.6;
                if (level().noCollision(this, getBoundingBox().move(x - getX(), y - getY(), z - getZ()))) {
                    teleportTo(x, y, z);
                    charge = 0;
                    return false;
                }
            }
        }
        return super.hurt(source, amount * 0.5F);
    }

    @Override protected void tickDeath() {
        if (++deathTime >= 16 && level() instanceof ServerLevel server && !isRemoved()) {
            server.sendParticles(ParticleTypes.EXPLOSION, getX(), getY(), getZ(), 1, 0, 0, 0, 0);
            if (getTarget() != null) getTarget().addEffect(new MobEffectInstance(AddonGameplay.ICHOR_CORROSION, 600, 1), this);
            discard();
        }
    }
}
