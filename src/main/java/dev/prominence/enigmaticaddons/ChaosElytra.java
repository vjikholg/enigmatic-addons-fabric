package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;

public final class ChaosElytra extends ItemBaseCurio {
    public ChaosElytra() {
        super(getDefaultProperties().stacksTo(1).durability(3600).fireResistant().rarity(Rarity.EPIC));
    }

    @Override
    public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (!(entity instanceof Player player) || player.level().isClientSide) {
            return;
        }

        if (player.isFallFlying() && player.isCrouching() && player.tickCount % 20 == 0) {
            if (player.isSprinting()) {
                player.push(player.getLookAngle().x * 0.12, player.getLookAngle().y * 0.08,
                        player.getLookAngle().z * 0.12);
            }
            stack.hurtAndBreak(1, player, wearer -> wearer.broadcastBreakEvent(EquipmentSlot.CHEST));
            // Upstream deals area damage only during guarded descent/fall events;
            // that impact behavior remains unported, so crouch-flight has no AoE.
        }
    }
}
