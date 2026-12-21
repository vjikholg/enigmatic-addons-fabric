package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;

public final class BrokenRing extends ItemBaseCurio {
    public BrokenRing() {
        super(getDefaultProperties().rarity(Rarity.RARE).fireResistant());
    }

    @Override
    public boolean canEquip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        return entity instanceof Player player && !BlessRing.isBlessed(player) && super.canEquip(stack, slot, entity);
    }

    @Override
    public boolean canUnequip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        return entity instanceof Player player && SuperpositionHandler.canUnequipBoundRelics(player)
                && super.canUnequip(stack, slot, entity);
    }
}
