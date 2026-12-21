package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.boss.enderdragon.EnderDragon;
import net.minecraft.world.entity.monster.*;
import net.minecraft.world.entity.monster.piglin.AbstractPiglin;
import net.minecraft.world.entity.player.Player;

import java.util.UUID;

public final class CurseBoost {
    private static final String TAG = "enigmaticaddons_curse_boost";
    private static final UUID ARMOR = UUID.fromString("d9056c0b-2853-44f1-a9f9-06ee8993e248");
    private static final UUID TOUGHNESS = UUID.fromString("3d36a8ec-41ea-41f7-beb7-7078021639c2");
    private static final UUID ATTACK = UUID.fromString("d5ad5414-b04d-48eb-87ef-e72d26289d72");
    private static final UUID KNOCKBACK = UUID.fromString("b2eb6e73-c1bf-4cb5-b2cf-492a4732033d");

    private CurseBoost() {}

    public static boolean isBoosted(LivingEntity entity) { return entity.getTags().contains(TAG); }

    public static void onEncounter(LivingEntity entity, Player player) {
        if (entity.level().isClientSide || isBoosted(entity) || !(entity instanceof net.minecraft.world.entity.Mob mob)
                || mob.isNoAi() || !SuperpositionHandler.isTheWorthyOne(player)) return;
        entity.addTag(TAG);
        if (entity instanceof Zombie) modifier(entity, Attributes.ARMOR, ARMOR, 5);
        if (entity instanceof Evoker) modifier(entity, Attributes.ARMOR_TOUGHNESS, TOUGHNESS, 8);
        if (entity instanceof EnderDragon || entity instanceof Ravager) modifier(entity, Attributes.ARMOR, ARMOR, 10);
        if (entity instanceof Ravager) modifier(entity, Attributes.ARMOR_TOUGHNESS, TOUGHNESS, 10);
        if (entity instanceof EnderDragon) modifier(entity, Attributes.ATTACK_KNOCKBACK, KNOCKBACK, 0.5);
        if (entity instanceof Blaze || entity instanceof Phantom || entity instanceof AbstractPiglin)
            modifier(entity, Attributes.ATTACK_DAMAGE, ATTACK, 2);
        if (entity instanceof Blaze || entity instanceof Slime) modifier(entity, Attributes.ATTACK_KNOCKBACK, KNOCKBACK, 1);
        if (entity instanceof AbstractPiglin) {
            modifier(entity, Attributes.ARMOR, ARMOR, 8);
            modifier(entity, Attributes.ARMOR_TOUGHNESS, TOUGHNESS, 4);
        }
        if (entity instanceof MagmaCube) {
            modifier(entity, Attributes.ARMOR, ARMOR, 3);
            modifier(entity, Attributes.ARMOR_TOUGHNESS, TOUGHNESS, 4);
        }
        if (entity instanceof Phantom phantom) phantom.setPhantomSize(phantom.getPhantomSize() + 2);
    }

    private static void modifier(LivingEntity entity, Attribute attribute, UUID id, double amount) {
        var instance = entity.getAttribute(attribute);
        if (instance != null && instance.getModifier(id) == null)
            instance.addPermanentModifier(new AttributeModifier(id, "Curse attribute boost", amount, AttributeModifier.Operation.ADDITION));
    }
}
