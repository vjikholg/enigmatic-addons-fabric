package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.registries.EnigmaticItems;
import net.minecraft.core.NonNullList;
import net.minecraft.core.Registry;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.inventory.CraftingContainer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.CraftingBookCategory;
import net.minecraft.world.item.crafting.CustomRecipe;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.SimpleCraftingRecipeSerializer;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.Level;

public final class AddonCrafting {
    private static final ResourceLocation BLESS = id("the_bless");
    private static final ResourceLocation AMPLIFIER = id("bless_amplifier");
    private static final SimpleCraftingRecipeSerializer<Repentance> REPENTANCE_RECIPE =
            new SimpleCraftingRecipeSerializer<>(Repentance::new);
    private static final SimpleCraftingRecipeSerializer<Amplifying> AMPLIFYING_RECIPE =
            new SimpleCraftingRecipeSerializer<>(Amplifying::new);

    private AddonCrafting() {}

    static void register() {
        Registry.register(BuiltInRegistries.RECIPE_SERIALIZER, id("the_repentance"), REPENTANCE_RECIPE);
        Registry.register(BuiltInRegistries.RECIPE_SERIALIZER, id("enchantment_amplifying"), AMPLIFYING_RECIPE);
    }

    private static ResourceLocation id(String path) {
        return new ResourceLocation("enigmaticaddons", path);
    }

    private static boolean is(ItemStack stack, ResourceLocation itemId) {
        return !stack.isEmpty() && BuiltInRegistries.ITEM.getKey(stack.getItem()).equals(itemId);
    }

    private static final class Repentance extends CustomRecipe {
        private Repentance(ResourceLocation id, CraftingBookCategory category) {
            super(id, category);
        }

        @Override
        public boolean matches(CraftingContainer grid, Level level) {
            int crystals = 0;
            int books = 0;
            for (int slot = 0; slot < grid.getContainerSize(); slot++) {
                ItemStack stack = grid.getItem(slot);
                if (stack.is(EnigmaticItems.SOUL_CRYSTAL)) {
                    crystals++;
                } else if (is(stack, BLESS)) {
                    books++;
                } else if (!stack.isEmpty()) {
                    return false;
                }
            }
            return crystals >= 4 && books == 1 && BuiltInRegistries.ITEM.containsKey(id("the_repentance"));
        }

        @Override
        public ItemStack assemble(CraftingContainer grid, RegistryAccess registries) {
            return BuiltInRegistries.ITEM.getOptional(id("the_repentance"))
                    .map(item -> item.getDefaultInstance()).orElse(ItemStack.EMPTY);
        }

        @Override
        public NonNullList<ItemStack> getRemainingItems(CraftingContainer grid) {
            NonNullList<ItemStack> remaining = NonNullList.withSize(grid.getContainerSize(), ItemStack.EMPTY);
            for (int slot = 0; slot < grid.getContainerSize(); slot++) {
                ItemStack stack = grid.getItem(slot);
                if (stack.is(EnigmaticItems.SOUL_CRYSTAL)) {
                    remaining.set(slot, stack.copyWithCount(1));
                }
            }
            return remaining;
        }

        @Override
        public boolean canCraftInDimensions(int width, int height) {
            return width * height >= 5;
        }

        @Override
        public RecipeSerializer<?> getSerializer() {
            return REPENTANCE_RECIPE;
        }
    }

    private static final class Amplifying extends CustomRecipe {
        private Amplifying(ResourceLocation id, CraftingBookCategory category) {
            super(id, category);
        }

        @Override
        public boolean matches(CraftingContainer grid, Level level) {
            return !amplify(grid).isEmpty();
        }

        @Override
        public ItemStack assemble(CraftingContainer grid, RegistryAccess registries) {
            return amplify(grid);
        }

        private static ItemStack amplify(CraftingContainer grid) {
            ItemStack target = ItemStack.EMPTY;
            int amplifiers = 0;
            for (int slot = 0; slot < grid.getContainerSize(); slot++) {
                ItemStack stack = grid.getItem(slot);
                if (is(stack, AMPLIFIER)) {
                    amplifiers++;
                } else if (!stack.isEmpty()) {
                    if (!target.isEmpty()) {
                        return ItemStack.EMPTY;
                    }
                    target = stack;
                }
            }
            if (amplifiers != 1 || !target.isEnchanted()) {
                return ItemStack.EMPTY;
            }
            var enchantments = EnchantmentHelper.getEnchantments(target);
            boolean changed = false;
            for (var entry : enchantments.entrySet()) {
                int maxLevel = entry.getKey().getMaxLevel();
                int level = entry.getValue();
                int limit = (maxLevel * 3 + 1) / 2;
                if (maxLevel > 1 && level < limit) {
                    entry.setValue(Math.min(level * 2, limit));
                    changed = true;
                }
            }
            if (!changed) {
                return ItemStack.EMPTY;
            }
            ItemStack result = target.copyWithCount(1);
            EnchantmentHelper.setEnchantments(enchantments, result);
            return result;
        }

        @Override
        public NonNullList<ItemStack> getRemainingItems(CraftingContainer grid) {
            return NonNullList.withSize(grid.getContainerSize(), ItemStack.EMPTY);
        }

        @Override
        public boolean canCraftInDimensions(int width, int height) {
            return width * height >= 2;
        }

        @Override
        public RecipeSerializer<?> getSerializer() {
            return AMPLIFYING_RECIPE;
        }
    }
}
