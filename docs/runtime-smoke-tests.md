# Runtime smoke tests

Run these in a disposable test world with the local Fabric port and its required
mods loaded. The command requires operator permission and restores the player's
existing Cosmic Potion cooldown after its test.

1. Run `/enigmaticaddons selftest`. Expected: one pass chat line. It checks
   the restored registry ids, Trinkets registration, and the cooldown transition
   `2 -> 1 -> 0`. The server command does not check client textures; inspect
   those separately in step 7.
2. In a test world, give yourself `enigmaticaddons:astral_potion` and a
   long-duration effect. Drink it once. Expected: the effect duration is
   extended and the cooldown starts at 2400 ticks.
3. Observe the `CosmicPotion` persistent value during play (or rerun the
   self-test between observations). Expected: it falls by three per server tick
   while the player has no active effects, or one per tick while effects remain;
   it reaches zero and the next Astral Potion use follows the ready path rather
   than clearing effects.
4. Compare quartz ring, adventure charm, despair insignia, and explorer scroll
   against upstream in a client world: record attributes before/after equip and
   after removal, then test their special conditions. Baseline port modifiers
   are Quartz Ring: +2 armor/+1.5 luck; Adventure Charm: +2 attack damage/+10%
   attack speed; Explorer Scroll: +8% base movement speed; Despair Insignia:
   +4 attack damage/+16% attack speed/+5% movement speed/−5% knockback
    resistance. The source parity suite checks the upstream conditional luck,
    slot/equip rules, fall reduction, loot marker, and rarity/resistance behavior.
    Verify each listed behavior in a live client before claiming runtime parity.
5. In a hardcore test world as the Cursed One, equip the legacy Desolation Ring,
   use a Bless Stone marked for hardcore, and check the equipped slot. Expected:
   the legacy ring is replaced by the add-on Bless Ring and the activation
   effects occur once.
6. Kill a monster while wearing the Hunter Scroll. Expected: its saved kill
   counter increases once and the species list includes that mob type.
7. Reload resources and inspect the earth promise, pearl, hellblade, lost
   engine, repentance, and thunder scroll item icons. Expected: no missing
   texture warnings or purple/black missing-texture icons.
8. For the Soul Flame Ball client lifecycle, launch a client world with the
   mod and required dependencies, equip the Illusion Lantern, and wait at least
   60 ticks. Expected: up to five soul flame balls appear around the player,
   display the item renderer and soul-fire particle trail, and remain visible
   while orbiting. Cause the player to damage a nearby mob; expected: a ball
   homes toward the mob and disappears on impact. Also test leaving the world
   and reconnecting while balls are active; expected: no client crash or
   permanently visible projectile. The renderer is registered in the
   `AddonClient` client entrypoint via Fabric's `EntityRendererRegistry`, while
   the entity type is registered by the common `EnigmaticAddons` initializer.
   `SoulFlameBall.tick()` runs its combat, lifetime, and removal decisions on
   the server only; the client tick is limited to particles and normal entity
   interpolation. This avoids client-side removal based on an unsynchronized
   lifetime counter. A live client run is still required to verify rendering
    and tracking behavior; compile success alone does not prove runtime visuals.
9. Give yourself two `enigmaticaddons:extradimensional_scepter` stacks in
   separate hands or inventory slots. Sneak-use one while it is off cooldown.
   Expected: it switches from transport mode to combat mode and plays the
   enabled feedback; its tooltip/state should remain combat mode after moving
   it between slots and saving/reloading the world. Sneak-use it again and
   confirm it returns to transport mode with the disabled feedback. Verify the
    second stack remains in its original mode throughout. While the first scepter
    is on cooldown or fully broken, sneak-use must not change its mode. This
    matches upstream's per-stack `CombatMode` tag and its valid-scepter gate.
    Fabric currently uses the vanilla beacon activate/deactivate sounds in place
    of upstream's Enigmatic Legacy charged sounds; the switching condition and
    persistence are otherwise equivalent.
10. In a disposable world, use a transport-mode scepter on a living non-player
    target whose health is less than 2.5 times the player's health. Expected:
    the target disappears and that scepter stores one entity. Try a second
    capture with the occupied scepter: it must fail and the second target must
    remain present. Try a player target or a target above the health threshold:
    capture must fail without changing either entity or stored payload. Place
    the stored entity with the scepter on the top face of a block: expected one
    restored entity and an empty scepter. Confirm the stack still contains its
    payload if release is rejected (wrong face, combat mode, cooldown, broken
    item, or invalid stored entity type). The implementation only clears stored
    data after `addFreshEntity` reports success; a failed spawn therefore keeps
    the only serialized copy. Repeat after saving/reloading to verify payload
    persistence. A live server run is needed to validate entity-specific NBT
    restoration and spawn rejection behavior.
11. In a disposable world, switch a usable scepter to combat mode and hold use
    while aiming at a non-player living target with less than five times the
    user's health. Expected: the beam acquires the target only when unobstructed;
    a creative-mode user may target any non-player living entity regardless of
    this health ratio, matching upstream's `validTarget` rule. Its
    `ExtradimensionCounter` increases on the server and the target receives the
    upstream quarter-attack-damage out-of-world hit after the stored charge
    crosses half of `max(floor(target health * 20), 200)`. Aim at a player, a
    target at or above the health ratio as a non-creative user, and through an
    occluding block; none should be affected. Check that target counter and
    health do not change from a client-only action. Releasing early should
    consume `elapsed / 8` durability and apply the partial-use cooldown; holding
    to completion should consume `100 / 8` durability and apply the overheat
    cooldown (150 ticks by default for survival, 20 ticks for creative). A
    runtime server/client test is still required to verify beam tracking and
    damage-source behavior.
    These targeting, charge, damage, and use-cost rules are evidenced by the
    upstream `ExtradimensionalScepter.onUseTick`, `releaseUsing`,
    `finishUsingItem`, and `getUseDuration` implementations. After applying
    charge, wait a server tick with a non-overcharged target and confirm its
    `ExtradimensionCounter` decays by
    `max(1, ceil(max(floor(health * 20), 200)^0.3))` per tick, reaching removal
    of the counter tag at zero. The port runs this decay from the existing
    `LivingEntity.tick` HEAD mixin injection; malformed or conflicting counter
    tags fail closed and are not rewritten.
    When the counter rises above the threshold, the server converts up to five
    nearby eligible non-player targets (highest health first) and the charged
    non-player target into temporary `PermanentItemEntity` locks. Player targets
    fail closed and are left intact. Candidates must be
    attackable and below 1.4 times the charged target's health; passengers and
    vehicles are skipped because their full riding state is not serialized.
    Each lock stores the entity payload in an Extradimensional Eye and expires
    after `floor(sqrt(threshold - 200) * 4) + 120` ticks. At expiry, the entity
    is restored with severe weakness and a small out-of-world hit. Verify that a
    failed lock insertion leaves the source entity intact, and that a failed
    restore leaves the lock and payload intact. A live server run is still
    required to verify entity-specific NBT restoration and insertion rejection.
12. Equip the Illusion Lantern as a non-creative, non-spectator player in a
    disposable world. Its soul flame balls should continue spawning every 60
    ticks (up to five), and its brightness curse should still deal damage every
    20 ticks in bright conditions. It must not remove flowers, plants, fluids,
    block entities, or any other blocks. The upstream lantern's nearby-block
    destruction is intentionally disabled in this Fabric port: Fabric 1.20.1
    exposes no generic claim/protection authorization API, and its normal player
    break callbacks are not reliably invoked by direct `Level.destroyBlock`
    calls. Therefore claims cannot be safely honored for this effect. This
    safety difference is intentional until a specific protection integration
    can authorize each affected position. The 11×11×11 scan has also been
    removed, avoiding its 1,331-position-per-second cost. Creative and spectator
     players remain exempt from curse damage. For projectile behavior, spawn a
     hostile mob that is actively targeting the wearer: balls should orbit first,
     then launch toward that mob and disappear on entity impact. A mob not
     targeting the wearer should not draw a ball away from orbit. Confirm the
     ball never hits its owner, and test owner death or moving more than 10 blocks
     away while balls are orbiting; those balls should be removed. Projectile
     creation, target selection, collision damage, and removal are server-only;
     clients receive tracked entity state and particles, so no duplicate client
     projectiles should appear. This live test is still required to validate
     entity tracking and impact behavior. The original Forge projectile also
     increased its damage using per-target `IllusionSoulLevel` persistent data.
     The port now stores the equivalent per-target level as the persistent
     Fabric entity attachment `enigmaticaddons:illusion_soul_level` on the
     struck `LivingEntity`; damage is `min(2 + level, 0.75 * owner max health)`.
     The level increments only after an accepted `hurt` call, is clamped at
     `Integer.MAX_VALUE`, and the port does not reset `invulnerableTime`, so the
     upstream invulnerability bypass is intentionally omitted. The owner is
     still excluded. Runtime save/load and damage progression still require a
     live server test.
13. In a disposable world, let a soul flame ball fire at a mob actively
    targeting its owner, then unload and reload the ball's chunk while the
    target and owner remain alive. Expected: the ball resumes its fired state
    and continues toward its saved target instead of returning to orbit or
    selecting a new target. Repeat with the saved target dead or unavailable:
    the ball should discard safely. Unload/reload with the owner gone or dead:
    the ball should also discard. Legacy saves without a `Fired` tag should
    retain compatibility: a saved `Target` means fired, while no `Target` means
    orbiting. Runtime entity unload/reload behavior still requires a live test.
     For an equipped Illusion Lantern, an otherwise eligible accepted hit is
     shared among living entities in the wearer's 8-block inflated bounding box.
     Upstream `IllusionLantern.onDamage` (`G:/projects/enigmatic-addons-upstream-reference/src/main/java/auviotre/enigmatic/addon/contents/items/IllusionLantern.java`,
     lines 153-172) excludes the wearer, source attacker, allies, pets owned by
     the wearer, and entities wearing another Illusion Lantern. Its `BYPASS_SET`
     (lines 55-61) disables sharing for damage tagged as bypassing invulnerability,
     resistance, armor, enchantments, or effects. For N eligible recipients and
     post-mitigation health damage A, the port uses the upstream split:
     each recipient is hurt for `A*N/(N+1)^2` by player-owned magic damage, and
     the wearer takes `A*(2*N+1)/(N+1)^2`. The local official-mapped 1.20.1
     `LivingEntity.actuallyHurt` bytecode checks invulnerability, applies armor
     and magic mitigation, accounts for absorption, returns on zero health
     damage, then records combat damage and subtracts health. The mixin applies
     the split at the `recordDamage` call, after absorption accounting and
     before both combat recording and health subtraction; thus the original
     `hurt` rejection path remains in front of the split. A recursion guard
     protects recipient damage calls. This is source/bytecode-level evidence
     only; verify recipient mitigation, absorption, shield/invulnerability
     rejection, and damage-tag exclusions in a live server before claiming
     runtime parity.
14. On a disposable server, test an attacker wearing the Night Scroll while
     cursed and an attacker wearing the Scorched Charm against a burning target.
     Record target health before/after each accepted hit and compare the attacker's
     healing with the target's actual health loss (Night Scroll: 8% times scroll
     strength; Scorched Charm: 20%). Repeat with armor so incoming damage differs
     from health lost; lifesteal must use health lost, not the original hurt
     argument. A rejected/invulnerable hit must not heal or apply the poison
     after-effect. Hits fully absorbed without health loss should not cause
     health-loss-scaled effects. This test is grounded in upstream
     `AddonEventHandler` lines 906-923, where these lifesteal effects scale from
     `LivingDamageEvent.getAmount()`. The port now measures each server-side
     `hurt` call by capturing the victim's health at `HEAD` and popping it from a
     per-thread stack at `RETURN`, so nested/reentrant hurts cannot clobber each
     other. The lifesteal and poison effects use the accepted call's clamped,
     nonnegative health delta (`max(0, healthBefore - healthAfter)`) rather than
     the original `hurt` argument; rejected hits and fully absorbed hits with no
     health loss return early. Illusion Lantern sharing uses the
     `LivingEntity.actuallyHurt` integration described in test 13; its damage
     split, recipient mitigation, absorption, and rejection behavior still
     require live-server verification.

15. As the Worthy One, while wearing a usable Chaos Elytra, crouch-fly near a
    mob or ally. The existing sprint-boost and durability loss should continue.
    While fall-flying, hold jump to activate the Elytra boost: the client sends
    the dependency's `PacketUpdateElytraBoosting`, the server reads
    `TransientPlayerData.isElytraBoosting()`, applies the boost, and consumes one
    durability every six flight ticks. Releasing jump, stopping flight, or
    removing/breaking the trinket must clear or stop the boost. A boost-active
    fall cancels ordinary fall damage, but its impact only runs when the player
    is Worthy, the Elytra remains usable, `flyingTick > 36`, the view-vector
    y-component is below -0.95, the 500-tick cooldown is ready, and the
    surrounding space check passes. The impact uses range `3.5 + saved movement
    length`, damage `attack damage * 1.6^abs(saved vertical speed)`, and knocks
    nearby living entities away. Falls without the server-validated boost do not
    cancel fall damage or trigger an impact. The upstream advancement-specific
    kill-count trigger is not represented in this Fabric port. A live client
    plus dedicated-server test is still required to verify boost synchronization,
    fall cancellation, impact, cooldown, and entity tracking.

15a. Equip the Chaos Elytra in its Trinkets slot (chest/back) with the vanilla
     chest armor slot empty and no vanilla elytra anywhere on the player.
     Confirm that a non-Worthy-One player cannot begin or sustain flight with
     this trinket. As the Worthy One, jump while airborne and press jump to
     glide. Expected: the client sends the
     normal `START_FALL_FLYING` command and the server accepts it, so the
     player enters and sustains vanilla fall-flying without chest-slot equipment
     or a second elytra. The trinket must not start flight while grounded, in
     water, under Levitation, or while already fall-flying, and removing or
     breaking the trinket mid-flight must end flight on the next server tick so
     the client is corrected. While gliding with a usable Chaos Elytra, the
     server should damage the trinket every 20 flight ticks and emit the elytra
     glide event every 10 flight ticks (matching vanilla/upstream timing). This
     path uses Fabric API's supported `EntityElytraEvents.CUSTOM` hook from the
     bundled fabric-entity-events-v1 module, which integrates with vanilla's
     own start and sustained-flight checks; no add-on mixin or chest-slot
     mutation is involved. A live client plus dedicated-server test is still
     required: only source-level checks and `compileJava` have been run.

16. In a disposable client world, exercise the combat trinkets against the
    upstream behavior, not just their current port source. For the Hunter Scroll,
    kill two monsters of the same type and one of a new type while wearing it:
    the count should rise for each monster kill, while the species multiplier
    should count distinct types; killing a non-monster must not update either
    value. For Night Scroll, test the Cursed One and Blessed One in darkness,
    full brightness, and Darkness effect conditions; record attack damage,
    received damage, and healing on an accepted hit. For Bless/Broken Rings,
    verify cursed/blessed equip exclusions, bound unequip behavior, betrayal
    progression, and replacement at the duration limit. For Revival Leaf,
    test Wither/fire/projectile damage, poison removal and application, healing,
    crop growth, active-ability XP/cooldown, and its upstream flight/nearby
    poisoned-entity bookkeeping. For Scorched Charm, check its upstream EPIC,
    fire-resistant item properties, cursed/blessed equip restriction, fire
    immunity chance (doubled in lava), and lava movement/healing. For Thunder
    Scroll, test its cursed/blessed equip restriction, lightning handling, and
    its upstream sword-sweep/armor-dependent damage behavior rather than
    assuming the port's thunderstorm speed/strength modifiers are equivalent.
     The source parity suite covers Scorched Charm's upstream properties,
     cursed/blessed interfaces and lava movement; Thunder Scroll's cursed status,
     equip checks and damage formula; and Revival Leaf's
     `RevivingPoisoned` marker and flight slowdown. These checks are not live
     gameplay results.

17. Equip the Cursed XP Scroll as the Cursed One and verify another player
    cannot equip it. Use it to toggle active state and absorption/extraction
    mode; save/reload and move it between slots to check that both flags stay on
    the item. In each mode, observe XP after several 20-tick intervals and at
    the storage cap, then toggle off and confirm no further XP is absorbed or
    extracted. Repeat with zero stored XP and verify there is no negative XP
    mutation. Compare the tooltip mode to the actual effect. The current source
     tests pin the tag defaults and server-side interval, but live state,
     synchronization, and XP boundary behavior remain unverified.

18. Test the four remaining scroll/charm/spellstone items against upstream.
    For Survivor Scroll, cross its 40% health threshold in both directions,
    check attack/armor-toughness modifiers, block reach, food-use time, bright
    area healing, and +0.1 block-breaking speed. For Hell Blade Charm, check
    EPIC/fire-resistant and craft-remainder properties, its armor and toughness
    penalties, equip cooldown and unequip lock, damage/resistance effects, and
    Nemesis kill behavior. For Earth Promise, verify ring-slot placement,
    cursed-or-blessed equip eligibility, armor/toughness, mining speed, Fortune,
    and lethal-hit cooldown/mitigation. For Lost Engine, test its listed damage
    immunities/resistances, gravity and critical-hit modifiers, cooldown
    acceleration, golem targeting, jump/crouch dash, and lightning punishment.
    Confirm that the port's active-ability action has no upstream equivalent.
     The source parity suite checks these upstream behaviors, including Survivor
     Scroll mining speed, Hell Blade Charm properties/modifiers/combat effects,
     Earth Promise slot/equip/mining/Fortune/lethal-hit behavior, and Lost Engine
     damage/passive behavior. These scenarios are not yet live-tested; note the
     documented Fabric/API limitations before interpreting results as exact
     parity.

19. Test consumables and static items in a disposable inventory. For Bless
    Potion, try the blessed/cursed eligibility paths, include an eligible
    `BlessNextSpawn` state, and verify only harmful effects are removed and the
    resulting resistance durations match the removed-effect count. For Astral
    Potion, check duration extension, the 2400-tick cooldown, the 3-per-tick
    decay with no effects versus 1-per-tick with effects, charged feedback, and
    stack-tag persistence. Eat Ichoroot and Ichor Curse Bottle and check their
    effect durations, Ichor transfer, blessed absorption bonus, empty-bottle
    return, and foil glint. Verify Pure Heart's single-stack cursed/blessed
    behavior; confirm The Repentance disappears on inventory tick and compare
    its stack limit; check the IDs/properties of Ichor Droplet, Earth Heart
    Fragment, and The Bless. Current source tests identify Bless Potion's
    missing `BlessNextSpawn` eligibility, Astral Potion's sound/decay/tag
    differences, The Repentance's stack-limit mismatch, and the bottle's
     source-level checks now pass for these behaviors. This group has not been
     live-tested.

20. Test Bless Stone, Sanguinary Handbook, Forger Crystal/Gem, and Primeval
    Cube. Exercise Bless Stone with a Desolation Ring and a Cursed Ring, verify
    the new Bless Ring's initialized level, then test use with no equipped
    target ring and compare consumption/effects and tooltip text. Equip the
    Sanguinary Handbook and a pet; verify the pet receives the upstream speed
    and damage bonuses and inspect its displayed name/tooltip against upstream.
     Forger Crystal and Forger Gem now have item implementations and charm-slot
     registration; test their equip and anvil behavior. For Primeval Cube, test the
    upstream minimum crafting dimensions and recipe behavior when unrelated
    extra items occupy the grid, then perform the in-world activation and
     transformation with the required block beneath it. Source parity checks
     cover Bless Stone recipe/use/tooltip behavior, Sanguinary pet hooks, Forger
     trinket/anvil behavior, and Primeval Cube recipe dimensions/extra-item
     handling. No live test has been run.

21. Test the blessing/justice/crystal items. Apply Bless Amplifier to an
    enchanted item and check representative outcomes (Sharpness V → VIII,
    Unbreaking II → IV), then verify Mending does not change and unsafe grids
    are rejected. As the Cursed One, carry False Justice and verify the
    `false_justice` damage type is used; repeat without the item and as a
    non-Cursed-One to ensure ordinary damage remains unchanged. Verify Sacred
    Crystal's cursed/blessed transition markers and that it has no foil/use
     behavior. The Bless now has the upstream weapon implementation; test that
     it can be equipped/used as expected, then test its combat, fire-clearing,
     recovery, and beneficial-effect-removal behavior. Source parity checks
     cover False Justice damage retagging and The Bless's item properties,
     stats, and use/hit effects. These gameplay checks have not been run.

The source-level upstream parity suites are run with:

```powershell
python -m unittest tools.test_attribute_trinket_parity tools.test_consumable_item_parity tools.test_combat_trinket_parity tools.test_spellstone_trinket_parity tools.test_remaining_item_parity tools.test_blessing_item_parity
```

**Latest parity-review result:** 177 test methods passed with no failures or
errors. The upstream checkout is read from
`G:/projects/enigmatic-addons-upstream-reference` by default where needed.
These tests are source-level checks and do not replace the live client scenarios
above; known Fabric/API limitations are documented with the applicable items.

Static/resource checks and the compile gate are run with:

```powershell
python tools/test_port_resources.py
./gradlew.bat compileJava -PprominenceModsDir=G:/projects/prominence-ii-local/mods --console=plain
```

## Dedicated-server startup (REV-022)

**Historical observed run (2026-12-25): PASS for startup only.** Ran
`./gradlew.bat build -PprominenceModsDir=G:/projects/prominence-ii-local/mods
--console=plain`; Gradle reported `BUILD SUCCESSFUL`. The resulting
`build/libs/enigmatic-addons-fabric-0.1.0-alpha.1.jar` was 212,787 bytes,
SHA-256
`6ea5f2f996726e6744fc888d5f953351f951432364ee4ef08ba93f3bcf6f3fc4`.
That historical JAR contained the then-current `ExtradimensionalScepter`,
`IllusionLantern`, `AddonClient`, and `EnigmaticAddons` classes and 27 add-on
recipe JSON files. It predates the later changes documented above.

A fresh disposable copy was made at
`C:\Users\Victor\AppData\Local\Temp\opencode\REV-022-current-build-smoke-20261225-2005`,
using the prior local server copy's already-present server/dependency files and
mods. Its prior generated `world` and `logs` were omitted; it generated a fresh
world. The historical JAR was placed in its `mods` directory. The copied
EULA file was unchanged (`eula=true`; SHA-256
`8eb2c6da05fb54021307dcb9995d93bed445a9de914be177b316dc340282e455`); no EULA
setting was changed or accepted as part of this test. The original
`G:/projects/enigmatic-ports-smoke` server directory was not run or modified.

Recorded environment:

- Minecraft server: 1.20.1
- Fabric Loader: 0.19.5 (from the local server's installed loader artifact)
- Fabric API: 0.92.13+1.20.1
- Trinkets: 3.7.2
- Enigmatic Legacy: `enigmaticlegacy-1.20.1-fabric-1.0.0.jar`
- Java executable: `C:\Program Files\Common Files\Oracle\Java\javapath\java.exe`,
  reported version 21.0.10

The server reached `Done (1.394s)!` at 20:00:43 and then shut down cleanly
through the server console `stop` command. No new Java process remained after
the run; the one observed Java process predated this test. The captured log is
`C:\Users\Victor\AppData\Local\Temp\opencode\REV-022-current-build-smoke-20261225-2005\smoke.log`.
Nothing was downloaded or installed.

This verifies that the 2026-12-25 build's common/server startup path did not
fail while loading the configured mod set, including its client entrypoint
declaration.

**Latest observed run (2026-12-26): PASS for startup only.** Rebuilt the current
artifact with `./gradlew.bat build -PprominenceModsDir=G:/projects/prominence-ii-local/mods
--rerun-tasks --console=plain`, then copied it into a new disposable server at
`C:\Users\Victor\AppData\Local\Temp\opencode\REV-026-correctness-smoke-20261226`.
The server reached `Done (1.626s)!` and shut down through the smoke script. Its
log is
`C:\Users\Victor\AppData\Local\Temp\opencode\REV-026-correctness-smoke-20261226\smoke.log`.
The run verified that the bundled Mixin refmap resolves the gameplay injections;
no critical Mixin injection failure occurred. Existing data-fixer, key-layer,
and optional-mixin warnings/errors remain as described below. This is startup
validation only, not a client join or gameplay test.

It is not proof that every runtime path is safe: it did not join a client,
exercise gameplay, or establish that all client-only references are unreachable
under every code path. In particular, common item sources including `VoidTome`,
`SurvivorScroll`, `SanguinaryHandbook`, `BlessAmplifier`, `BlessStone`, and
`FalseJustice` import `net.minecraft.client.gui.screens.Screen`; this startup
does not rule out a later server-side linkage failure involving those classes.
The log had no recipe parsing errors, but did include these errors/warnings,
none of which prevented readiness:

- Add-on entity registrations logged `No data fixer registered` errors for
  `ichor_sprite`, `cobweb_ball`, `dragon_breath_arrow`, and `soul_flame_ball`.
- `No key layers in MapLike[{}]` was logged; see the follow-up below for its
  config and codec context.
- Mixin target class warnings reported missing optional/unavailable targets,
  including three Minecraft classes plus optional Quark and DarkUtils classes.
- Resource loading warned that
  `enigmaticlegacy:special_loot_modifier` has no registered
  `porting_lib:global_loot_modifier_serializers` key.

Repeat the test after relevant
initializer/dependency changes, using a disposable server and fresh world; do
not point a smoke run at a valuable existing world.

### Recipe-count and key-layers follow-up

A follow-up isolated run at
`C:\Users\Victor\AppData\Local\Temp\opencode\REV-022-recipe-diagnostic-20261225-2025`
reached `Done (1.418s)!`, then accepted only the read-only console command
`datapack list enabled` before a clean stop. It reported both `[vanilla
(built-in)]` and `[fabric (Fabric mod)]` enabled. Its log again contained
`Loaded 9 recipes` and `No key layers in MapLike[{}]`.

The `Loaded 9 recipes` line is emitted by Minecraft's global
`net.minecraft.world.item.crafting.RecipeManager` (identified from the local
1.20.1 server bytecode and mappings). In the logging method, the value is the
size of a map keyed by `RecipeType`, not the size of the map keyed by recipe
ID. Thus `9` is the number of distinct recipe types represented in successfully
parsed resources, **not** the number of global recipe entries. It must not be
used as a recipe-total or as evidence that vanilla recipes were omitted.

The current add-on JAR contains 27 recipe JSON files under
`data/enigmaticaddons/recipes/`; the server JAR contains 1,174 vanilla recipe
JSON files, and the read-only datapack query confirmed the vanilla built-in
pack enabled. Neither startup log contains `Parsing error loading recipe`,
`Invalid or unsupported recipe type`, or `Duplicate recipe ignored`. This is
consistent with recipes being parsed, but startup does not report the loaded
recipe IDs, so this smoke test did not independently verify each add-on recipe
ID or count all loaded entries.

For the other message, the server config in both isolated runs was
`level-type=minecraft:flat` with `generator-settings={}`. Local 1.20.1
bytecode confirms `FlatLevelGeneratorSettings` has a required `layers` codec
field; the generic DataFixerUpper `No key <field> in MapLike[...]` error and
the empty configured map make this a strong attribution to flat-world
settings. No stack trace or logger name was emitted, so the exact call site
was not runtime-traced; it should not be presented as an add-on error.
