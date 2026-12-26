package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.helpers.ItemLoreHelper;
import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import com.google.common.collect.HashMultimap;
import com.google.common.collect.Multimap;
import dev.emi.trinkets.api.SlotAttributes;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

public final class ForgerGem extends ItemBaseCurio {
    public static final List<ResourceLocation> blackList = new ArrayList<>();
    private static final String[] defaultBlackList = new String[]{
            "enigmaticaddons:totem_of_malice",
            "twilightforest:glass_sword"
    };
    public static final int unbreakableRepairCost = 10;
    private static final UUID SLOT_UUID = UUID.fromString("4f9d6bf4-49b5-6543-8796-b0c75e53aa91");

    public ForgerGem() {
        super(getDefaultProperties().rarity(Rarity.EPIC).fireResistant().stacksTo(1));
        for (String entry : defaultBlackList) blackList.add(new ResourceLocation(entry));
    }

    @Override
    public void appendHoverText(ItemStack stack, Level worldIn, List<Component> list, TooltipFlag flagIn) {
        ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.void");
        if (Screen.hasShiftDown()) {
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.enchantersPearl1");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.void");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.forgerGem2");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.forgerGem3");
        } else {
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.holdShift");
        }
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

    @Override
    public boolean canEquip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (entity instanceof Player) {
            return super.canEquip(stack, slot, entity)
                    && !SuperpositionHandler.hasCurio(entity, EnigmaticAddons.FORGER_CRYSTAL);
        }
        return false;
    }

    public static float setBreakChance(float breakChance, Player player) {
        if (SuperpositionHandler.hasCurio(player, EnigmaticAddons.FORGER_CRYSTAL)) return breakChance / 6.0F;
        return breakChance;
    }
}
