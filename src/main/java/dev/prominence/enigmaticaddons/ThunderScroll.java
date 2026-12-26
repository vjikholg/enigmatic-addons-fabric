package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.api.items.ICursed;
import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.phys.Vec3;

import java.util.UUID;

public final class ThunderScroll extends ItemBaseCurio implements ICursed, IBlessed {
    private static final UUID SPEED_ID = UUID.fromString("6f27c266-9dcd-22dc-e491-4af7b6a8ccf9");
    private static final UUID STRENGTH_ID = UUID.fromString("6f27c266-9dcd-22dc-e491-4af7b6a8ccf8");
    public static final float STRIKE_CHANCE = 0.2F;

    public ThunderScroll() {
        super(getDefaultProperties().rarity(Rarity.EPIC));
    }

    @Override
    public boolean canEquip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        return entity instanceof Player player && SuperAddonHandler.isOKOne(player)
                && super.canEquip(stack, slot, entity);
    }

    public static float modify(LivingEntity target, float damage) {
        if (target.getAttributes().hasAttribute(Attributes.ARMOR)) {
            double value = target.getAttribute(Attributes.ARMOR).getValue();
            if (value > 0) {
                double factor = 1.0 - Math.min(0.0375 * value, 0.75);
                damage = (float) (damage / Math.sqrt(factor));
            }
        }
        return damage;
    }

    public static boolean has(Player player) {
        return SuperpositionHandler.hasCurio(player, EnigmaticAddons.THUNDER_SCROLL);
    }

    @Override
    public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (entity.level().isClientSide || !(entity instanceof Player player)) return;
        AttributeInstance speed = player.getAttribute(Attributes.MOVEMENT_SPEED);
        AttributeInstance strength = player.getAttribute(Attributes.ATTACK_DAMAGE);

        if (!entity.level().isThundering()) {
            if (speed != null) speed.removeModifier(SPEED_ID);
            if (strength != null) strength.removeModifier(STRENGTH_ID);
            return;
        }

        if (speed != null) {
            double amount = 0.2;
            AttributeModifier old = speed.getModifier(SPEED_ID);
            if (old != null && old.getAmount() != amount) speed.removeModifier(SPEED_ID);
            if (amount > 0 && speed.getModifier(SPEED_ID) == null) {
                speed.addTransientModifier(new AttributeModifier(SPEED_ID, "Thunder bonus", amount, AttributeModifier.Operation.MULTIPLY_TOTAL));
            }
        }

        if (strength != null) {
            double amount = 0.2;
            AttributeModifier old = strength.getModifier(STRENGTH_ID);
            if (old != null && old.getAmount() != amount) strength.removeModifier(STRENGTH_ID);
            if (amount > 0 && strength.getModifier(STRENGTH_ID) == null) {
                strength.addTransientModifier(new AttributeModifier(STRENGTH_ID, "Thunder bonus", amount, AttributeModifier.Operation.MULTIPLY_TOTAL));
            }
        }
    }

    @Override
    public void onUnequip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        AttributeInstance speed = entity.getAttribute(Attributes.MOVEMENT_SPEED);
        AttributeInstance strength = entity.getAttribute(Attributes.ATTACK_DAMAGE);

        if (speed != null) speed.removeModifier(SPEED_ID);
        if (strength != null) strength.removeModifier(STRENGTH_ID);
    }

    public static void strike(ServerLevel serverLevel, LivingEntity attacker) {
        LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(serverLevel);
        if (bolt == null) return;
        bolt.moveTo(attacker.getX(), attacker.getY(), attacker.getZ());
        if (attacker instanceof ServerPlayer player) bolt.setCause(player);
        serverLevel.addFreshEntity(bolt);
    }
}
