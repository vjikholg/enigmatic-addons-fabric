package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import net.minecraft.world.entity.ai.goal.AvoidEntityGoal;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.player.Player;

public final class AvoidWorthyGoal extends AvoidEntityGoal<Player> {
    private final Animal animal;

    public AvoidWorthyGoal(Animal animal) {
        super(animal, Player.class, 6.0F, 1.25, 1.25,
                candidate -> candidate instanceof Player player && animal.getLoveCause() == null
                        && animal.getTarget() != player && SuperpositionHandler.isTheWorthyOne(player));
        this.animal = animal;
    }

    @Override public boolean canUse() { return CurseBoost.isBoosted(animal) && super.canUse(); }
}
