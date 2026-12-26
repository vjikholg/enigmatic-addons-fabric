package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.api.items.ICursed;
import com.aizistral.enigmaticlegacy.helpers.ItemLoreHelper;
import com.aizistral.enigmaticlegacy.items.generic.ItemBase;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;

import java.util.List;

public final class FalseJustice extends ItemBase implements ICursed {
    public FalseJustice() {
        super(getDefaultProperties().stacksTo(1).rarity(Rarity.EPIC));
    }

    @Override
    public void appendHoverText(ItemStack stack, Level level, List<Component> list, TooltipFlag flag) {
        if (Screen.hasShiftDown()) {
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.falseJustice1");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.falseJustice2");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.falseJustice3");
        } else {
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.hold_shift");
        }
        ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.void");
        ItemLoreHelper.indicateCursedOnesOnly(list);
    }

    @Override
    public boolean isFoil(ItemStack stack) {
        return true;
    }
}
