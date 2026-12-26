package dev.prominence.enigmaticaddons.mixin;

import com.aizistral.enigmaticlegacy.helpers.ExperienceHelper;
import com.aizistral.enigmaticlegacy.registries.EnigmaticItems;
import dev.prominence.enigmaticaddons.ForgerCrystal;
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
        if (player != null && ForgerCrystal.isPresent(player)) {
            ItemStack left = inputSlots.getItem(0);
            ItemStack right = inputSlots.getItem(1);
            if (!left.isEmpty() && !right.isEmpty() && left.is(right.getItem())
                    && left.isDamageableItem() && left.getDamageValue() == 0 && right.getDamageValue() == 0
                    && !left.isEnchanted() && !right.isEnchanted()) {
                ItemStack output = left.copy();
                output.addTagElement("Unbreakable", net.minecraft.nbt.ByteTag.valueOf(true));
                output.setRepairCost(output.getBaseRepairCost() + 8);
                cost.set(30);
                resultSlots.setItem(0, output);
                broadcastChanges();
                callback.cancel();
                return;
            }
        }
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

    @Inject(method = "createResult", at = @At("TAIL"))
    private void enigmaticaddons$halveForgerCost(CallbackInfo callback) {
        if (player != null && ForgerCrystal.isPresent(player) && !resultSlots.getItem(0).isEmpty()) {
            int xp = ExperienceHelper.getExperienceForLevel(cost.get() + 1);
            int levels = ExperienceHelper.getLevelForExperience(xp / 2);
            cost.set(Math.max(1, levels));
            broadcastChanges();
        }
    }
}
