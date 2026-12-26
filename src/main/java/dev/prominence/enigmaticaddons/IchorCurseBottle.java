package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.api.items.ICursed;
import com.aizistral.enigmaticlegacy.helpers.ItemLoreHelper;
import com.aizistral.enigmaticlegacy.items.generic.ItemBasePotion;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.util.StringUtil;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;

import java.util.List;

public final class IchorCurseBottle extends ItemBasePotion implements ICursed, IBlessed {
    public static final FoodProperties FOOD_PROPERTIES = new FoodProperties.Builder()
            .effect(new MobEffectInstance(AddonGameplay.ICHOR_CURSE, 9600 * 4), 1.0F)
            .effect(new MobEffectInstance(AddonGameplay.ICHOR_CORROSION, 1200), 0.8F)
            .effect(new MobEffectInstance(AddonGameplay.ICHOR_CORROSION, 1200), 0.4F)
            .effect(new MobEffectInstance(AddonGameplay.ICHOR_CORROSION, 1200), 0.2F)
            .alwaysEat().build();

    public IchorCurseBottle() {
        super(getDefaultProperties().food(FOOD_PROPERTIES).stacksTo(1).rarity(Rarity.UNCOMMON));
    }

    @Override
    public void appendHoverText(ItemStack stack, Level level, List<Component> list, TooltipFlag flag) {
        MutableComponent component = Component.translatable(AddonGameplay.ICHOR_CURSE.getDescriptionId());
        list.add(Component.translatable("potion.withDuration", component,
                Component.literal(StringUtil.formatTickDuration(9600 * 4))).withStyle(ChatFormatting.RED));
        if (ClientPlayerUtil.testPlayer(BlessRing::isBlessed)) {
            component = Component.translatable(MobEffects.ABSORPTION.getDescriptionId());
            component = Component.translatable("potion.withAmplifier", component,
                    Component.translatable("potion.potency.4"));
            list.add(Component.translatable("potion.withDuration", component,
                    Component.literal(StringUtil.formatTickDuration(2400))).withStyle(ChatFormatting.BLUE));
        }
        ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.void");
        ItemLoreHelper.indicateCursedOnesOnly(list);
    }

    @Override
    public boolean isFoil(ItemStack stack) {
        return true;
    }

    @Override
    public void onConsumed(Level level, Player player, ItemStack stack) {
        player.eat(level, stack);
        if (BlessRing.isBlessed(player)) {
            player.addEffect(new MobEffectInstance(MobEffects.ABSORPTION, 2400, 4));
        }
    }
}
