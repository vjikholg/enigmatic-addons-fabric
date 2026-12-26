package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.api.items.ICursed;
import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.helpers.ItemLoreHelper;
import com.aizistral.enigmaticlegacy.items.BerserkEmblem;
import com.aizistral.enigmaticlegacy.items.generic.ItemBase;
import com.google.common.collect.HashMultimap;
import com.google.common.collect.Multimap;
import net.minecraft.ChatFormatting;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;

import java.util.List;
import java.util.UUID;

public final class SanguinaryHandbook extends ItemBase implements IBetrayed, ICursed {
    public static final double DAMAGE_MULTIPLIER = 0.25D;
    private static final UUID SPEED_MODIFIER_UUID = UUID.fromString("f4ece564-d299-40d2-a96a-dc68b493137c");

    public SanguinaryHandbook() {
        super(getDefaultProperties().stacksTo(1).rarity(Rarity.RARE));
    }

    public static Multimap<Attribute, AttributeModifier> createAttributeMap(Player player) {
        Multimap<Attribute, AttributeModifier> attributes = HashMultimap.create();
        float missingHealthPool = SuperpositionHandler.getMissingHealthPool(player);
        double speedBonus = (double) missingHealthPool * BerserkEmblem.movementSpeed.getValue() * 1.25;
        attributes.put(Attributes.MOVEMENT_SPEED, new AttributeModifier(SPEED_MODIFIER_UUID,
                "enigmaticlegacy:speed_modifier", speedBonus, AttributeModifier.Operation.MULTIPLY_BASE));
        return attributes;
    }

    @Override
    public void appendHoverText(ItemStack stack, Level level, List<Component> list, TooltipFlag flag) {
        if (Screen.hasShiftDown()) {
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.sanguinaryHandbook1");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.sanguinaryHandbook2",
                    ChatFormatting.GOLD, "+" + (DAMAGE_MULTIPLIER * 100) + "%");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.void");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.sanguinaryHandbook3");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.sanguinaryHandbook4");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.sanguinaryHandbook5");
        } else {
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.holdShift");
        }
        ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.void");
        ItemLoreHelper.indicateCursedOnesOnly(list);
    }
}
