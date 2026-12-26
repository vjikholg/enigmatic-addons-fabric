package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import com.google.common.collect.HashMultimap;
import com.google.common.collect.Multimap;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;

import java.util.UUID;

public final class HellBladeCharm extends ItemBaseCurio {
    private static final UUID ARMOR_ID = UUID.fromString("E7EC5AC7-8D8C-9D83-A87C-1830B55951FA");
    private static final UUID TOUGHNESS_ID = UUID.fromString("03153759-3B92-E47E-EFED-DD4F2ECA6B47");

    public HellBladeCharm() {
        // The item is its own crafting remainder, mirroring upstream craftRemainder(HELL_BLADE_CHARM).
        super(getDefaultProperties().rarity(Rarity.EPIC).fireResistant());
    }

    @Override
    public Multimap<Attribute, AttributeModifier> getModifiers(ItemStack stack, SlotReference slot, LivingEntity entity, UUID uuid) {
        Multimap<Attribute, AttributeModifier> attributes = HashMultimap.create();
        double armorModifier = 1.0;
        attributes.put(Attributes.ARMOR, new AttributeModifier(ARMOR_ID, "Hell Bonus", -armorModifier,
                AttributeModifier.Operation.MULTIPLY_TOTAL));
        attributes.put(Attributes.ARMOR_TOUGHNESS, new AttributeModifier(TOUGHNESS_ID, "Hell Bonus", -armorModifier,
                AttributeModifier.Operation.MULTIPLY_TOTAL));
        return attributes;
    }

    @Override
    public void onEquip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (entity instanceof Player player && !player.isCreative() && !player.isSpectator()) {
            int multiplier = com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler.isTheCursedOne(player) ? 2 : 1;
            player.getCooldowns().addCooldown(this, 1200 * multiplier);
        }
    }

    @Override
    public boolean canUnequip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (entity instanceof Player player && !player.isCreative() && !player.isSpectator()) {
            return !player.getCooldowns().isOnCooldown(this);
        }
        return super.canUnequip(stack, slot, entity);
    }
}
