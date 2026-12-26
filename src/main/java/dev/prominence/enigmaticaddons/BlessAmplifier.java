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

public final class BlessAmplifier extends ItemBase implements ICursed, IBlessed {
    public BlessAmplifier() {
        super(getDefaultProperties().stacksTo(1).rarity(Rarity.EPIC));
    }

    @Override
    public void appendHoverText(ItemStack stack, Level level, List<Component> lines, TooltipFlag flag) {
        if (Screen.hasShiftDown()) {
            ItemLoreHelper.addLocalizedString(lines, "tooltip.enigmaticaddons.blessAmplifier1");
            ItemLoreHelper.addLocalizedString(lines, "tooltip.enigmaticaddons.blessAmplifier2");
            ItemLoreHelper.addLocalizedString(lines, "tooltip.enigmaticaddons.blessAmplifier3");
        } else {
            ItemLoreHelper.addLocalizedString(lines, "tooltip.enigmaticaddons.hold_shift");
        }
        ItemLoreHelper.addLocalizedString(lines, "tooltip.enigmaticlegacy.void");
        ItemLoreHelper.indicateCursedOnesOnly(lines);
    }
}
