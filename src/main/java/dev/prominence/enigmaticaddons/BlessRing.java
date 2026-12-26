package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import dev.emi.trinkets.api.SlotReference;
import com.aizistral.enigmaticlegacy.fabric.TrinketsCompat;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;

public final class BlessRing extends ItemBaseCurio {
    public static final String LEVEL = "SavedSevenCurseLevel";

    public BlessRing() {
        super(getDefaultProperties().rarity(Rarity.EPIC).fireResistant());
    }

    public static int level(ItemStack stack) {
        return stack.isEmpty() || !stack.hasTag() ? 0 : stack.getTag().getInt(LEVEL);
    }

    private static boolean isBetrayed(ItemStack stack) {
        if (stack.isEmpty()) return false;
        if (stack.getItem() instanceof IBetrayed) return true;
        String id = BuiltInRegistries.ITEM.getKey(stack.getItem()).toString();
        return switch (id) {
            case "enigmaticlegacy:astral_fruit", "enigmaticlegacy:twisted_mirror",
                    "enigmaticlegacy:infernal_shield", "enigmaticlegacy:berserk_charm",
                    "enigmaticlegacy:enchanter_pearl", "enigmaticlegacy:twisted_heart",
                    "enigmaticlegacy:curse_transposer" -> true;
            default -> false;
        };
    }

    public static void addBetrayal(Player player, int count) {
        ItemStack ring = SuperpositionHandler.getCurioStack(player, EnigmaticAddons.BLESS_RING);
        if (ring == null || ring.isEmpty()) return;
        ring.getOrCreateTag().putInt("BlessBetrayal", ring.getOrCreateTag().getInt("BlessBetrayal") + count);
    }

    private static void updateBetrayal(ItemStack stack, Player player, SlotReference slot) {
        var tag = stack.getOrCreateTag();
        int betrayal = tag.getInt("BlessBetrayal");
        int duration = tag.getInt("BlessDuration");
        if (player.tickCount % 200 == 0 && betrayal > 0) {
            int maximum = 1600 - duration * 100 + (level(stack) == 6 ? 400 : 0);
            if (betrayal > maximum) {
                duration++;
                tag.putInt("BlessDuration", duration);
                betrayal = 0;
                player.playNotifySound(SoundEvents.TOTEM_USE, SoundSource.PLAYERS, 1.6F, 0.8F);
            } else {
                if (level(stack) == 6) betrayal -= player.getRandom().nextInt(4) + 3;
                betrayal -= player.getRandom().nextInt(3) + 2;
            }
        }
        if (isBetrayed(player.getMainHandItem())) betrayal++;
        if (isBetrayed(player.getOffhandItem())) betrayal++;
        for (var entry : TrinketsCompat.getAllEquipped(player)) {
            if (isBetrayed(entry.getB())) betrayal++;
        }
        tag.putInt("BlessBetrayal", Math.max(0, betrayal));
        if (duration >= 5) {
            slot.inventory().setItem(slot.index(), new ItemStack(EnigmaticAddons.BROKEN_RING));
            player.playNotifySound(SoundEvents.TOTEM_USE, SoundSource.PLAYERS, 0.6F, 0.0F);
        }
    }
    public static final float[] BLESS_PROGRESSES = {0.0F, 10.0F, 25.0F, 45.0F, 75.0F, 99.5F, 200F};

    public static void setBlessLevel(Player player, ItemStack stack) {
        double suffering = SuperpositionHandler.getSufferingFraction(player) * 100;
        int level = 0;
        while (level < BLESS_PROGRESSES.length && suffering >= BLESS_PROGRESSES[level]) level++;
        stack.getOrCreateTag().putInt(LEVEL, Math.min(6, Math.max(1, level)));
    }

    public static boolean hasBlessRing(Player player) {
        return SuperpositionHandler.getPersistentBoolean(player, "BlessNextSpawn", false)
                || SuperpositionHandler.hasCurio(player, EnigmaticAddons.BLESS_RING);
    }

    public static boolean isBlessed(Player player) {
        return SuperpositionHandler.hasCurio(player, EnigmaticAddons.BLESS_RING)
                && !SuperpositionHandler.isTheCursedOne(player);
    }

    @Override
    public boolean canEquip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        return entity instanceof Player player && !SuperpositionHandler.isTheCursedOne(player)
                && !SuperpositionHandler.hasCurio(player, EnigmaticAddons.BROKEN_RING)
                && super.canEquip(stack, slot, entity);
    }

    @Override
    public boolean canUnequip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        return entity instanceof Player player && SuperpositionHandler.canUnequipBoundRelics(player)
                && super.canUnequip(stack, slot, entity);
    }

    @Override
    public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (entity.level().isClientSide) return;
        if (level(stack) == 0 && entity instanceof Player player) {
            double suffering = SuperpositionHandler.getSufferingFraction(player) * 100;
            double[] thresholds = {0, 10, 25, 45, 75, 99.5};
            int level = 0;
            for (double threshold : thresholds) if (suffering >= threshold) level++;
            stack.getOrCreateTag().putInt(LEVEL, Math.min(6, Math.max(1, level + 1)));
        }
        if (entity instanceof Player player && entity.tickCount % 10 == 0) {
            updateBetrayal(stack, player, slot);
        }
        int level = level(stack);
        if (level > 1 && entity.tickCount % 20 == 0 && entity.getHealth() < entity.getMaxHealth() * 0.9F) {
            float delta = entity.getMaxHealth() * 0.9F - entity.getHealth();
            entity.heal(Math.max(delta / 20 * Math.min(0.25F * (level - 1), 1.25F), 0.5F));
        }
    }
}



