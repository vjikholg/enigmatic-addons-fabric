package dev.prominence.enigmaticaddons;

import net.minecraft.tags.ItemTags;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.*;
import net.minecraft.world.entity.monster.*;
import net.minecraft.world.entity.projectile.SmallFireball;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;

public final class CurseGoals {
    private CurseGoals() {}

    public static void install(Mob mob) {
        var selector = ((CurseGoalAccess) mob).addons$getGoalSelector();
        if (selector.getAvailableGoals().stream().anyMatch(w -> w.getGoal() instanceof Leap || w.getGoal() instanceof SpiderWeb
                || w.getGoal() instanceof SkeletonStrike || w.getGoal() instanceof GhastVolley)) return;
        int melee = selector.getAvailableGoals().stream()
                .filter(w -> w.getGoal() instanceof MeleeAttackGoal || w.getGoal() instanceof RangedBowAttackGoal<?>
                        || w.getGoal() instanceof RangedCrossbowAttackGoal<?>)
                .mapToInt(WrappedGoal::getPriority).min().orElse(-1);
        if (mob instanceof Spider spider && melee >= 0) selector.addGoal(melee, new SpiderWeb(spider));
        if ((mob instanceof AbstractIllager || mob instanceof Zombie) && melee > 0)
            selector.addGoal(melee - 1, new Leap((PathfinderMob) mob, mob instanceof Zombie ? 0.36 : 0.5));
        if (mob instanceof AbstractSkeleton skeleton && melee > 0) selector.addGoal(melee - 1, new SkeletonStrike(skeleton));
        if (mob instanceof Ghast ghast) selector.addGoal(7, new GhastVolley(ghast));
    }

    private static final class Leap extends MeleeAttackGoal {
        private final double jump;
        private int cooldown;

        Leap(PathfinderMob mob, double jump) { super(mob, 1, false); this.jump = jump; }
        @Override public boolean canUse() {
            return CurseBoost.isBoosted(mob) && mob.isHolding(stack -> stack.is(ItemTags.AXES)) && super.canUse();
        }
        @Override public boolean canContinueToUse() { return CurseBoost.isBoosted(mob) && super.canContinueToUse(); }
        @Override public void start() { super.start(); cooldown = 20; }
        @Override public void tick() {
            super.tick();
            if (mob.isPassenger() || !mob.onGround()) return;
            if (cooldown > 0) cooldown--;
            LivingEntity target = mob.getTarget();
            if (target == null || cooldown > 0 || getTicksUntilNextAttack() > 3 || mob.getRandom().nextInt(2) != 0) return;
            double distance = mob.distanceToSqr(target);
            if (distance < 2.25 || distance > 16) return;
            Vec3 horizontal = new Vec3(target.getX() - mob.getX(), 0, target.getZ() - mob.getZ()).normalize().scale(0.4)
                    .add(mob.getDeltaMovement().scale(0.2));
            mob.setDeltaMovement(horizontal.x, jump, horizontal.z);
            cooldown = 20;
        }
    }

    private static final class SkeletonStrike extends Goal {
        private final AbstractSkeleton mob;
        SkeletonStrike(AbstractSkeleton mob) { this.mob = mob; }
        @Override public boolean canUse() {
            LivingEntity target = mob.getTarget();
            return CurseBoost.isBoosted(mob) && target != null && mob.distanceToSqr(target) <= 1.4
                    && mob.getRandom().nextInt(3) == 0;
        }
        @Override public void start() {
            LivingEntity target = mob.getTarget();
            if (target == null || mob.distanceToSqr(target) > mob.getBbWidth() * 3 + target.getBbWidth()) return;
            mob.swing(InteractionHand.MAIN_HAND);
            mob.doHurtTarget(target);
            float angle = mob.getYRot() * 0.017453292F;
            target.knockback(mob.getAttributeValue(Attributes.ATTACK_KNOCKBACK) + 0.5, Mth.sin(angle), -Mth.cos(angle));
        }
    }

    private static final class SpiderWeb extends Goal {
        private final Spider spider;
        private int delay, seen;
        private boolean ammo = true;
        SpiderWeb(Spider spider) { this.spider = spider; setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK)); }
        @Override public boolean canUse() {
            return ammo && CurseBoost.isBoosted(spider) && spider.getTarget() != null && spider.getTarget().isAlive();
        }
        @Override public void stop() { seen = 0; delay = 0; }
        @Override public boolean requiresUpdateEveryTick() { return true; }
        @Override public void tick() {
            LivingEntity target = spider.getTarget();
            if (target == null) return;
            boolean sight = spider.hasLineOfSight(target);
            seen = sight ? seen + 1 : 0;
            double distance = spider.distanceToSqr(target);
            if (distance <= 64 && seen >= 5) spider.getNavigation().stop();
            else spider.getNavigation().moveTo(target, 0.5);
            spider.getLookControl().setLookAt(target, 30, 30);
            if (delay > 0) delay--;
            if (delay == 0 && sight && distance <= 64) {
                int difficulty = spider.level().getDifficulty().getId();
                if (difficulty > 0) {
                    CobwebBall ball = new CobwebBall(CobwebBall.TYPE, spider.level());
                    ball.setOwner(spider);
                    ball.setPos(spider.getX(), spider.getEyeY() - 0.1, spider.getZ());
                    double x = target.getX() - ball.getX(), z = target.getZ() - ball.getZ();
                    ball.shoot(x, target.getY(0.333) - ball.getY() + Math.sqrt(x*x + z*z) * 0.2, z, 1.2F, 14 - difficulty * 3);
                    spider.level().addFreshEntity(ball);
                    if (spider.getRandom().nextInt(difficulty) == 0) ammo = false;
                } else ammo = false;
                delay = 30;
            }
        }
    }

    private static final class GhastVolley extends Goal {
        private final Ghast ghast;
        private int charge;
        GhastVolley(Ghast ghast) { this.ghast = ghast; }
        @Override public boolean canUse() { return CurseBoost.isBoosted(ghast) && ghast.getTarget() != null; }
        @Override public void start() { charge = 0; }
        @Override public void stop() { ghast.setCharging(false); }
        @Override public boolean requiresUpdateEveryTick() { return true; }
        @Override public void tick() {
            LivingEntity target = ghast.getTarget();
            if (target == null) return;
            if (ghast.distanceToSqr(target) < 4096 && ghast.hasLineOfSight(target)) {
                if (++charge == 20) {
                    int difficulty = ghast.level().getDifficulty().getId();
                    if (difficulty > 0) {
                        int count = difficulty + ghast.getRandom().nextInt(difficulty) - ghast.getRandom().nextInt(difficulty) / 2;
                        Vec3 view = ghast.getViewVector(1);
                        double x = target.getX() - ghast.getX() - view.x * 4, y = target.getY(0.5) - ghast.getY(0.5) - 0.5,
                                z = target.getZ() - ghast.getZ() - view.z * 4;
                        for (int i = 0; i < count; i++) {
                            SmallFireball ball = new SmallFireball(ghast.level(), ghast, x + ghast.getRandom().nextGaussian() * 0.5,
                                    y + ghast.getRandom().nextGaussian() * 0.5, z + ghast.getRandom().nextGaussian() * 0.5);
                            ball.setPos(ghast.getX() + view.x * 5, ghast.getY(0.5) + 0.5, ghast.getZ() + view.z * 5);
                            ghast.level().addFreshEntity(ball);
                        }
                    }
                    charge = -40;
                }
            } else if (charge > 0) charge--;
            ghast.setCharging(charge > 10);
        }
    }
}
