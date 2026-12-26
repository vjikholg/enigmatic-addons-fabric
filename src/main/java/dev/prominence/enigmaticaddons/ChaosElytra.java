package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import dev.emi.trinkets.api.SlotReference;
import net.fabricmc.fabric.api.entity.event.v1.EntityElytraEvents;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ElytraItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.gameevent.GameEvent;

public final class ChaosElytra extends ItemBaseCurio {
    static {
        // Fabric's supported elytra hook runs at vanilla's own start/continue checks,
        // so vanilla preconditions, shared flags and server validation still apply.
        EntityElytraEvents.CUSTOM.register(ChaosElytra::useCustomElytra);
    }

    public ChaosElytra() {
        super(getDefaultProperties().stacksTo(1).durability(3600).fireResistant().rarity(Rarity.EPIC));
    }

    private static boolean useCustomElytra(LivingEntity entity, boolean tickElytra) {
        if (!(entity instanceof Player player)
                || !SuperpositionHandler.isTheWorthyOne(player)) {
            return false;
        }

        ItemStack stack = SuperpositionHandler.getCurioStack(player, EnigmaticAddons.CHAOS_ELYTRA);
        if (stack == null || !ElytraItem.isFlyEnabled(stack)) {
            return false;
        }

        if (tickElytra && !player.level().isClientSide) {
            int nextFlightTick = player.getFallFlyingTicks() + 1;
            if (nextFlightTick % 10 == 0) {
                if (nextFlightTick % 20 == 0) {
                    stack.hurtAndBreak(1, player, wearer -> wearer.broadcastBreakEvent(EquipmentSlot.CHEST));
                }
                player.gameEvent(GameEvent.ELYTRA_GLIDE);
            }
        }

        return true;
    }

    @Override
    public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (!(entity instanceof Player player) || player.level().isClientSide) {
            return;
        }

        if (!SuperpositionHandler.isTheWorthyOne(player) || !ElytraItem.isFlyEnabled(stack)) {
            return;
        }

        if (player.isFallFlying() && player.isCrouching() && player.tickCount % 20 == 0) {
            if (player.isSprinting()) {
                player.push(player.getLookAngle().x * 0.12, player.getLookAngle().y * 0.08,
                        player.getLookAngle().z * 0.12);
            }
            stack.hurtAndBreak(1, player, wearer -> wearer.broadcastBreakEvent(EquipmentSlot.CHEST));
            // Do not infer the upstream transient boost state from crouching,
            // fall-flying, or movement: this port has no server-authoritative
            // boost-state packet/API, so guarded descent impact remains unported.
        }
    }
}
