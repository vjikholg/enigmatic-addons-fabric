package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.items.generic.ItemBaseCurio;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;

import java.util.UUID;

public final class HellBladeCharm extends ItemBaseCurio {
    private static final UUID ARMOR_ID = UUID.fromString("4b8397f4-d42d-4e16-92d2-d12b0f252887");
    private static final UUID ATTACK_ID = UUID.fromString("9a371679-7976-4955-952a-b1af2ae6ee66");

    public HellBladeCharm() {
        super(getDefaultProperties().rarity(Rarity.UNCOMMON));
    }

    @Override
    public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (entity.level().isClientSide || !(entity instanceof Player)) return;
        setModifier(entity.getAttribute(Attributes.ARMOR),
                new AttributeModifier(ARMOR_ID, "Hell Blade armor penalty", -0.5,
                        AttributeModifier.Operation.MULTIPLY_TOTAL));
        setModifier(entity.getAttribute(Attributes.ATTACK_DAMAGE),
                new AttributeModifier(ATTACK_ID, "Hell Blade damage", 0.5,
                        AttributeModifier.Operation.MULTIPLY_TOTAL));
    }

    @Override
    public void onUnequip(ItemStack stack, SlotReference slot, LivingEntity entity) {
        removeModifier(entity.getAttribute(Attributes.ARMOR), ARMOR_ID);
        removeModifier(entity.getAttribute(Attributes.ATTACK_DAMAGE), ATTACK_ID);
    }

    private static void setModifier(AttributeInstance attribute, AttributeModifier modifier) {
        if (attribute == null) return;
        AttributeModifier old = attribute.getModifier(modifier.getId());
        if (old != null && old.getAmount() != modifier.getAmount()) attribute.removeModifier(modifier.getId());
        if (attribute.getModifier(modifier.getId()) == null) attribute.addTransientModifier(modifier);
    }

    private static void removeModifier(AttributeInstance attribute, UUID id) {
        if (attribute != null) attribute.removeModifier(id);
    }
}
