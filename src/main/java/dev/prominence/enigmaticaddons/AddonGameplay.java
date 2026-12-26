package dev.prominence.enigmaticaddons;

import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.effect.InstantenousMobEffect;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.entity.LivingEntity;
import java.util.UUID;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.enchantment.Enchantment;

public final class AddonGameplay {
    private static final UUID ICHOR_HEALTH = UUID.fromString("c20ade53-f025-4254-8de8-825aba5bc18f");
    public static final MobEffect DRAGON_BREATH = new DragonBreath()
            .addAttributeModifier(Attributes.MOVEMENT_SPEED, "744bf4f9-0647-49a9-9f6c-be42d42faeee", -0.125, AttributeModifier.Operation.MULTIPLY_TOTAL);
    public static final MobEffect FROZEN_HEART = new Effect(MobEffectCategory.BENEFICIAL, 0xabfff1);
    public static final MobEffect PURE_RESISTANCE = new Effect(MobEffectCategory.BENEFICIAL, 0xffbf4b);
    public static final MobEffect ICHOR_CORROSION = new Effect(MobEffectCategory.HARMFUL, 0xce753d)
            .addAttributeModifier(Attributes.ARMOR, "56ea94eb-c5ff-43f6-b4a2-c98b3390b279", -0.1999995, AttributeModifier.Operation.MULTIPLY_TOTAL)
            .addAttributeModifier(Attributes.ARMOR_TOUGHNESS, "a5e421c9-d83a-48d4-a4c9-2f72848419ec", -0.1999995, AttributeModifier.Operation.MULTIPLY_TOTAL)
            .addAttributeModifier(Attributes.KNOCKBACK_RESISTANCE, "89fee955-c75e-4eeb-b4c2-80c4cc636a24", -0.1999995, AttributeModifier.Operation.MULTIPLY_TOTAL);
    public static final MobEffect ICHOR_CURSE = new Effect(MobEffectCategory.NEUTRAL, 0xffbf4b);

    private AddonGameplay() {}

    public static void updateInfectedHealth(LivingEntity entity) {
        var health = entity.getAttribute(Attributes.MAX_HEALTH);
        if (health != null && health.getModifier(ICHOR_HEALTH) == null)
            health.addTransientModifier(new AttributeModifier(ICHOR_HEALTH, "Ichor curse boost", 0.6, AttributeModifier.Operation.MULTIPLY_TOTAL));
    }

    public static void register() {
        ServerTickEvents.END_SERVER_TICK.register(server ->
                server.getPlayerList().getPlayers().forEach(AddonPotion::tickCosmicCooldown));
        ServerTickEvents.END_SERVER_TICK.register(server ->
                server.getPlayerList().getPlayers().forEach(player -> {
                    if (SuperpositionHandler.hasCurio(player, EnigmaticAddons.LOST_ENGINE)
                            && player.tickCount % 3 == 0) {
                        player.getCooldowns().tick();
                    }
                    if (SuperpositionHandler.hasCurio(player, EnigmaticAddons.SANGUINARY_HANDBOOK)
                            && player.tickCount % 20 == 0) {
                        player.level().getEntitiesOfClass(LivingEntity.class, player.getBoundingBox().inflate(48.0),
                                entity -> entity instanceof net.minecraft.world.entity.OwnableEntity ownable
                                        && ownable.getOwner() == player)
                                .forEach(pet -> pet.getAttributes()
                                        .addTransientAttributeModifiers(SanguinaryHandbook.createAttributeMap(player)));
                    }
                }));
        ServerLivingEntityEvents.AFTER_DEATH.register((victim, source) -> {
            if (victim instanceof Monster && source.getEntity() instanceof LivingEntity attacker) {
                var stack = SuperpositionHandler.getCurioStack(attacker, EnigmaticAddons.HUNTER_SCROLL);
                if (stack != null && !stack.isEmpty()) HunterScroll.recordKill(stack, victim);
            }
        });
        ServerEntityEvents.ENTITY_LOAD.register((entity, level) -> {
            if (entity instanceof Mob mob) CurseGoals.install(mob);
        });
        effect("dragon_breath", DRAGON_BREATH);
        effect("frozen_heart", FROZEN_HEART);
        effect("pure_resistance", PURE_RESISTANCE);
        effect("ichor_corrosion", ICHOR_CORROSION);
        effect("ichor_curse", ICHOR_CURSE);
        FrostEnchantment.register();
    }

    private static void effect(String name, MobEffect effect) {
        Registry.register(BuiltInRegistries.MOB_EFFECT, new ResourceLocation(EnigmaticAddons.MOD_ID, name), effect);
    }

    private static final class Effect extends MobEffect {
        private Effect(MobEffectCategory category, int color) {
            super(category, color);
        }
    }

    private static final class DragonBreath extends InstantenousMobEffect {
        private DragonBreath() {
            super(MobEffectCategory.BENEFICIAL, 0xdf61ff);
        }

        @Override
        public void applyInstantenousEffect(Entity source, Entity owner, LivingEntity target, int amplifier, double multiplier) {
            float damage = (int) (multiplier * (4 << amplifier) + 0.5);
            if (owner == target) return;
            target.hurt(source == null ? target.damageSources().dragonBreath() : target.damageSources().indirectMagic(source, owner), damage);
            target.setDeltaMovement(Vec3.ZERO);
            target.hasImpulse = true;
        }
    }
}
