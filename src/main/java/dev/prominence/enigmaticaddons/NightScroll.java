package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;

import java.util.UUID;

public final class NightScroll extends ItemBaseCurio implements IBetrayed {
    private static final UUID DAMAGE_ID = UUID.fromString("6f27c266-9dcd-22dc-e491-4af7b6a8ccf9");

    public NightScroll() {
        super(getDefaultProperties().rarity(Rarity.EPIC));
    }

    public static boolean active(Player player) {
        return SuperpositionHandler.isTheCursedOne(player) || BlessRing.isBlessed(player);
    }

    public static float strength(Player player) {
        if (!active(player)) return 0.4F;
        if (player.hasEffect(MobEffects.DARKNESS)) return 2.0F;
        return 0.4F + 0.1F * (16 - player.level().getLightEngine().getRawBrightness(player.blockPosition(), 8));
    }

    @Override
    public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (entity.level().isClientSide || !(entity instanceof Player player)) return;
        if (!active(player) && !player.isCreative() && !player.isSpectator()) {
            player.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 20));
        }
        AttributeInstance attack = player.getAttribute(Attributes.ATTACK_DAMAGE);
        if (attack == null) return;
        double amount = active(player) ? 0.2 * strength(player) : 0;
        AttributeModifier old = attack.getModifier(DAMAGE_ID);
        if (old != null && old.getAmount() != amount) attack.removeModifier(DAMAGE_ID);
        if (amount > 0 && attack.getModifier(DAMAGE_ID) == null) {
            attack.addTransientModifier(new AttributeModifier(DAMAGE_ID, "Dark bonus", amount, AttributeModifier.Operation.MULTIPLY_TOTAL));
        }
    }

    @Override
    public void onUnequip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        AttributeInstance attack = entity.getAttribute(Attributes.ATTACK_DAMAGE);
        if (attack != null) attack.removeModifier(DAMAGE_ID);
    }
}
