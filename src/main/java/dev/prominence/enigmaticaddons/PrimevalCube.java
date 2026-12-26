package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.helpers.ItemLoreHelper;
import com.aizistral.enigmaticlegacy.items.generic.ItemBase;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;

import java.util.List;

public final class PrimevalCube extends ItemBase {

    public PrimevalCube() {
        // Verified against upstream src/main/java/auviotre/enigmatic/addon/contents/items/PrimevalCube.java:16-18.
        // Upstream has no durability setting; no Fabric-specific property differences are needed.
        super(getDefaultProperties().stacksTo(1).rarity(Rarity.EPIC).fireResistant());
    }

    @Override
    public void appendHoverText(ItemStack stack, Level level, List<Component> lines, TooltipFlag flag) {
        ItemLoreHelper.addLocalizedString(lines, "tooltip.enigmaticaddons.primevalCube");
    }

}
