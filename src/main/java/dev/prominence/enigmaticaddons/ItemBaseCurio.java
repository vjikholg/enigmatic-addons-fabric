package dev.prominence.enigmaticaddons;

import net.minecraft.world.item.Item;

public abstract class ItemBaseCurio extends Item {
    public ItemBaseCurio() {
        super(new Item.Properties().stacksTo(1));
    }

    public ItemBaseCurio(Item.Properties properties) {
        super(properties);
    }
}
