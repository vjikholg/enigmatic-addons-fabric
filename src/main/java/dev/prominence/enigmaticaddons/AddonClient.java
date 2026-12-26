package dev.prominence.enigmaticaddons;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.minecraft.client.renderer.entity.NoopRenderer;
import net.minecraft.client.renderer.entity.VexRenderer;
import net.minecraft.client.renderer.entity.ThrownItemRenderer;
import dev.prominence.enigmaticaddons.entities.SoulFlameBall;

public final class AddonClient implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        EntityRendererRegistry.register(AddonDragonBow.ARROW, NoopRenderer::new);
        EntityRendererRegistry.register(IchorSprite.TYPE, VexRenderer::new);
        EntityRendererRegistry.register(CobwebBall.TYPE, context -> new ThrownItemRenderer<>(context, 1.0F, true));
        EntityRendererRegistry.register(SoulFlameBall.TYPE, context -> new ThrownItemRenderer<>(context, 0.5F, true));
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            var player = client.player;
            ChaosElytra.clientTick(player, client.options.keyJump.isDown());
        });
    }
}
