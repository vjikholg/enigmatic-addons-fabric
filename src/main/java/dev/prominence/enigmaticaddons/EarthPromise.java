package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import dev.emi.trinkets.api.SlotReference;
import com.aizistral.enigmaticlegacy.fabric.TrinketsCompat;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;

import java.util.UUID;

public final class EarthPromise extends ItemBaseCurio {
    private static final UUID ARMOR_ID = UUID.fromString("29168eeb-7059-4b3b-b566-8083c55ad6c0");
    private static final UUID TOUGHNESS_ID = UUID.fromString("a1fb6a26-13b5-4f39-b9f7-f147d94233f2");

    public EarthPromise() {
        super(getDefaultProperties().rarity(Rarity.EPIC).fireResistant());
    }

    @Override
    public boolean canEquip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        return entity instanceof Player player && super.canEquip(stack, slot, entity);
    }

    @Override
    public boolean canUnequip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        return entity instanceof Player player && super.canUnequip(stack, slot, entity);
    }

    @Override
    public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (entity.level().isClientSide) return;
        setModifier(entity.getAttribute(Attributes.ARMOR),
                new AttributeModifier(ARMOR_ID, "Earth Promise armor", 5.0,
                        AttributeModifier.Operation.ADDITION));
        setModifier(entity.getAttribute(Attributes.ARMOR_TOUGHNESS),
                new AttributeModifier(TOUGHNESS_ID, "Earth Promise toughness", 2.0,
                        AttributeModifier.Operation.ADDITION));
    }

    @Override
    public void onUnequip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        removeModifier(entity.getAttribute(Attributes.ARMOR), ARMOR_ID);
        removeModifier(entity.getAttribute(Attributes.ARMOR_TOUGHNESS), TOUGHNESS_ID);
    }

    public static float miningBonus() {
        return 0.2F;
    }

    private static void setModifier(AttributeInstance attribute, AttributeModifier modifier) {
        if (attribute == null) return;
        if (attribute.getModifier(modifier.getId()) == null) attribute.addTransientModifier(modifier);
    }

    private static void removeModifier(AttributeInstance attribute, UUID id) {
        if (attribute != null) attribute.removeModifier(id);
    }
}
