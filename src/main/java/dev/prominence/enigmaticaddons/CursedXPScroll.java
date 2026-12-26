package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.api.items.ICursed;
import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.helpers.ExperienceHelper;
import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;

import java.util.List;

public final class CursedXPScroll extends ItemBaseCurio implements ICursed {
    private static final int MAX_STORED_XP = 1_000_000;

    public CursedXPScroll() {
        super(getDefaultProperties().stacksTo(1).rarity(Rarity.RARE));
    }

    public static int storedXp(ItemStack stack) {
        return stack.getOrCreateTag().getInt("XPStored");
    }

    public static double levelModifier(ItemStack stack) {
        return Math.min(1.0, ExperienceHelper.getLevelForExperience(storedXp(stack)) / 1000.0);
    }

    private static boolean isAbsorptionMode(CompoundTag tag) {
        return !tag.contains("AbsorptionMode") || tag.getBoolean("AbsorptionMode");
    }

    @Override
    public void appendHoverText(ItemStack stack, Level level, List<Component> list, TooltipFlag flag) {
        CompoundTag tag = stack.getTag();
        Component mode;
        if (tag == null || !tag.getBoolean("IsActive")) {
            mode = Component.translatable("tooltip.enigmaticlegacy.xpTomeDeactivated");
        } else if (isAbsorptionMode(tag)) {
            mode = Component.translatable("tooltip.enigmaticlegacy.xpTomeAbsorption");
        } else {
            mode = Component.translatable("tooltip.enigmaticlegacy.xpTomeExtraction");
        }
        list.add(Component.translatable("tooltip.enigmaticlegacy.xpTomeMode", mode));
    }

    @Override
    public boolean canEquip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        return super.canEquip(stack, slot, entity)
                && entity instanceof Player player
                && SuperpositionHandler.isTheCursedOne(player);
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        var tag = stack.getOrCreateTag();
        if (player.isCrouching()) {
            tag.putBoolean("IsActive", !tag.getBoolean("IsActive"));
        } else {
            tag.putBoolean("AbsorptionMode", !isAbsorptionMode(tag));
        }
        return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
    }

    @Override
    public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (!(entity instanceof ServerPlayer player) || player.tickCount % 20 != 0) return;
        var tag = stack.getOrCreateTag();
        if (!tag.getBoolean("IsActive")) return;
        int stored = storedXp(stack);
        if (isAbsorptionMode(tag)) {
            int available = ExperienceHelper.getPlayerXP(player);
            int amount = Math.min(5, Math.min(available, MAX_STORED_XP - stored));
            if (amount > 0) {
                ExperienceHelper.drainPlayerXP(player, amount);
                tag.putInt("XPStored", stored + amount);
            }
        } else if (stored > 0) {
            int amount = Math.min(5, stored);
            tag.putInt("XPStored", stored - amount);
            ExperienceHelper.addPlayerXP(player, amount);
        }
    }
}
