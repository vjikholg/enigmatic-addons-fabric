package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.fabric.EnigmaticNetwork;
import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import com.aizistral.enigmaticlegacy.objects.TransientPlayerData;
import com.aizistral.enigmaticlegacy.packets.server.PacketUpdateElytraBoosting;
import dev.emi.trinkets.api.SlotReference;
import net.fabricmc.fabric.api.entity.event.v1.EntityElytraEvents;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ElytraItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

import java.util.Map;
import java.util.WeakHashMap;

public final class ChaosElytra extends ItemBaseCurio {
    private static final ResourceKey<DamageType> ABYSS = ResourceKey.create(
            Registries.DAMAGE_TYPE, new ResourceLocation(EnigmaticAddons.MOD_ID, "abyss"));
    private static final Map<Player, FlightState> FLIGHT_STATES = new WeakHashMap<>();
    private static boolean clientBoosting;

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
            FLIGHT_STATES.remove(player);
            return;
        }

        FlightState flight = updateFlightState(player);
        if (TransientPlayerData.get(player).isElytraBoosting() && player.isFallFlying()) {
            boostPlayer(player);
            int nextFlightTick = player.getFallFlyingTicks() + 1;
            if (nextFlightTick % 6 == 0) {
                stack.hurtAndBreak(1, player,
                        wearer -> wearer.broadcastBreakEvent(EquipmentSlot.CHEST));
            }
        }

        if (player.isFallFlying() && player.isCrouching() && player.tickCount % 20 == 0) {
            if (player.isSprinting()) {
                player.push(player.getLookAngle().x * 0.12, player.getLookAngle().y * 0.08,
                        player.getLookAngle().z * 0.12);
            }
            stack.hurtAndBreak(1, player, wearer -> wearer.broadcastBreakEvent(EquipmentSlot.CHEST));
        }
    }

    /**
     * Called every client tick so releasing jump or unequipping the curio always
     * clears the dependency's server-authoritative boost flag.
     */
    public static void clientTick(Player player, boolean boostKeyDown) {
        ItemStack stack = player == null ? null
                : SuperpositionHandler.getCurioStack(player, EnigmaticAddons.CHAOS_ELYTRA);
        boolean boosting = player != null && boostKeyDown && player.isFallFlying()
                && SuperpositionHandler.isTheWorthyOne(player)
                && stack != null && ElytraItem.isFlyEnabled(stack);
        if (boosting) {
            boostPlayer(player);
        }
        if (boosting != clientBoosting) {
            EnigmaticNetwork.sendToServer(new PacketUpdateElytraBoosting(boosting));
            clientBoosting = boosting;
        }
    }

    /**
     * Returns true when a boost-active fall should be canceled. The impact
     * itself has stricter gates and is always applied on the server only.
     */
    public static boolean handleFallDamage(Player player) {
        if (!SuperpositionHandler.isTheWorthyOne(player)) return false;
        ItemStack stack = SuperpositionHandler.getCurioStack(player, EnigmaticAddons.CHAOS_ELYTRA);
        if (stack == null || !ElytraItem.isFlyEnabled(stack)
                || !TransientPlayerData.get(player).isElytraBoosting()) {
            return false;
        }
        if (!player.level().isClientSide) {
            tryDescentImpact(player);
        }
        return true;
    }

    private static void tryDescentImpact(Player player) {
        if (player.level().isClientSide
                || !SuperpositionHandler.isTheWorthyOne(player)
                || !TransientPlayerData.get(player).isElytraBoosting()) {
            return;
        }
        ItemStack stack = SuperpositionHandler.getCurioStack(player, EnigmaticAddons.CHAOS_ELYTRA);
        if (stack == null || !ElytraItem.isFlyEnabled(stack)
                || player.getViewVector(0.0F).y >= -0.95
                || player.getCooldowns().isOnCooldown(EnigmaticAddons.CHAOS_ELYTRA)) {
            return;
        }

        FlightState flight = FLIGHT_STATES.get(player);
        if (flight == null || flight.flyingTicks <= 36
                || !spaceCheck(player.blockPosition(), player.level())) {
            return;
        }
        if (!player.getAbilities().instabuild) {
            player.getCooldowns().addCooldown(EnigmaticAddons.CHAOS_ELYTRA, 500);
        }

        double range = 3.5 + flight.lastMovement.length();
        double power = Math.pow(1.6, Math.abs(flight.lastMovement.y));
        double attackDamage = player.getAttributeValue(Attributes.ATTACK_DAMAGE);
        DamageSource source = new DamageSource(player.level().registryAccess()
                .registryOrThrow(Registries.DAMAGE_TYPE).getHolderOrThrow(ABYSS), player);
        for (LivingEntity target : player.level().getEntitiesOfClass(
                LivingEntity.class, player.getBoundingBox().inflate(range))) {
            if (target == player) continue;
            Vec3 delta = target.position().subtract(player.position()).normalize().scale(0.5);
            double modifier = Math.min(1.0, 1.2 / target.distanceTo(player));
            Vec3 horizontal = new Vec3(delta.x, 0.0, delta.z).normalize().scale(modifier);
            target.addDeltaMovement(new Vec3(horizontal.x,
                    target.onGround() ? 1.2 * modifier : 0.0, horizontal.z));
            target.hurt(source, (float) (attackDamage * power));
        }
    }

    private static boolean spaceCheck(BlockPos center, net.minecraft.world.level.Level level) {
        int openSpace = 0;
        for (BlockPos pos : BlockPos.betweenClosed(
                center.offset(2, 2, 2), center.offset(-2, -2, -2))) {
            openSpace += level.getBlockState(pos).isAir() ? 3 : -1;
        }
        return openSpace > 0;
    }

    private static FlightState updateFlightState(Player player) {
        FlightState flight = FLIGHT_STATES.computeIfAbsent(player, ignored -> new FlightState());
        if (player.isFallFlying() && !player.onGround()) {
            flight.flyingTicks++;
            if (player.tickCount % 3 == 0) {
                flight.lastMovement = player.getDeltaMovement();
            }
        } else {
            flight.flyingTicks = 0;
            flight.lastMovement = Vec3.ZERO;
        }
        return flight;
    }

    private static void boostPlayer(Player player) {
        Vec3 look = player.getLookAngle().scale(1.6);
        Vec3 movement = player.getDeltaMovement();
        player.setDeltaMovement(movement.add(
                look.x * 0.1 + (look.x * 1.5 - movement.x) * 0.5,
                look.y * 0.1 + (look.y * 1.5 - movement.y) * 0.5,
                look.z * 0.1 + (look.z * 1.5 - movement.z) * 0.5));
    }

    private static final class FlightState {
        private int flyingTicks;
        private Vec3 lastMovement = Vec3.ZERO;
    }
}
