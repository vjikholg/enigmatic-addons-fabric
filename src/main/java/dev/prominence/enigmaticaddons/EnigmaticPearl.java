package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.helpers.ItemNBTHelper;
import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.Level;

public final class EnigmaticPearl extends ItemBaseCurio {
    private static final String BONUS_AVA_TAG = "BonusAva";

    public EnigmaticPearl() {
        super(getDefaultProperties().fireResistant().rarity(Rarity.EPIC));
    }

    public static boolean ava(ItemStack stack) {
        float ava = ItemNBTHelper.getFloat(stack, BONUS_AVA_TAG, 0.0F);
        return stack.getDisplayName().getString().equals("[#EnigamticEssence]");
    }

    @Override
    public boolean isFoil(ItemStack stack) {
        return true;
    }

    @Override
    public void inventoryTick(ItemStack itemStack, Level level, Entity entity, int i, boolean selected) {
        if (!level.isClientSide() && entity instanceof LivingEntity living && ava(itemStack)) {
            living.addEffect(new MobEffectInstance(AddonGameplay.PURE_RESISTANCE, 50, 3, true, false));
        }
    }
}
