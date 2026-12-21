package dev.prominence.enigmaticaddons.mixin;

import dev.prominence.enigmaticaddons.CurseBoost;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.NeutralMob;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.ai.goal.GoalSelector;
import dev.prominence.enigmaticaddons.AvoidWorthyGoal;
import dev.prominence.enigmaticaddons.CurseGoalAccess;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(Mob.class)
public abstract class MobMixin implements CurseGoalAccess {
    @Shadow @Final protected GoalSelector goalSelector;

    @Override public GoalSelector addons$getGoalSelector() { return goalSelector; }

    @Inject(method = "finalizeSpawn", at = @At("HEAD"))
    private void addons$spawnReason(ServerLevelAccessor level, DifficultyInstance difficulty, MobSpawnType reason,
                                    SpawnGroupData data, CompoundTag tag, CallbackInfoReturnable<SpawnGroupData> result) {
        if (reason == MobSpawnType.NATURAL) ((Mob) (Object) this).addTag("enigmaticaddons_natural_spawn");
    }

    @Inject(method = "<init>", at = @At("RETURN"))
    private void addons$goals(CallbackInfo ci) {
        if ((Object) this instanceof Animal animal && !((Object) this instanceof NeutralMob)) {
            goalSelector.addGoal(5, new AvoidWorthyGoal(animal));
        }
    }

    @Inject(method = "setTarget", at = @At("HEAD"))
    private void addons$target(LivingEntity target, CallbackInfo ci) {
        if (target instanceof Player player) CurseBoost.onEncounter((Mob) (Object) this, player);
    }
}
