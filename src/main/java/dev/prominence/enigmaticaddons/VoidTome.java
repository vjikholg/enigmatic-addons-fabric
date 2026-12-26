package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.helpers.ItemLoreHelper;
import com.aizistral.enigmaticlegacy.items.generic.ItemBase;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;

import java.util.List;

public final class VoidTome extends ItemBase {
    public VoidTome() {
        super(getDefaultProperties().rarity(Rarity.RARE).stacksTo(1));
    }

    @Override
    public void appendHoverText(ItemStack stack, Level level, List<Component> lines, TooltipFlag flag) {
        if (Screen.hasShiftDown()) {
            ItemLoreHelper.addLocalizedString(lines, "tooltip.enigmaticaddons.voidTome");
        } else {
            ItemLoreHelper.addLocalizedString(lines, "tooltip.enigmaticaddons.hold_shift");
        }
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack itemStack = player.getItemInHand(hand);
        if (level.isClientSide) {
            float width = player.getBbWidth() * 1.25F;
            for (int i = 0; i < 24; i++) {
                level.addParticle(ParticleTypes.SQUID_INK, player.getRandomX(width), player.getRandomY(),
                        player.getRandomZ(width), 0.0D, 0.05D, 0.0D);
            }
        } else {
            SuperpositionHandler.setPersistentBoolean(player, "UsedVoidTome", true);
            if (SuperpositionHandler.unlockSpecialSlot("scroll", player)) {
                level.playLocalSound(player.blockPosition(), SoundEvents.BEACON_ACTIVATE, SoundSource.PLAYERS,
                        1.0F, 1.0F, true);
            }
        }
        player.hurt(player.damageSources().fellOutOfWorld(), player.getHealth() * 0.3F);
        player.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, 400, 0, false, true));
        player.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 400, 0, false, true));
        player.awardStat(Stats.ITEM_USED.get(this));
        if (!player.getAbilities().instabuild) {
            itemStack.shrink(1);
        }
        return InteractionResultHolder.sidedSuccess(itemStack, level.isClientSide());
    }
}
