package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.api.items.ICursed;
import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import dev.emi.trinkets.api.TrinketsApi;
import net.minecraft.advancements.CriteriaTriggers;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.stats.Stats;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.raid.Raider;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.phys.Vec3;

public final class TotemOfMalice extends ItemBaseCurio implements ICursed {
    public static final TotemOfMalice ITEM = new TotemOfMalice();
    private static final String POWER = "MalicePower";
    private static final String COST = "MaliceCost";
    private static final ResourceKey<DamageType> EVIL_CURSE = ResourceKey.create(
            Registries.DAMAGE_TYPE, new ResourceLocation(EnigmaticAddons.MOD_ID, "evil_curse"));

    private TotemOfMalice() {
        super(getDefaultProperties().rarity(Rarity.EPIC).fireResistant());
    }

    static void register() {
        Registry.register(BuiltInRegistries.ITEM, new ResourceLocation(EnigmaticAddons.MOD_ID, "totem_of_malice"), ITEM);
        TrinketsApi.registerTrinket(ITEM, ITEM);
    }

    public static int maxPower(ItemStack stack) {
        return Math.min(2 + EnchantmentHelper.getItemEnchantmentLevel(Enchantments.UNBREAKING, stack), 8);
    }

    public static int power(ItemStack stack) {
        return stack.hasTag() ? Mth.clamp(stack.getTag().getInt(POWER), 0, maxPower(stack)) : 0;
    }

    public static int recharge(ItemStack result) {
        int uses = result.hasTag() ? Math.max(0, result.getTag().getInt(COST)) : 0;
        result.getOrCreateTag().putInt(POWER, maxPower(result));
        result.getOrCreateTag().putInt(COST, uses + 1);
        result.setRepairCost(result.getBaseRepairCost() + 2 + uses);
        return result.getBaseRepairCost() + uses - 1;
    }

    private static boolean enabled(Player player) {
        return SuperpositionHandler.isTheCursedOne(player)
                && (SuperpositionHandler.hasItem(player, ITEM) || SuperpositionHandler.hasCurio(player, ITEM));
    }

    public static float raidDamage(LivingEntity victim, DamageSource source, float amount) {
        if (source.getEntity() instanceof Player attacker && victim instanceof Raider && enabled(attacker)) {
            return amount * 2.5F;
        }
        if (victim instanceof Player player && source.getEntity() instanceof Raider && enabled(player)) {
            return amount * 0.5F;
        }
        return amount;
    }

    public static boolean protect(ServerPlayer player, DamageSource source) {
        if (source.is(DamageTypeTags.BYPASSES_INVULNERABILITY) || !SuperpositionHandler.isTheCursedOne(player)) {
            return false;
        }

        ItemStack totem = ItemStack.EMPTY;
        for (ItemStack held : player.getHandSlots()) {
            if (held.is(ITEM) && power(held) > 0) {
                totem = held;
                break;
            }
        }
        if (totem.isEmpty()) {
            totem = SuperpositionHandler.getCurioStack(player, ITEM);
        }
        if (totem.isEmpty() || power(totem) == 0) {
            return false;
        }

        ItemStack triggerStack = totem.copy();
        if (!player.getAbilities().instabuild) {
            int remaining = power(totem) - 1;
            int uses = totem.getOrCreateTag().getInt(COST) + 1;
            totem.getOrCreateTag().putInt(POWER, remaining);
            totem.getOrCreateTag().putInt(COST, uses);
            if (remaining == 0 && player.getRandom().nextInt(100) < uses / 2) {
                totem.shrink(1);
            }
        }

        player.setHealth(player.getMaxHealth());
        player.removeAllEffects();
        player.invulnerableTime = 60;
        player.awardStat(Stats.ITEM_USED.get(ITEM));
        CriteriaTriggers.USED_TOTEM.trigger(player, triggerStack);
        DamageSource curse = new DamageSource(player.level().registryAccess()
                .registryOrThrow(Registries.DAMAGE_TYPE).getHolderOrThrow(EVIL_CURSE), player);
        float damage = player.getMaxHealth() * (1.5F + SuperpositionHandler.getCurseAmount(triggerStack) * 0.5F);
        for (LivingEntity victim : player.level().getEntitiesOfClass(
                LivingEntity.class, player.getBoundingBox().inflate(8), entity -> entity != player)) {
            Vec3 direction = victim.position().subtract(player.position()).multiply(1, 0, 1).normalize();
            float force = Math.min(1F, 0.8F / victim.distanceTo(player));
            victim.addDeltaMovement(direction.scale(force).add(0, victim.onGround() ? 1.2F * force : 0, 0));
            victim.hurt(curse, damage);
            victim.invulnerableTime = 0;
        }
        return true;
    }

    @Override
    public boolean isFoil(ItemStack stack) {
        return power(stack) > 0;
    }

    @Override
    public boolean isBarVisible(ItemStack stack) {
        return true;
    }

    @Override
    public int getBarWidth(ItemStack stack) {
        return Math.round(13F * power(stack) / maxPower(stack));
    }

    @Override
    public int getBarColor(ItemStack stack) {
        float filled = (float) power(stack) / maxPower(stack);
        return Mth.hsvToRgb(filled / 3F, 1F, 0.5F + filled * 0.5F);
    }
}
