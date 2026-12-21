package dev.prominence.enigmaticaddons.mixin;

import com.aizistral.enigmaticlegacy.registries.EnigmaticItems;
import dev.prominence.enigmaticaddons.TotemOfMalice;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.AnvilMenu;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.DataSlot;
import net.minecraft.world.inventory.ItemCombinerMenu;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(AnvilMenu.class)
abstract class TotemAnvilMixin extends ItemCombinerMenu {
    @Shadow @Final private DataSlot cost;
    @Shadow private int repairItemCountCost;

    protected TotemAnvilMixin(MenuType<?> type, int id, Inventory inventory, ContainerLevelAccess access) {
        super(type, id, inventory, access);
    }

    @Inject(method = "createResult", at = @At("HEAD"), cancellable = true)
    private void enigmaticaddons$rechargeMaliceTotem(CallbackInfo callback) {
        ItemStack totem = inputSlots.getItem(0);
        if (!totem.is(TotemOfMalice.ITEM) || !inputSlots.getItem(1).is(EnigmaticItems.EVIL_ESSENCE)
                || TotemOfMalice.power(totem) >= TotemOfMalice.maxPower(totem)) {
            return;
        }

        ItemStack output = totem.copyWithCount(1);
        int levels = TotemOfMalice.recharge(output);
        cost.set(levels);
        repairItemCountCost = 1;
        resultSlots.setItem(0, levels >= 40 && !player.getAbilities().instabuild ? ItemStack.EMPTY : output);
        broadcastChanges();
        callback.cancel();
    }
}
