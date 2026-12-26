package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import com.aizistral.enigmaticlegacy.items.generic.ItemSpellstoneCurio;
import com.google.common.collect.HashMultimap;
import com.google.common.collect.Multimap;
import dev.emi.trinkets.api.SlotReference;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;

import java.util.UUID;
import java.util.function.Supplier;

public class LostEngine extends ItemSpellstoneCurio {
    public static final String ENTITY_GRAVITY = "forge:entity_gravity";
    public static final double GRAVITY_MODIFIER = 0.4;
    public static final double SPEED_MODIFIER = 0.1;
    public static final double TOUGHNESS_MODIFIER = 4.0;
    public static final double KNOCKBACK_MODIFIER = 0.2;
    public static final double VULNERABILITY_MODIFIER = 2.5;

    public LostEngine() {
        super(getDefaultProperties().rarity(Rarity.RARE));
        this.immunityList.add(DamageTypes.FALL);
        this.immunityList.add(DamageTypes.EXPLOSION);
        this.immunityList.add(DamageTypes.PLAYER_EXPLOSION);
        this.immunityList.add(DamageTypes.CACTUS);
        this.immunityList.add(DamageTypes.SWEET_BERRY_BUSH);
        Supplier<Float> magicVulnerabilitySupplier = () -> (float) VULNERABILITY_MODIFIER;
        this.resistanceList.put(DamageTypes.MAGIC, magicVulnerabilitySupplier);
        this.resistanceList.put(DamageTypes.WITHER, magicVulnerabilitySupplier);
        this.resistanceList.put(DamageTypes.DRAGON_BREATH, magicVulnerabilitySupplier);
        this.resistanceList.put(DamageTypes.LIGHTNING_BOLT, () -> 2.0F);
    }

    @Override
    public Multimap<Attribute, AttributeModifier> getModifiers(ItemStack stack, SlotReference slot, LivingEntity entity, UUID uuid) {
        Multimap<Attribute, AttributeModifier> attributes = HashMultimap.create();
        // Fabric 1.20.1 has no ForgeMod.ENTITY_GRAVITY attribute; gravity is tracked by the port hook layer.
        attributes.put(Attributes.MOVEMENT_SPEED, new AttributeModifier(
                UUID.fromString("125BF64C-96A5-5940-57B2-96625C975B7C"), "Speed boost", SPEED_MODIFIER,
                AttributeModifier.Operation.MULTIPLY_TOTAL));
        attributes.put(Attributes.ARMOR_TOUGHNESS, new AttributeModifier(
                UUID.fromString("EF576F66-2F15-802E-1A98-37F4A8A2D651"), "Armor Toughness boost", TOUGHNESS_MODIFIER,
                AttributeModifier.Operation.ADDITION));
        attributes.put(Attributes.KNOCKBACK_RESISTANCE, new AttributeModifier(
                UUID.fromString("323423C8-E3F4-0AE3-4833-16F26078A927"), "Knockback Resistance boost", KNOCKBACK_MODIFIER,
                AttributeModifier.Operation.ADDITION));
        return attributes;
    }

    @Override
    public int getCooldown(Player player) {
        return 0;
    }
}
