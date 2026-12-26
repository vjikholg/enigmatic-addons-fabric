package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.items.generic.ItemBase;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.UseAnim;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.core.Direction;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.Level;
import net.minecraft.nbt.Tag;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.phys.AABB;

import java.util.List;

public final class ExtradimensionalScepter extends ItemBase {
    private static final String COMBAT_MODE_TAG = "CombatMode";
    private static final String VALID_TAG = "ExtradimensionalValid";
    private static final String TYPE_TAG = "ExtradimensionalType";
    private static final String ENTITY_TAG = "ExtradimensionalEntity";
    private static final String COMBAT_COUNTER = "ExtradimensionCounter";

    public ExtradimensionalScepter() {
        super(getDefaultProperties().rarity(Rarity.EPIC).stacksTo(1).durability(240).fireResistant());
    }

    public static boolean isCombatMode(ItemStack stack) {
        return stack.getTag() != null && stack.getTag().getBoolean(COMBAT_MODE_TAG);
    }

    // Upstream Helper.getOverheatCooldown: creative 20, otherwise the configured
    // value whose default is 150. This port has no config, so non-creative keeps 150.
    private static int overheatCooldown(Player player) {
        return player.getAbilities().instabuild ? 20 : 150;
    }

    @Override
    public void appendHoverText(ItemStack stack, Level level, List<Component> lines, TooltipFlag flag) {
        lines.add(Component.translatable(isCombatMode(stack)
                ? "tooltip.enigmaticaddons.extradimensionalScepterModeC"
                : "tooltip.enigmaticaddons.extradimensionalScepterModeS"));
    }

    @Override
    public int getUseDuration(ItemStack stack) {
        return 100;
    }

    @Override
    public UseAnim getUseAnimation(ItemStack stack) {
        return UseAnim.BOW;
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (!isUsable(player, stack)) return super.use(level, player, hand);
        if (player.isCrouching()) {
            boolean combatMode = !isCombatMode(stack);
            if (combatMode && hasStoredEntityState(stack)) {
                return InteractionResultHolder.pass(stack);
            }
            if (!level.isClientSide()) {
                stack.getOrCreateTag().putBoolean(COMBAT_MODE_TAG, combatMode);
                level.playSound(null, player.blockPosition(),
                        combatMode ? SoundEvents.BEACON_ACTIVATE : SoundEvents.BEACON_DEACTIVATE,
                        SoundSource.PLAYERS, 1.0F, 1.0F);
            }
            return InteractionResultHolder.sidedSuccess(stack, level.isClientSide());
        }
        if (isCombatMode(stack) && !hasStoredEntityState(stack)) {
            player.startUsingItem(hand);
            return InteractionResultHolder.consume(stack);
        }
        return super.use(level, player, hand);
    }

    @Override
    public void onUseTick(Level level, net.minecraft.world.entity.LivingEntity user, ItemStack stack, int remainingUseTicks) {
        if (!(user instanceof Player) || !isCombatMode(stack) || hasStoredEntityState(stack)) return;
        // The upstream beam searches in small steps along the user's view vector,
        // stopping at the first occluding block. Keep acquisition and mutations on
        // both sides for matching feedback, but only the server changes target data.
        Vec3 step = user.getViewVector(0.0F).scale(0.4);
        Vec3 point = user.getEyePosition().add(0.0, -0.25, 0.0)
                .add(step.scale(user.getRandom().nextFloat()));
        java.util.List<LivingEntity> targets = java.util.Collections.emptyList();
        for (int i = 0; i < 56; i++) {
            AABB scan = new AABB(point.x - 0.2, point.y - 0.2, point.z - 0.2,
                    point.x + 0.2, point.y + 0.2, point.z + 0.2);
            targets = level.getEntitiesOfClass(LivingEntity.class, scan,
                    target -> target != user && user.canAttack(target) && !(target instanceof Player)
                            && (((Player) user).getAbilities().instabuild || user.getHealth() * 5.0 > target.getHealth()));
            if (!targets.isEmpty() || level.getBlockState(net.minecraft.core.BlockPos.containing(point)).canOcclude()) break;
            point = point.add(step);
        }
        if (level.isClientSide() || targets.isEmpty()) return;
        double attack = user.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.ATTACK_DAMAGE);
        int increment = 2 * (int) Math.floor(Math.sqrt(Math.max((user.getHealth() + attack) * 5.0, 0.0)));
        for (LivingEntity target : targets) {
            int before = readCombatCounter(target);
            if (before < 0) continue;
            writeCombatCounter(target, before > Integer.MAX_VALUE - increment
                    ? Integer.MAX_VALUE : before + increment);
            int threshold = Math.max((int) Math.floor(target.getHealth() * 20.0), 200);
            if (before > threshold / 2) {
                // Upstream: SuperAddonHandler.damageSource(target, FELL_OUT_OF_WORLD, user),
                // which is target.damageSources().source(FELL_OUT_OF_WORLD, user).
                target.hurt(level.damageSources().source(
                        net.minecraft.world.damagesource.DamageTypes.FELL_OUT_OF_WORLD, user),
                        (float) (attack / 4.0));
            }
        }
    }

    /**
     * Reads the persisted combat counter. Returns -1 for malformed or
     * ambiguous tags so callers fail closed instead of rewriting bad state.
     */
    private static int readCombatCounter(LivingEntity target) {
        String prefix = COMBAT_COUNTER + ":";
        int value = 0;
        boolean found = false;
        for (String tag : target.getTags()) {
            if (!tag.startsWith(prefix)) continue;
            int parsed;
            try {
                parsed = Integer.parseInt(tag.substring(prefix.length()));
            } catch (NumberFormatException ignored) {
                return -1;
            }
            if (parsed < 0) return -1;
            if (found && parsed != value) return -1;
            value = parsed;
            found = true;
        }
        return found ? value : 0;
    }

    /**
     * Mirrors upstream ExtradimensionalScepter#onTick server charge decay.
     * Called from the LivingEntity.tick HEAD mixin injection.
     * The overcharge branch is intentionally not ported: upstream deletes the
     * target and creates a PermanentItemEntity carrying its serialized data,
     * which could delete or duplicate a live entity or capture. Overcharged
     * entities are therefore left untouched.
     */
    public static void tickCombatCounter(LivingEntity target) {
        if (target.level().isClientSide() || !target.isAlive()) return;
        int counter = readCombatCounter(target);
        if (counter <= 0) return;
        int threshold = Math.max(Mth.floor(target.getHealth() * 20.0F), 200);
        if (counter > threshold) return;
        int decrement = Math.max(1, Mth.ceil(Math.pow(threshold, 0.3)));
        int next = Math.max(0, counter - decrement);
        if (next == 0) removeCombatCounter(target);
        else writeCombatCounter(target, next);
    }

    private static void removeCombatCounter(LivingEntity target) {
        String prefix = COMBAT_COUNTER + ":";
        for (String tag : java.util.List.copyOf(target.getTags())) {
            if (tag.startsWith(prefix)) target.removeTag(tag);
        }
    }

    private static void writeCombatCounter(LivingEntity target, int value) {
        String prefix = COMBAT_COUNTER + ":";
        for (String tag : java.util.List.copyOf(target.getTags())) {
            if (tag.startsWith(prefix)) target.removeTag(tag);
        }
        target.addTag(prefix + Math.max(0, value));
    }

    @Override
    public void releaseUsing(ItemStack stack, Level level, net.minecraft.world.entity.LivingEntity user, int timeLeft) {
        if (!(user instanceof Player player) || !isCombatMode(stack) || hasStoredEntityState(stack)
                || level.isClientSide()) return;
        int elapsed = getUseDuration(stack) - timeLeft;
        stack.hurtAndBreak(elapsed / 8, player, p -> p.broadcastBreakEvent(player.getUsedItemHand()));
        player.getCooldowns().addCooldown(this, overheatCooldown(player) / 5 + elapsed / 5);
        player.swing(player.getUsedItemHand());
    }

    @Override
    public ItemStack finishUsingItem(ItemStack stack, Level level, net.minecraft.world.entity.LivingEntity user) {
        if (user instanceof Player player && isCombatMode(stack) && !hasStoredEntityState(stack)
                && !level.isClientSide()) {
            stack.hurtAndBreak(getUseDuration(stack) / 8, player,
                    p -> p.broadcastBreakEvent(player.getUsedItemHand()));
            player.getCooldowns().addCooldown(this, overheatCooldown(player));
            level.playSound(null, player.blockPosition(), SoundEvents.GENERIC_EXTINGUISH_FIRE, SoundSource.PLAYERS);
            player.swing(player.getUsedItemHand());
        }
        return stack;
    }

    @Override
    public InteractionResult interactLivingEntity(ItemStack stack, Player player, LivingEntity target, InteractionHand hand) {
        if (!isUsable(player, stack) || isCombatMode(stack) || player.isCrouching()
                || target instanceof Player || !player.canAttack(target)
                || player.getHealth() * 2.5 <= target.getHealth()
                // Capturing costs two durability; never capture if that could break the
                // only item holding the entity's serialized data.
                || stack.getMaxDamage() - stack.getDamageValue() <= 2
                // saveWithoutId does not serialize passengers as part of this entity.
                || target.isPassenger() || target.isVehicle()) {
            return super.interactLivingEntity(stack, player, target, hand);
        }
        if (player.level().isClientSide()) return InteractionResult.SUCCESS;
        // Fail closed on valid markers (including malformed ones) and orphaned
        // capture fields; never overwrite data that might still represent an entity.
        if (hasStoredEntityState(stack)) return InteractionResult.FAIL;

        var tag = new net.minecraft.nbt.CompoundTag();
        target.saveWithoutId(tag);
        if (tag.isEmpty()) return InteractionResult.FAIL;
        tag.remove("UUID");
        var typeId = BuiltInRegistries.ENTITY_TYPE.getKey(target.getType());
        if (typeId == null) return InteractionResult.FAIL;
        stack.getOrCreateTag().put(ENTITY_TAG, tag);
        stack.getTag().putString(TYPE_TAG, typeId.toString());
        stack.getTag().putBoolean(VALID_TAG, true);
        target.discard();
        player.level().playSound(null, player.blockPosition(), SoundEvents.CHORUS_FRUIT_TELEPORT,
                SoundSource.PLAYERS);
        stack.hurtAndBreak(2, player, p -> p.broadcastBreakEvent(hand));
        player.getCooldowns().addCooldown(this, 280);
        return InteractionResult.CONSUME;
    }

    @Override
    public InteractionResult useOn(UseOnContext context) {
        ItemStack stack = context.getItemInHand();
        Player player = context.getPlayer();
        if (player == null || context.getClickedFace() != Direction.UP || isCombatMode(stack)
                || !isUsable(player, stack) || !isStoredEntityValid(stack) || player.isCrouching()) {
            return InteractionResult.PASS;
        }
        if (context.getLevel().isClientSide()) return InteractionResult.SUCCESS;

        EntityType<?> type = storedEntityType(stack);
        if (type == null) return InteractionResult.FAIL;
        Entity entity = type.create(context.getLevel());
        if (entity == null) return InteractionResult.FAIL;
        try {
            entity.load(stack.getTag().getCompound(ENTITY_TAG));
        } catch (RuntimeException malformedEntityData) {
            entity.discard();
            return InteractionResult.FAIL;
        }
        Vec3 pos = context.getClickLocation();
        entity.setPos(pos.x, pos.y, pos.z);
        entity.setDeltaMovement(Vec3.ZERO);
        if (!context.getLevel().addFreshEntity(entity)) {
            entity.discard();
            return InteractionResult.FAIL;
        }

        stack.getTag().remove(ENTITY_TAG);
        stack.getTag().remove(TYPE_TAG);
        stack.getTag().putBoolean(VALID_TAG, false);
        stack.hurtAndBreak(2, player, p -> p.broadcastBreakEvent(context.getHand()));
        player.getCooldowns().addCooldown(this, 280);
        context.getLevel().playSound(null, player.blockPosition(), SoundEvents.CHORUS_FRUIT_TELEPORT,
                SoundSource.PLAYERS);
        return InteractionResult.CONSUME;
    }

    private static boolean isStoredEntityValid(ItemStack stack) {
        if (!stack.hasTag()) return false;
        var tag = stack.getTag();
        return tag.contains(VALID_TAG, Tag.TAG_BYTE) && tag.getBoolean(VALID_TAG)
                && tag.contains(ENTITY_TAG, Tag.TAG_COMPOUND)
                && tag.contains(TYPE_TAG, Tag.TAG_STRING) && storedEntityType(stack) != null;
    }

    private static boolean hasStoredEntityState(ItemStack stack) {
        if (!stack.hasTag()) return false;
        var tag = stack.getTag();
        return tag.contains(ENTITY_TAG) || tag.contains(TYPE_TAG)
                || (tag.contains(VALID_TAG)
                && (!tag.contains(VALID_TAG, Tag.TAG_BYTE) || tag.getBoolean(VALID_TAG)));
    }

    private static EntityType<?> storedEntityType(ItemStack stack) {
        if (!stack.hasTag()) return null;
        ResourceLocation id = ResourceLocation.tryParse(stack.getTag().getString(TYPE_TAG));
        return id == null ? null : BuiltInRegistries.ENTITY_TYPE.getOptional(id).orElse(null);
    }

    private boolean isUsable(Player player, ItemStack stack) {
        return !player.getCooldowns().isOnCooldown(this) && stack.getDamageValue() < stack.getMaxDamage();
    }
}
