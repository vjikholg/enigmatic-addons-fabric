package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.items.generic.ItemBase;
import net.minecraft.world.item.Rarity;

public final class SoulFlameBall extends ItemBase {
    public SoulFlameBall() {
        super(getDefaultProperties().rarity(Rarity.UNCOMMON));
    }
}