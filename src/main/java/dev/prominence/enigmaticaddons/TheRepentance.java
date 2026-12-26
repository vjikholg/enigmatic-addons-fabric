package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.items.generic.ItemBase;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.Level;

public final class TheRepentance extends ItemBase {
    public TheRepentance() {
        super(getDefaultProperties().stacksTo(1).rarity(Rarity.EPIC).fireResistant());
    }

    @Override
    public void inventoryTick(ItemStack stack, Level level, Entity entity, int slot, boolean selected) {
        stack.shrink(1);
    }
}
