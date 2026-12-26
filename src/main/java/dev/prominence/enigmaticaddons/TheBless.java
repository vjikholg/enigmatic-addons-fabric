package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.api.items.ICursed;
import com.aizistral.enigmaticlegacy.entities.PermanentItemEntity;
import com.aizistral.enigmaticlegacy.handlers.SoulArchive;
import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.helpers.ItemLoreHelper;
import com.aizistral.enigmaticlegacy.items.SoulCrystal;
import com.aizistral.enigmaticlegacy.items.TheAcknowledgment;
import com.aizistral.enigmaticlegacy.registries.EnigmaticItems;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.UseAnim;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;

import java.util.List;

public class TheBless extends TheAcknowledgment implements ICursed, IBlessed {
    // Upstream config keys: AttackDamage, AttackSpeed, InvulnerableTime.
    public static final double ATTACK_DAMAGE = 6.0;
    public static final double ATTACK_SPEED = -1.6;
    public static final int INVULNERABLE_TIME = 40;

    public TheBless() {
        super(getDefaultProperties().rarity(Rarity.EPIC).stacksTo(1).fireResistant(),
                "the_bless", ATTACK_DAMAGE, ATTACK_SPEED);
        this.setAllowAllEnchantments(true);
    }

    public static boolean hasBlessRing(ServerPlayer player) {
        return SuperpositionHandler.hasCurio(player, EnigmaticAddons.BLESS_RING);
    }

    public static boolean hasBrokenRing(ServerPlayer player) {
        return SuperpositionHandler.hasCurio(player, EnigmaticAddons.BROKEN_RING);
    }

    @Override
    public void appendHoverText(ItemStack stack, Level world, List<Component> list, TooltipFlag flag) {
        if (Screen.hasShiftDown()) {
            if (ClientPlayerUtil.testPlayer(SuperAddonHandler::isOKOne)) {
                ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.theTwist4");
                ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.theTwist5");
                ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.void");
            }
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.theBless3");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.theBless4");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.theBless5");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.theBless6");
        } else {
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.theBless1");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticaddons.theBless2");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.void");
            ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.holdShift");
        }
        ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.void");
        ItemLoreHelper.indicateCursedOnesOnly(list);
        if (stack.isEnchanted()) ItemLoreHelper.addLocalizedString(list, "tooltip.enigmaticlegacy.void");
    }

    @Override
    public boolean hurtEnemy(ItemStack stack, LivingEntity target, LivingEntity attacker) {
        target.setSecondsOnFire(10);
        if (attacker.getRandom().nextInt(5) == 0) {
            target.addEffect(new MobEffectInstance(AddonGameplay.ICHOR_CORROSION, 100), attacker);
            target.playSound(SoundEvents.TRIDENT_HIT, 0.5F, 0.1F);
        }
        List<MobEffectInstance> effects = target.getActiveEffects().stream().toList();
        for (MobEffectInstance effect : effects) {
            if (effect.getEffect().isBeneficial()) target.removeEffect(effect.getEffect());
        }
        return super.hurtEnemy(stack, target, attacker);
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level world, Player player, InteractionHand hand) {
        if (SuperpositionHandler.hasCurio(player, EnigmaticAddons.BROKEN_RING)) {
            List<PermanentItemEntity> entities = world.getEntitiesOfClass(PermanentItemEntity.class,
                    player.getBoundingBox().inflate(4));
            if (entities.isEmpty()) return InteractionResultHolder.pass(player.getItemInHand(hand));
            for (PermanentItemEntity entity : entities) {
                ItemStack stack = entity.getItem();
                if (stack.getItem() instanceof SoulCrystal && player.getUUID().equals(entity.getOwnerId())) {
                    if (!player.addItem(EnigmaticItems.SOUL_CRYSTAL.getDefaultInstance())) {
                        Block.popResource(world, player.blockPosition(), EnigmaticItems.SOUL_CRYSTAL.getDefaultInstance());
                    }
                    SoulArchive.getInstance().removeItem(entity);
                    entity.discard();
                    stack.setCount(0);
                }
            }
            return InteractionResultHolder.sidedSuccess(player.getItemInHand(hand), world.isClientSide);
        } else if (!SuperAddonHandler.isOKOne(player)) {
            return InteractionResultHolder.pass(player.getItemInHand(hand));
        } else {
            if (hand == InteractionHand.MAIN_HAND) {
                ItemStack offhandStack = player.getOffhandItem();
                if (offhandStack != null && offhandStack.getItem().getUseAnimation(offhandStack) == UseAnim.BLOCK) {
                    return InteractionResultHolder.pass(player.getItemInHand(hand));
                }
            }
            return super.use(world, player, hand);
        }
    }
}
