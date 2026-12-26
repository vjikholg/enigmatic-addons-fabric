package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.items.generic.ItemSpellstoneCurio;
import dev.emi.trinkets.api.SlotReference;
import dev.prominence.enigmaticaddons.entities.SoulFlameBall;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.Level;

public final class IllusionLantern extends ItemSpellstoneCurio {
    private static final ResourceKey<DamageType> EVIL_CURSE = ResourceKey.create(
            Registries.DAMAGE_TYPE, new ResourceLocation(EnigmaticAddons.MOD_ID, "evil_curse"));

    public IllusionLantern() {
        super(getDefaultProperties().rarity(Rarity.RARE).fireResistant());
    }

    @Override
    public void tick(ItemStack stack, SlotReference slot, LivingEntity entity) {
        if (!(entity instanceof ServerPlayer player)) return;
        if (player.tickCount % 60 == 0) {
            long count = player.level().getEntitiesOfClass(SoulFlameBall.class,
                    player.getBoundingBox().inflate(12.0),
                    ball -> ball.getOwner() == player).size();
            if (count < 5) {
                SoulFlameBall ball = new SoulFlameBall(player.level(), player);
                ball.setOrbitIndex((int) count);
                player.level().addFreshEntity(ball);
            }
        }
        if (player.tickCount % 20 == 0 && !(player.isCreative() || player.isSpectator())) {
            Level level = player.level();
            if (brightness(level, player.blockPosition()) > 12) {
                DamageSource curse = new DamageSource(level.registryAccess()
                        .registryOrThrow(Registries.DAMAGE_TYPE).getHolderOrThrow(EVIL_CURSE));
                player.hurt(curse, player.getMaxHealth() / 8.0F);
            }
        }
    }

    private static int brightness(Level level, BlockPos pos) {
        float time = level.getTimeOfDay(0.0F);
        int sky = level.getLightEngine().getRawBrightness(pos, 0);
        int block = level.getLightEngine().getRawBrightness(pos, 15);
        if (level.dimensionType().hasSkyLight() && (time < 0.25F || time > 0.75F)) {
            double modifier = Math.abs(time - 0.5) * 2 - (level.isRainingAt(pos) ? 0.2 : 0);
            if (block < sky) sky = Mth.floor(sky * Math.sqrt(Math.max(0, modifier)));
            return Math.max(block, sky);
        }
        return block;
    }
}
