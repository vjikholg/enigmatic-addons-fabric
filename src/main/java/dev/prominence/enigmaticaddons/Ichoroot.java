package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.items.generic.ItemBaseFood;
import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.Level;

import java.util.ArrayList;
import java.util.List;

public final class Ichoroot extends ItemBaseFood {
    public Ichoroot() {
        super(getDefaultProperties().rarity(Rarity.RARE), new FoodProperties.Builder()
                .nutrition(3).saturationMod(0.9F).alwaysEat()
                .effect(new MobEffectInstance(MobEffects.ABSORPTION, 360), 0.25F).build());
    }

    @Override
    public int getUseDuration(ItemStack stack) {
        return 21;
    }

    @Override
    public void onConsumed(Level level, Player player, ItemStack stack) {
        if (level.isClientSide) {
            return;
        }
        List<MobEffect> harmful = new ArrayList<>();
        for (MobEffectInstance effect : player.getActiveEffects()) {
            if (!effect.getEffect().isBeneficial()) {
                harmful.add(effect.getEffect());
            }
        }
        if (!harmful.isEmpty()) {
            player.removeEffect(harmful.get(player.getRandom().nextInt(harmful.size())));
        }
        int ichor = SuperpositionHandler.getPersistentInteger(player, "Ichor", 0);
        SuperpositionHandler.setPersistentInteger(player, "Ichor", ichor + 200 + player.getRandom().nextInt(100));
    }
}



