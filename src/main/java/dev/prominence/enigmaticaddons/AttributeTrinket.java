package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.config.OmniconfigHandler;
import com.aizistral.enigmaticlegacy.fabric.TrinketsCompat;
import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import com.aizistral.enigmaticlegacy.registries.EnigmaticItems;
import com.google.common.collect.HashMultimap;
import com.google.common.collect.Multimap;
import dev.emi.trinkets.api.SlotAttributes;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;

import java.nio.charset.StandardCharsets;
import java.util.UUID;

/** A scroll, ring or charm whose equipped bonuses are constant. */
public final class AttributeTrinket extends ItemBaseCurio {
    public record Bonus(Attribute attribute, double amount, AttributeModifier.Operation operation) {}

    private static final ResourceLocation ARTIFICIAL_FLOWER = new ResourceLocation(EnigmaticAddons.MOD_ID, "artificial_flower");
    private final Bonus[] bonuses;
    private boolean fireResistant;

    public AttributeTrinket(Rarity rarity, Bonus... bonuses) {
        super(getDefaultProperties().rarity(rarity));
        this.bonuses = bonuses.clone();
    }

    public AttributeTrinket fireResistant() {
        this.fireResistant = true;
        return this;
    }

    @Override
    public boolean isFireResistant() {
        return this.fireResistant;
    }

    @Override
    public Multimap<Attribute, AttributeModifier> getModifiers(
            net.minecraft.world.item.ItemStack stack, SlotReference slot, LivingEntity entity, UUID uuid) {
        Multimap<Attribute, AttributeModifier> result = HashMultimap.create();
        for (int i = 0; i < bonuses.length; i++) {
            Bonus bonus = bonuses[i];
            UUID id = UUID.nameUUIDFromBytes((uuid + ":enigmaticaddons:" + i).getBytes(StandardCharsets.UTF_8));
            if (bonus.attribute() == Attributes.LUCK && this == EnigmaticAddons.QUARTZ_RING
                    && entity instanceof Player player && hasArtificialFlower(player)) {
                bonus = new Bonus(bonus.attribute(), bonus.amount() * 2.0, bonus.operation());
            }
            result.put(bonus.attribute(), new AttributeModifier(id, "Enigmatic Addons bonus", bonus.amount(), bonus.operation()));
        }
        if (this == EnigmaticAddons.ADVENTURE_CHARM && entity instanceof Player player) {
            SlotAttributes.addSlotModifier(result, "chest/charm",
                    UUID.fromString("4f9d6bf4-49b5-47ed-8796-b0c75e53aa91"), 1.0, AttributeModifier.Operation.ADDITION);
        }
        if (this == EnigmaticAddons.DESPAIR_INSIGNIA && entity instanceof Player player) {
            SlotAttributes.addSlotModifier(result, "chest/charm",
                    UUID.fromString("c1fb4eb8-b251-40be-9f5a-8f9fbe337905"), 1.0, AttributeModifier.Operation.ADDITION);
        }
        return result;
    }

    private static boolean hasArtificialFlower(Player player) {
        return BuiltInRegistries.ITEM.getOptional(ARTIFICIAL_FLOWER)
                .map(item -> SuperpositionHandler.hasCurio(player, item))
                .orElse(false);
    }

    @Override
    public final boolean canEquip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (!(entity instanceof Player player)) return false;
        if (this == EnigmaticAddons.ADVENTURE_CHARM) {
            return !SuperpositionHandler.hasCurio(player, EnigmaticAddons.DESPAIR_INSIGNIA);
        }
        if (this == EnigmaticAddons.DESPAIR_INSIGNIA) {
            return !SuperpositionHandler.hasCurio(player, EnigmaticAddons.ADVENTURE_CHARM);
        }
        return super.canEquip(stack, slot, entity);
    }

    @Override
    public final boolean canEquipFromUse(ItemStack stack, LivingEntity entity) {
        return this != EnigmaticAddons.DESPAIR_INSIGNIA;
    }

    @Override
    public final void onEquip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (!(entity instanceof Player player)) return;
        if (this == EnigmaticAddons.ADVENTURE_CHARM) {
            if (EnigmaticItems.SOUL_CRYSTAL.getLostCrystals(player) == OmniconfigHandler.maxSoulCrystalLoss.getValue()
                    || player.level().getLevelData().isHardcore()) {
                TrinketsCompat.getEquipped(player, equipped -> equipped.is(EnigmaticAddons.ADVENTURE_CHARM))
                        .forEach(pair -> {
                            SlotReference ref = pair.getA();
                            ref.inventory().setItem(ref.index(), new ItemStack(EnigmaticAddons.DESPAIR_INSIGNIA));
                        });
            }
        } else if (this == EnigmaticAddons.DESPAIR_INSIGNIA) {
            int multiplier = SuperpositionHandler.isTheCursedOne(player) ? 2 : 1;
            player.getCooldowns().addCooldown(this, 600 * multiplier);
        }
    }

    @Override
    public final boolean canUnequip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (this == EnigmaticAddons.DESPAIR_INSIGNIA && entity instanceof Player player) {
            return !player.getCooldowns().isOnCooldown(this);
        }
        return super.canUnequip(stack, slot, entity);
    }
}
