package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.api.items.ICursed;
import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import com.google.common.collect.HashMultimap;
import com.google.common.collect.Multimap;
import dev.emi.trinkets.api.SlotReference;
import dev.emi.trinkets.api.TrinketsApi;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;

import java.util.UUID;

public final class EarthPromise extends ItemBaseCurio implements ICursed, IBlessed {
    public static final int COOLDOWN = 1000;
    public static final double ARMOR_BONUS = 5.0;
    public static final double TOUGHNESS_BONUS = 2.0;

    public EarthPromise() {
        super(getDefaultProperties().rarity(Rarity.EPIC));
    }

    @Override
    public Multimap<Attribute, AttributeModifier> getModifiers(ItemStack stack, SlotReference slot, LivingEntity entity, UUID uuid) {
        Multimap<Attribute, AttributeModifier> attributes = HashMultimap.create();
        attributes.put(Attributes.ARMOR, new AttributeModifier(
                UUID.fromString("5b353dce-5f84-c0e8-fa7b-4821a77c3d82"), "Armor bonus", 5.0,
                AttributeModifier.Operation.ADDITION));
        attributes.put(Attributes.ARMOR_TOUGHNESS, new AttributeModifier(
                UUID.fromString("4647d482-8f82-f4c8-5d72-e50a2989fc75"), "Toughness bonus", 2.0,
                AttributeModifier.Operation.ADDITION));
        return attributes;
    }

    @Override
    public boolean canEquip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        return entity instanceof Player player && SuperAddonHandler.isOKOne(player)
                && super.canEquip(stack, slot, entity);
    }

    public static float miningBonus() {
        return 0.2F;
    }

    public static int fortuneBonus(Player player) {
        return 2 + (SuperpositionHandler.hasCurio(player,
                com.aizistral.enigmaticlegacy.registries.EnigmaticItems.MINING_CHARM) ? 1 : 0);
    }
}
