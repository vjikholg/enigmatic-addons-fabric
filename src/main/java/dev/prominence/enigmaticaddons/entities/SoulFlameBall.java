package dev.prominence.enigmaticaddons.entities;

import com.mojang.serialization.Codec;
import dev.prominence.enigmaticaddons.EnigmaticAddons;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.entity.Targeting;
import net.minecraft.world.entity.projectile.ItemSupplier;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

import java.util.UUID;

public final class SoulFlameBall extends Projectile implements ItemSupplier {
    private static final EntityDataAccessor<Boolean> FIRED =
            SynchedEntityData.defineId(SoulFlameBall.class, EntityDataSerializers.BOOLEAN);
    private static final AttachmentType<Integer> ILLUSION_SOUL_LEVEL =
            AttachmentRegistry.createPersistent(
                    new ResourceLocation(EnigmaticAddons.MOD_ID, "illusion_soul_level"), Codec.INT);
    public static final EntityType<SoulFlameBall> TYPE =
            EntityType.Builder.<SoulFlameBall>of(SoulFlameBall::new, MobCategory.MISC)
                    .sized(0.45F, 0.45F).clientTrackingRange(12).updateInterval(1)
                    .fireImmune().build("enigmaticaddons:soul_flame_ball");

    private UUID targetId;
    private int orbitIndex;
    private int life;

    public SoulFlameBall(EntityType<? extends SoulFlameBall> type, Level level) {
        super(type, level);
        setNoGravity(true);
    }

    @Override
    protected void defineSynchedData() {
        entityData.define(FIRED, false);
    }

    public SoulFlameBall(Level level, LivingEntity owner) {
        this(TYPE, level);
        setOwner(owner);
        setPos(owner.getX(), owner.getEyeY() - 0.5, owner.getZ());
    }

    public void setOrbitIndex(int index) {
        orbitIndex = Math.max(0, index);
    }

    private boolean isFired() {
        return entityData.get(FIRED);
    }

    private void fireAt(LivingEntity target, Entity owner) {
        targetId = target.getUUID();
        entityData.set(FIRED, true);
        Vec3 launch = position().subtract(owner.position()).add(0.0, 0.32, 0.0).scale(1.5);
        setDeltaMovement(launch);
    }

    private void checkTarget(Entity owner) {
        if (tickCount < 10) return;
        for (LivingEntity candidate : level().getEntitiesOfClass(LivingEntity.class,
                getBoundingBox().inflate(16.0), entity -> entity.isAlive() && entity instanceof Targeting)) {
            if (((Targeting) candidate).getTarget() == owner) {
                fireAt(candidate, owner);
                return;
            }
        }
    }

    @Override
    public void tick() {
        super.tick();
        if (level().isClientSide) {
            if (random.nextBoolean()) level().addParticle(ParticleTypes.SOUL_FIRE_FLAME,
                    getX(), getY(), getZ(), 0, 0.01, 0);
            return;
        }

        Entity owner = getOwner();
        if (owner == null || !owner.isAlive() || ++life > 1200) {
            discard();
            return;
        }

        if (!isFired()) {
            checkTarget(owner);
            if (!isFired()) {
                if (owner.distanceToSqr(this) > 100.0) {
                    discard();
                    return;
                }
                double angle = (orbitIndex * 18.0 + owner.tickCount % 90) * Math.PI / 45.0;
                setPos(owner.getX() + Math.sin(angle), owner.getY() + owner.getBbHeight() * 0.4,
                        owner.getZ() + Math.cos(angle));
                setDeltaMovement(Vec3.ZERO);
                return;
            }
        }

        LivingEntity target = getTarget();
        if (target == null || !target.isAlive()) {
            discard();
            return;
        }
        Vec3 aim = target.position().add(0, target.getBbHeight() * 0.5, 0);
        Vec3 delta = aim.subtract(position());
        Vec3 movement = getDeltaMovement();
        if (delta.length() < 16.0) {
            movement = delta.normalize().scale(0.56).add(movement);
        } else {
            checkTarget(owner);
        }
        movement = movement.scale(0.7);
        setDeltaMovement(movement);
        setYRot((float) (Mth.atan2(-movement.x, -movement.z) * (180.0 / Math.PI)));
        setXRot((float) (Mth.atan2(movement.y, movement.horizontalDistance()) * (180.0 / Math.PI)));
        HitResult hit = ProjectileUtil.getHitResultOnMoveVector(this, this::canHitEntity);
        if (hit.getType() != HitResult.Type.MISS) {
            if (hit instanceof EntityHitResult entityHit
                    && entityHit.getEntity() instanceof LivingEntity victim
                    && owner instanceof LivingEntity livingOwner) {
                applyImpactDamage(victim, livingOwner);
            }
            discard();
            return;
        }
        move(MoverType.SELF, movement);
        if (level() instanceof ServerLevel server && tickCount % 8 == 0) {
            server.sendParticles(ParticleTypes.SOUL, getX(), getY(), getZ(), 1, 0, 0, 0, 0);
        }
    }

    private void applyImpactDamage(LivingEntity victim, LivingEntity owner) {
        if (victim == owner) return;
        int level = Math.max(0, victim.getAttachedOrElse(ILLUSION_SOUL_LEVEL, 0));
        float damage = Math.min(2.0F + level, owner.getMaxHealth() * 0.75F);
        if (damage <= 0.0F || !victim.hurt(damageSources().indirectMagic(this, owner), damage)) {
            return;
        }
        if (level < Integer.MAX_VALUE) {
            victim.setAttached(ILLUSION_SOUL_LEVEL, level + 1);
        }
    }

    private LivingEntity getTarget() {
        if (targetId == null || !(level() instanceof ServerLevel server)) return null;
        Entity entity = server.getEntity(targetId);
        return entity instanceof LivingEntity living ? living : null;
    }

    @Override
    protected boolean canHitEntity(Entity entity) {
        return !ownedBy(entity) && super.canHitEntity(entity);
    }

    @Override
    protected void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("Fired", isFired());
        if (targetId != null) tag.putUUID("Target", targetId);
        tag.putInt("OrbitIndex", orbitIndex);
        tag.putInt("Life", life);
    }

    @Override
    protected void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        targetId = tag.hasUUID("Target") ? tag.getUUID("Target") : null;
        // Older saves have no Fired key; a stored target identifies the already-launched state.
        entityData.set(FIRED, tag.contains("Fired")
                ? tag.getBoolean("Fired")
                : targetId != null);
        orbitIndex = tag.getInt("OrbitIndex");
        life = tag.getInt("Life");
    }

    @Override
    public net.minecraft.world.item.ItemStack getItem() {
        return EnigmaticAddons.SOUL_FLAME_BALL.getDefaultInstance();
    }
}
