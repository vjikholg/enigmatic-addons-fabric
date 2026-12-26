package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.items.generic.ItemSpellstoneCurio;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;

import java.util.UUID;

public class LostEngine extends ItemSpellstoneCurio {
    private static final UUID TOUGHNESS_ID = UUID.fromString("52e5e261-03bc-46c7-9e25-20e9357cdcb3");
    private static final UUID KNOCKBACK_ID = UUID.fromString("25347cc2-32c8-47d7-a38b-40d110fdddf7");
    private static final UUID SPEED_ID = UUID.fromString("b198ad06-5a79-4091-9dca-6e857d4fdf72");

    public LostEngine() {
        super(getDefaultProperties().stacksTo(1).rarity(Rarity.RARE).fireResistant());
    }

    @Override
    public int getCooldown(Player player) {
        return 200;
    }

    @Override
    public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (entity.level().isClientSide) return;
        setModifier(entity.getAttribute(Attributes.ARMOR_TOUGHNESS),
                new AttributeModifier(TOUGHNESS_ID, "Lost Engine toughness", 4.0,
                        AttributeModifier.Operation.ADDITION));
        setModifier(entity.getAttribute(Attributes.KNOCKBACK_RESISTANCE),
                new AttributeModifier(KNOCKBACK_ID, "Lost Engine knockback resistance", 0.2,
                        AttributeModifier.Operation.ADDITION));
        setModifier(entity.getAttribute(Attributes.MOVEMENT_SPEED),
                new AttributeModifier(SPEED_ID, "Lost Engine speed", 0.1,
                        AttributeModifier.Operation.MULTIPLY_TOTAL));
    }

    @Override
    public void onUnequip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        remove(entity.getAttribute(Attributes.ARMOR_TOUGHNESS), TOUGHNESS_ID);
        remove(entity.getAttribute(Attributes.KNOCKBACK_RESISTANCE), KNOCKBACK_ID);
        remove(entity.getAttribute(Attributes.MOVEMENT_SPEED), SPEED_ID);
    }

    @Override
    public void triggerActiveAbility(net.minecraft.world.level.Level level, ServerPlayer player, ItemStack stack) {
        if (SuperpositionHandler.hasSpellstoneCooldown(player)) return;
        SuperpositionHandler.setSpellstoneCooldown(player, getCooldown(player));
        player.addEffect(new net.minecraft.world.effect.MobEffectInstance(
                net.minecraft.world.effect.MobEffects.DAMAGE_RESISTANCE, 100, 0));
    }

    private static void setModifier(AttributeInstance attribute, AttributeModifier modifier) {
        if (attribute == null) return;
        if (attribute.getModifier(modifier.getId()) == null) attribute.addTransientModifier(modifier);
    }

    private static void remove(AttributeInstance attribute, UUID id) {
        if (attribute != null) attribute.removeModifier(id);
    }
}
