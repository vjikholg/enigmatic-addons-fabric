package dev.prominence.enigmaticaddons;

import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentCategory;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.item.enchantment.ProtectionEnchantment;

public final class FrostEnchantment extends Enchantment {
    private enum Kind { ASPECT, SHATTERING, PROTECTION, REDEMPTION }

    private static final EquipmentSlot[] ARMOR = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};
    public static final Enchantment ASPECT = new FrostEnchantment(Kind.ASPECT);
    public static final Enchantment SHATTERING = new FrostEnchantment(Kind.SHATTERING);
    public static final Enchantment PROTECTION = new FrostEnchantment(Kind.PROTECTION);
    public static final Enchantment REDEMPTION = new FrostEnchantment(Kind.REDEMPTION);
    private final Kind kind;

    private FrostEnchantment(Kind kind) {
        super(kind == Kind.PROTECTION ? Rarity.UNCOMMON : Rarity.RARE,
                kind == Kind.PROTECTION || kind == Kind.REDEMPTION ? EnchantmentCategory.ARMOR : EnchantmentCategory.WEAPON,
                kind == Kind.PROTECTION || kind == Kind.REDEMPTION ? ARMOR : new EquipmentSlot[]{EquipmentSlot.MAINHAND});
        this.kind = kind;
    }

    static void register() {
        register("frost_aspect", ASPECT);
        register("frost_shattering", SHATTERING);
        register("frost_protection", PROTECTION);
        register("redemption_curse", REDEMPTION);
    }

    private static void register(String name, Enchantment enchantment) {
        Registry.register(BuiltInRegistries.ENCHANTMENT, new ResourceLocation(EnigmaticAddons.MOD_ID, name), enchantment);
    }

    @Override public int getMinCost(int level) {
        return switch (kind) {
            case ASPECT -> 10 + 20 * (level - 1);
            case SHATTERING -> 16 + 20 * (level - 1);
            case PROTECTION -> 2 + level * 8;
            case REDEMPTION -> 25;
        };
    }

    @Override public int getMaxCost(int level) {
        return kind == Kind.PROTECTION ? getMinCost(level) + 8 : kind == Kind.REDEMPTION ? 50 : super.getMinCost(level) + 50;
    }

    @Override public int getMaxLevel() {
        return kind == Kind.PROTECTION ? 4 : kind == Kind.REDEMPTION ? 1 : 2;
    }

    @Override public boolean canEnchant(ItemStack stack) {
        return kind == Kind.SHATTERING ? stack.getItem() instanceof AxeItem : super.canEnchant(stack);
    }

    @Override protected boolean checkCompatibility(Enchantment other) {
        if (kind == Kind.REDEMPTION && other.isCurse()) return false;
        if ((kind == Kind.ASPECT || kind == Kind.SHATTERING) && other == Enchantments.FIRE_ASPECT) return false;
        if ((kind == Kind.ASPECT && other == SHATTERING) || (kind == Kind.SHATTERING && other == ASPECT)) return false;
        if (kind == Kind.PROTECTION && other instanceof ProtectionEnchantment protection)
            return protection.type == ProtectionEnchantment.Type.FALL;
        return super.checkCompatibility(other);
    }

    @Override public int getDamageProtection(int level, DamageSource source) {
        return kind == Kind.PROTECTION && source.is(DamageTypeTags.IS_FREEZING) ? level * 2 : 0;
    }

    @Override public void doPostAttack(LivingEntity attacker, Entity target, int level) {
        if ((kind == Kind.ASPECT || kind == Kind.SHATTERING) && target instanceof LivingEntity living && living.canFreeze())
            living.setTicksFrozen(living.getTicksFrozen() + 20 + (kind == Kind.ASPECT ? 40 : 10) * level);
    }

    @Override public boolean isTreasureOnly() { return kind == Kind.REDEMPTION; }
    @Override public boolean isCurse() { return kind == Kind.REDEMPTION; }
}
