package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import com.google.common.collect.HashMultimap;
import com.google.common.collect.Multimap;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.item.Rarity;

import java.nio.charset.StandardCharsets;
import java.util.UUID;

/** A scroll, ring or charm whose equipped bonuses are constant. */
public final class AttributeTrinket extends ItemBaseCurio {
    public record Bonus(Attribute attribute, double amount, AttributeModifier.Operation operation) {}

    private final Bonus[] bonuses;

    public AttributeTrinket(Rarity rarity, Bonus... bonuses) {
        super(getDefaultProperties().rarity(rarity));
        this.bonuses = bonuses.clone();
    }

    @Override
    public Multimap<Attribute, AttributeModifier> getModifiers(
            net.minecraft.world.item.ItemStack stack, SlotReference slot, LivingEntity entity, UUID uuid) {
        Multimap<Attribute, AttributeModifier> result = HashMultimap.create();
        for (int i = 0; i < bonuses.length; i++) {
            Bonus bonus = bonuses[i];
            UUID id = UUID.nameUUIDFromBytes((uuid + ":enigmaticaddons:" + i).getBytes(StandardCharsets.UTF_8));
            result.put(bonus.attribute(), new AttributeModifier(id, "Enigmatic Addons bonus", bonus.amount(), bonus.operation()));
        }
        return result;
    }
}
