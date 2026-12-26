package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.api.items.ICursed;
import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.helpers.ItemLoreHelper;
import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import com.google.common.collect.HashMultimap;
import com.google.common.collect.Multimap;
import dev.emi.trinkets.api.SlotAttributes;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.ChatFormatting;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;

import java.util.List;
import java.util.UUID;

public final class ForgerCrystal extends ItemBaseCurio implements ICursed, IBlessed {
    private static final UUID SLOT_UUID = UUID.fromString("4f9d6bf4-49b5-6543-8796-b0c75e53aa91");

    public ForgerCrystal() {
        super(getDefaultProperties().rarity(Rarity.EPIC).fireResistant().stacksTo(1));
    }

    @Override
    public void appendHoverText(ItemStack stack, Level worldIn, List<Component> list, TooltipFlag flagIn) {
        ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.void");
        if (Screen.hasShiftDown()) {
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.enchantersPearl1");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.void");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.forgerGem2");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.forgerGem3");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.void");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.forgerGem4");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.forgerGem5");
            if (ClientPlayerUtil.testPlayer(BlessRing::hasBlessRing)) {
                ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.forgerCrystal");
            }
        } else {
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.holdShift");
        }
        ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.void");
        ItemLoreHelper.indicateCursedOnesOnly(list);
    }

    @Override
    public Multimap<Attribute, AttributeModifier> getModifiers(ItemStack stack, SlotReference slot, LivingEntity entity, UUID uuid) {
        Multimap<Attribute, AttributeModifier> attributes = HashMultimap.create();
        if (entity instanceof Player) {
            SlotAttributes.addSlotModifier(attributes, "chest/charm", SLOT_UUID, 1.0,
                    AttributeModifier.Operation.ADDITION);
        }
        return attributes;
    }

    public List<Component> getAttributesTooltip(List<Component> tooltips, ItemStack stack) {
        tooltips.clear();
        return tooltips;
    }

    public static boolean isPresent(Player player) {
        return SuperAddonHandler.isOKOne(player) && SuperpositionHandler.hasCurio(player, EnigmaticAddons.FORGER_CRYSTAL);
    }

    @Override
    public boolean canEquip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (entity instanceof Player) {
            return super.canEquip(stack, slot, entity)
                    && !SuperpositionHandler.hasCurio(entity, EnigmaticAddons.FORGER_GEM);
        }
        return false;
    }
}
