package dev.prominence.enigmaticaddons;

import com.aizistral.enigmaticlegacy.registries.EnigmaticItems;
import net.minecraft.core.NonNullList;
import net.minecraft.core.Registry;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.inventory.CraftingContainer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.SplashPotionItem;
import net.minecraft.world.item.alchemy.PotionUtils;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.effect.MobEffectInstance;
import com.aizistral.enigmaticlegacy.helpers.PotionHelper;
import com.aizistral.enigmaticlegacy.items.UltimatePotionSplash;

import java.util.ArrayList;
import java.util.List;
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

    private static final SimpleCraftingRecipeSerializer<Primeval> PRIMEVAL_RECIPE =
            new SimpleCraftingRecipeSerializer<>(Primeval::new);
    private static final SimpleCraftingRecipeSerializer<DragonBrewing> DRAGON_BREWING_RECIPE =
            new SimpleCraftingRecipeSerializer<>(DragonBrewing::new);

    private AddonCrafting() {}

    static void register() {
        AddonDragonBow.register();
        TotemOfMalice.register();
        Registry.register(BuiltInRegistries.RECIPE_SERIALIZER, id("primeval_cube"), PRIMEVAL_RECIPE);
        Registry.register(BuiltInRegistries.RECIPE_SERIALIZER, id("dragon_bow_brewing"), DRAGON_BREWING_RECIPE);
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

    private static final class Primeval extends CustomRecipe {
        private Primeval(ResourceLocation id, CraftingBookCategory category) {
            super(id, category);
        }

        @Override
        public boolean matches(CraftingContainer grid, Level level) {
            return !createCube(grid).isEmpty();
        }

        @Override
        public ItemStack assemble(CraftingContainer grid, RegistryAccess registries) {
            return createCube(grid);
        }

        private static ItemStack createCube(CraftingContainer grid) {
            int stones = 0;
            int gold = 0;
            int earth = 0;
            int sea = 0;
            ItemStack cube = BuiltInRegistries.ITEM.getOptional(id("primeval_cube"))
                    .map(item -> item.getDefaultInstance()).orElse(ItemStack.EMPTY);
            if (cube.isEmpty()) {
                return cube;
            }
            for (int slot = 0; slot < grid.getContainerSize(); slot++) {
                ItemStack stack = grid.getItem(slot);
                if (EnigmaticItems.SPELLSTONES.contains(stack.getItem())) {
                    stones++;
                    cube.getOrCreateTag().putBoolean(stack.getDescriptionId(), true);
                } else if (stack.is(Items.GOLD_BLOCK)) {
                    gold++;
                } else if (stack.is(Items.HEART_OF_THE_SEA)) {
                    sea++;
                } else if (stack.is(EnigmaticItems.EARTH_HEART)) {
                    earth++;
                } else if (!stack.isEmpty()) {
                    return ItemStack.EMPTY;
                }
            }
            return stones == 6 && gold == 1 && earth == 1 && sea == 1 ? cube : ItemStack.EMPTY;
        }

        @Override
        public boolean canCraftInDimensions(int width, int height) {
            return width * height >= 9;
        }

        @Override
        public RecipeSerializer<?> getSerializer() {
            return PRIMEVAL_RECIPE;
        }
    }

    private static final class DragonBrewing extends CustomRecipe {
        private DragonBrewing(ResourceLocation id, CraftingBookCategory category) {
            super(id, category);
        }

        @Override
        public boolean matches(CraftingContainer grid, Level level) {
            return !brew(grid).isEmpty();
        }

        @Override
        public ItemStack assemble(CraftingContainer grid, RegistryAccess registries) {
            return brew(grid);
        }

        private static ItemStack brew(CraftingContainer grid) {
            ItemStack bow = ItemStack.EMPTY;
            boolean water = false;
            int potions = 0;
            List<MobEffectInstance> added = new ArrayList<>();
            for (int slot = 0; slot < grid.getContainerSize(); slot++) {
                ItemStack stack = grid.getItem(slot);
                if (stack.is(AddonDragonBow.ITEM) && bow.isEmpty()) {
                    bow = stack;
                } else if (stack.getItem() instanceof SplashPotionItem) {
                    potions++;
                    water |= PotionUtils.getPotion(stack) == Potions.WATER;
                    added.addAll(PotionUtils.getPotion(stack).getEffects());
                } else if (stack.getItem() instanceof UltimatePotionSplash) {
                    potions++;
                    added.addAll(PotionHelper.getEffects(stack));
                } else if (!stack.isEmpty()) {
                    return ItemStack.EMPTY;
                }
            }
            if (bow.isEmpty() || potions > AddonDragonBow.MAX_EFFECTS || (!water && added.isEmpty())) {
                return ItemStack.EMPTY;
            }

            ItemStack result = bow.copyWithCount(1);
            result.removeTagKey(AddonDragonBow.EFFECTS_TAG);
            if (!water) {
                List<MobEffectInstance> effects = new ArrayList<>(PotionUtils.getCustomEffects(bow));
                effects.addAll(added);
                PotionUtils.setCustomEffects(result, effects.subList(
                        Math.max(0, effects.size() - AddonDragonBow.MAX_EFFECTS), effects.size()));
            }
            return result;
        }

        @Override
        public boolean canCraftInDimensions(int width, int height) {
            return width * height >= 2;
        }

        @Override
        public RecipeSerializer<?> getSerializer() {
            return DRAGON_BREWING_RECIPE;
        }
    }
}
