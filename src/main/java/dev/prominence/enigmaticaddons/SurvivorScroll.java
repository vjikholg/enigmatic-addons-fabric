package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import com.aizistral.enigmaticlegacy.registries.EnigmaticAttributes;
import com.google.common.collect.ImmutableMultimap;
import com.google.common.collect.Multimap;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.ChatFormatting;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import net.minecraft.util.Mth;

import java.util.List;
import java.util.UUID;

public final class SurvivorScroll extends ItemBaseCurio {
    private static final UUID DAMAGE_ID = UUID.fromString("19e65114-dad2-4f59-8c7a-574d58204e33");
    private static final UUID TOUGHNESS_ID = UUID.fromString("81a95269-3288-44aa-a639-fc190809d566");
    private static final AttributeModifier DAMAGE = new AttributeModifier(DAMAGE_ID, "Survivor bonus", 1, AttributeModifier.Operation.ADDITION);
    private static final AttributeModifier TOUGHNESS = new AttributeModifier(TOUGHNESS_ID, "Survivor bonus", 1, AttributeModifier.Operation.ADDITION);

    public SurvivorScroll() {
        super(getDefaultProperties());
    }

    @Override
    public Multimap<Attribute, AttributeModifier> getModifiers(
            ItemStack stack, SlotReference slot, LivingEntity entity, UUID uuid) {
        Attribute reach = EnigmaticAttributes.BLOCK_REACH;
        if (reach == null) {
            return ImmutableMultimap.of();
        }
        return ImmutableMultimap.of(reach, new AttributeModifier(
                uuid, "Survivor block reach", 1.2, AttributeModifier.Operation.ADDITION));
    }

    @Override
    public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (entity.level().isClientSide) {
            return;
        }
        boolean lowHealth = entity.getHealth() < entity.getMaxHealth() * 0.4F;
        updateModifier(entity, Attributes.ATTACK_DAMAGE, DAMAGE, lowHealth);
        updateModifier(entity, Attributes.ARMOR_TOUGHNESS, TOUGHNESS, lowHealth);
        if (entity.tickCount % 20 == 0) {
            int brightness = brightness(entity.level(), entity.blockPosition());
            if (brightness > 12) {
                entity.heal((brightness - 12) * 0.5F);
            }
        }
    }

    @Override
    public void onUnequip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (!entity.level().isClientSide) {
            updateModifier(entity, Attributes.ATTACK_DAMAGE, DAMAGE, false);
            updateModifier(entity, Attributes.ARMOR_TOUGHNESS, TOUGHNESS, false);
        }
    }

    private static void updateModifier(LivingEntity entity, Attribute attribute, AttributeModifier modifier, boolean active) {
        AttributeInstance instance = entity.getAttribute(attribute);
        if (instance == null) {
            return;
        }
        if (active && !instance.hasModifier(modifier)) {
            instance.addTransientModifier(modifier);
        } else if (!active && instance.hasModifier(modifier)) {
            instance.removeModifier(modifier);
        }
    }

    private static int brightness(Level level, net.minecraft.core.BlockPos pos) {
        float time = level.getTimeOfDay(0.0F);
        int sky = level.getLightEngine().getRawBrightness(pos, 0);
        int block = level.getLightEngine().getRawBrightness(pos, 15);
        if (level.dimensionType().hasSkyLight() && (time < 0.25F || time > 0.75F)) {
            double modifier = Math.abs(time - 0.5) * 2 - (level.isRainingAt(pos) ? 0.2 : 0);
            if (block < sky) {
                sky = Mth.floor(sky * Math.sqrt(modifier));
            }
            return Math.max(block, sky);
        }
        return block;
    }

    @Override
    public void appendHoverText(ItemStack stack, Level level, List<Component> lines, TooltipFlag flag) {
        lines.add(Component.translatable("tooltip.enigmaticaddons.survivor_scroll").withStyle(ChatFormatting.DARK_PURPLE));
        if (Screen.hasShiftDown()) {
            lines.add(Component.translatable("tooltip.enigmaticaddons.survivor_scroll_low").withStyle(ChatFormatting.DARK_PURPLE));
        } else {
            lines.add(Component.translatable("tooltip.enigmaticaddons.hold_shift").withStyle(ChatFormatting.GRAY));
        }
    }
}

