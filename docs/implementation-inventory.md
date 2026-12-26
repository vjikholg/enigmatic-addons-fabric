# Duplicate and implementation inventory (REV-031)

Scope: source-level inventory of the checked-out `src/main/java` tree. This is
an audit only; no implementation was removed or consolidated. Reachability
claims below are limited to concrete in-repository references found by source
search. This does not prove runtime behavior or exclude reflection, data-driven
references, or references in external mods. The worktree already contained
uncommitted source and resource changes when this audit was performed, so
findings describe that checkout and should be rechecked before cleanup.

## Candidates and evidence

| Candidate | Classification | Evidence and conclusion |
| --- | --- | --- |
| `SuperpositionHandler` (project package) vs. Enigmatic Legacy's handler | Same simple name / ownership ambiguity; **not established as dead or duplicate behavior** | `src/main/java/dev/prominence/enigmaticaddons/SuperpositionHandler.java:6-25` declares a project-local class with four placeholder-looking methods (`hasCurio` returns `false`, `getCurioStack` returns `null`, persistent integer getter returns `0`). `AddonItemHooks.java`, `BlessRing.java`, `AddonGameplay.java`, and `AddonDiagnostics.java` explicitly import `com.aizistral.enigmaticlegacy.handlers.SuperpositionHandler`. `TheBless.java` now also explicitly imports the dependency handler and uses registered item instances. Do not delete or consolidate the local class based on name similarity alone: external/reflection use was not assessed. |
| `TheBless` helpers vs. ring logic | Candidate for unreferenced helper; **no caller found, but not proven dead** | `TheBless.java` contains `hasBlessRing` and `hasBrokenRing`, now forwarding the registered ring items to the explicitly imported Enigmatic Legacy handler instead of the local placeholder. A source search for `TheBless.` under `src/main/java` found no callsite. By contrast, ring behavior has direct callsites: `NightScroll.java` calls `BlessRing.isBlessed`, and `AddonItemHooks.java` queries the ring items. Absence of a Java caller is not enough to prove the helper is safe to remove; external/reflection use was not assessed. |
| Named curio classes vs. registered instances | Four named classes are not the instances used by registration; **not proof the classes are safe to remove** | `AdventureCharm.java:6-8`, `ExplorerScroll.java:6-8`, `DespairInsignia.java:6-8`, and `QuartzRing.java:6-8` declare concrete curio classes. However, `EnigmaticAddons.java:28-41` initializes `QUARTZ_RING`, `ADVENTURE_CHARM`, `EXPLORER_SCROLL`, and `DESPAIR_INSIGNIA` with `new AttributeTrinket(...)`, and `EnigmaticAddons.java:89-93` registers those fields. A source search found no other references to the four named classes beyond their declarations/constructors. This supports “not instantiated by the current registration path,” not “unreachable” or “dead”; external/reflection use was not assessed. |
| `SoulFlameBall` names in three packages | Distinct item/entity implementations with overlapping names; **not a confirmed duplicate** | `dev/prominence/enigmaticaddons/SoulFlameBall.java:6-10` is an item (`ItemBase`). `dev/prominence/enigmaticaddons/entities/SoulFlameBall.java:27-33` is a projectile entity, with construction and behavior in that class. `IllusionLantern.java:5,31-37` explicitly imports and creates the entity class. `EnigmaticAddons.java:48,100-103` creates/registers the top-level item and registers the entity type separately. `dev/prominence/enigmaticaddons/items/SoulFlameBall.java` is another item class, but no source reference to that package-qualified type was found. The item/entity distinctions have active, separate callsites; the `items` variant is only a no-caller candidate, not proven dead. |
| Event / entity registration paths | No duplicate active registration demonstrated | `EnigmaticAddons.java:77-123` calls `AddonGameplay.register()` and `IchorSprite.register()` once from `onInitialize`; it also invokes item registration once for each listed ID. `AddonGameplay.register()` at `AddonGameplay.java:45-63` registers callbacks, effects, and frost enchantments. `IchorSprite.register()` at `IchorSprite.java:35-37` calls `CobwebBall.register()` and registers the sprite entity. These are distinct registration responsibilities; no second in-repository invocation of these registration entry points was found. This is static callsite evidence only, not a runtime exactly-once guarantee. |

## Verification boundaries

- Inspected source declarations, registration entry points, and callers in
  `src/main/java`; class-name/reference searches distinguish explicit imports
  from unqualified same-package uses.
- No build or runtime test was run: this deliverable records a static
  callsite inventory and does not establish runtime reachability.
- No queue, task status, pipeline, or implementation files were changed.
- No removal is recommended from this inventory. The unreferenced candidates
  above require ownership/runtime confirmation before being described as dead
  code.
