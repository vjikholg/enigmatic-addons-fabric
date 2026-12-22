package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import com.google.common.collect.ImmutableMultimap;
import com.google.common.collect.Multimap;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;

import java.util.UUID;

public final class HunterScroll extends ItemBaseCurio {
    public HunterScroll() {
        super(getDefaultProperties());
    }

    public static float countBonus(ItemStack stack) {
        return stack.hasTag() ? stack.getTag().getInt("HunterCount") / 100.0F : 0;
    }

    public static int speciesBonus(ItemStack stack) {
        if (!stack.hasTag()) return 0;
        return (int) Math.floor(0.5 + Math.pow(stack.getTag().getList("HunterList", 10).size(), 0.7));
    }

    public static void recordKill(ItemStack stack, LivingEntity victim) {
        CompoundTag tag = stack.getOrCreateTag();
        tag.putInt("HunterCount", Math.min(200, tag.getInt("HunterCount") + 1));
        ListTag list = tag.getList("HunterList", 10);
        CompoundTag species = new CompoundTag();
        species.putString("id", victim.getType().getDescriptionId());
        if (!list.contains(species)) list.add(species);
        tag.put("HunterList", list);
    }

    @Override
    public Multimap<Attribute, AttributeModifier> getModifiers(ItemStack stack, SlotReference slot, LivingEntity entity, UUID uuid) {
        return ImmutableMultimap.of(Attributes.ATTACK_DAMAGE,
                new AttributeModifier(uuid, "Hunter bonus", 0.5, AttributeModifier.Operation.ADDITION));
    }
}
