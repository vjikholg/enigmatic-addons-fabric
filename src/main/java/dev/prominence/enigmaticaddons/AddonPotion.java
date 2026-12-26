package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.items.generic.ItemBasePotion;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.player.Player;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.Level;

import java.util.ArrayList;

public final class AddonPotion extends ItemBasePotion {
    public enum Kind { BLESS, ASTRAL }

    private final Kind kind;
    private static final String COSMIC_COOLDOWN = "CosmicPotion";

    public AddonPotion(Kind kind) {
        super(getDefaultProperties().stacksTo(1).rarity(Rarity.EPIC));
        this.kind = kind;
    }

    @Override
    public boolean canDrink(Level level, Player player, ItemStack stack) {
        return kind != Kind.BLESS || BlessRing.isBlessed(player) || SuperpositionHandler.isTheCursedOne(player);
    }

    @Override
    public void onConsumed(Level level, Player player, ItemStack stack) {
        if (level.isClientSide) return;
        if (kind == Kind.BLESS) {
            int removed = 0;
            for (MobEffectInstance effect : new ArrayList<>(player.getActiveEffects())) {
                if (effect.getEffect().getCategory() == MobEffectCategory.HARMFUL
                        && player.removeEffect(effect.getEffect())) removed++;
            }
            int duration = BlessRing.isBlessed(player) ? 1800 + 480 * removed : 1200 + 300 * removed;
            player.addEffect(new MobEffectInstance(AddonGameplay.PURE_RESISTANCE, duration, 1));
        } else {
            int cooldown = SuperpositionHandler.getPersistentInteger(player, COSMIC_COOLDOWN, 0);
            if (cooldown <= 0) {
                if (player.getActiveEffects().isEmpty()) return;
                SuperpositionHandler.setPersistentInteger(player, COSMIC_COOLDOWN, 2400);
                for (MobEffectInstance effect : new ArrayList<>(player.getActiveEffects())) {
                    if (effect.getDuration() > 0) {
                        MobEffectInstance extended = new MobEffectInstance(effect.getEffect(),
                                (int) (effect.getDuration() * 1.6), effect.getAmplifier(),
                                effect.isAmbient(), effect.isVisible(), effect.showIcon());
                        player.removeEffect(effect.getEffect());
                        player.addEffect(extended);
                    }
                }
            } else {
                SuperpositionHandler.removePersistentTag(player, COSMIC_COOLDOWN);
                player.removeAllEffects();
                player.addEffect(new MobEffectInstance(MobEffects.CONFUSION, 600));
            }
        }
    }

    static int tickCosmicCooldown(ServerPlayer player) {
        int remaining = SuperpositionHandler.getPersistentInteger(player, COSMIC_COOLDOWN, 0);
        if (remaining <= 0) return 0;
        remaining--;
        if (remaining == 0) SuperpositionHandler.removePersistentTag(player, COSMIC_COOLDOWN);
        else SuperpositionHandler.setPersistentInteger(player, COSMIC_COOLDOWN, remaining);
        return remaining;
    }
}
