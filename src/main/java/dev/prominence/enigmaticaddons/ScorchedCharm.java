package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;

public final class ScorchedCharm extends ItemBaseCurio {
    public ScorchedCharm() {
        super(getDefaultProperties().rarity(Rarity.RARE));
    }

    @Override
    public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (entity.level().isClientSide) return;
        if (entity.isOnFire()) entity.clearFire();
        if (entity.isInLava() && entity.tickCount % 20 == 0) entity.heal(2.0F);
    }
}
