package dev.prominence.enigmaticaddons;

import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Spider;
import net.minecraft.world.entity.projectile.Snowball;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.EntityHitResult;

public final class CobwebBall extends Snowball {
    public static final EntityType<CobwebBall> TYPE = EntityType.Builder.<CobwebBall>of(CobwebBall::new, MobCategory.MISC)
            .sized(0.25F, 0.25F).clientTrackingRange(4).updateInterval(10).build("enigmaticaddons:cobweb_ball");

    public CobwebBall(EntityType<? extends Snowball> type, Level level) { super(type, level); }

    public static void register() {
        Registry.register(BuiltInRegistries.ENTITY_TYPE, new ResourceLocation(EnigmaticAddons.MOD_ID, "cobweb_ball"), TYPE);
    }

    @Override protected Item getDefaultItem() { return Items.COBWEB; }

    @Override protected void onHitEntity(EntityHitResult hit) {
        if (!level().isClientSide && getOwner() instanceof Spider spider && hit.getEntity() == spider.getTarget()
                && hit.getEntity() instanceof LivingEntity target && target.hurt(damageSources().mobProjectile(this, spider), 0.1F)) {
            var pos = target.blockPosition();
            if (random.nextInt(5) <= level().getDifficulty().getId() && level().getBlockState(pos).isAir()
                    && level().getGameRules().getBoolean(net.minecraft.world.level.GameRules.RULE_MOBGRIEFING))
                level().setBlock(pos, Blocks.COBWEB.defaultBlockState(), 3);
            else target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 75, 3), spider);
        }
    }
}
