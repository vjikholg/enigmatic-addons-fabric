# Enigmatic Addons Fabric port — remaining work

Machine-readable backlog: [`docs/llm_tasks.json`](llm_tasks.json)
Porting rules for workers: [`docs/PORTING_GUIDE.md`](PORTING_GUIDE.md)
Runner: [`tools/llm_pipeline.py`](../tools/llm_pipeline.py)

Status legend: `pending` -> `done` (compiled) or `failed` (compile gate failed).

## Bucket A — unported items (each is one bite-sized task)

| ID | Item | Upstream source | Notes |
| --- | --- | --- | --- |
| EL-001 | `bless_stone` | `contents/items/BlessStone.java` | Cursed ritual stone |
| EL-002 | `thunder_scroll` | `contents/items/ThunderScroll.java` | Lightning damage hooks |
| EL-003 | `hell_blade_charm` | `contents/items/HellBladeCharm.java` | Armor/damage tradeoff |
| EL-004 | `earth_promise` | `contents/items/EarthPromise.java` | Curse-altering charm |
| EL-005 | `lost_engine` | `contents/items/LostEngine.java` | Mobility trinket |
| EL-006 | `ode_to_living` | `contents/items/OdeToLiving.java` | Survival scroll |
| EL-007 | `quartz_scepter` | `contents/items/QuartzScepter.java` | Dagger shooter |
| EL-008 | `forgotten_ice` | `contents/items/ForgottenIce.java` | Active freeze |
| EL-009 | `avarice_ring` | `contents/items/AvariceRing.java` | Villager/gem ring |
| EL-010 | `disaster_sword` | `contents/items/DisasterSword.java` | Broadsword |
| EL-011 | `illusion_lantern` | `contents/items/IllusionLantern.java` | Trinket |
| EL-012 | `chaos_elytra` | `contents/items/ChaosElytra.java` | Elytra |
| EL-013 | `cursed_xp_scroll` | `contents/items/CursedXPScroll.java` | XP curse scroll |
| EL-014 | `extradimensional_scepter` | `contents/items/ExtradimensionalScepter.java` | Entity capture |
| EL-015 | `evil_dagger` | `contents/items/EvilDagger.java` + `ThrownEvilDagger.java` | Item + projectile |
| EL-016 | `ichor_spear` | `contents/items/IchorSpear.java` + `ThrownIchorSpear.java` | Item + projectile |
| EL-017 | `astral_spear` | `contents/items/AstralSpear.java` + `ThrownAstralSpear.java` | Item + projectile |
| EL-018 | `quartz_dagger` | `contents/entities/ThrownQuartzDagger.java` | Item + projectile |
| EL-019 | `annihilating_sword`, `unknown_sword` | `contents/items/AnnihilatingSword.java` | Two item ids |
| EL-020 | `violence_scroll` | `contents/items/ViolenceScroll.java` | Trinket |
| EL-021 | `antique_bag` | `contents/items/AntiqueBag.java` | Needs container/menu |
| EL-022 | `artificial_flower` | `contents/items/ArtificialFlower.java` | Block + item |
| EL-023 | common/ultimate potions | `contents/items/UltimatePotionAddon.java` | Six item ids |
| EL-024 | `etherium_core` | `contents/items/EtheriumCore.java` | Trinket |
| EL-025 | `soul_flame_ball` | item registry | Plain item |

## Bucket B — wiring and assets

| ID | Task |
| --- | --- |
| EL-101 | Add all items to creative tabs (currently only Survivor Scroll is added) |
| EL-102 | Missing lang keys + `models/item/<id>.json` for newly ported items |
| EL-103 | Port remaining recipes + recipe advancements |
| EL-104 | Port loot tables |
| EL-105 | Trinket tag entries for new trinkets |

## Bucket C — behavior parity for thin placeholder ports

| ID | Task |
| --- | --- |
| EL-201 | `TheRepentance`, `SacredCrystal`, `EnigmaticPearl` |
| EL-202 | `FalseJustice`, `SanguinaryHandbook`, `IchorCurseBottle`, `TheBless` |
| EL-203 | `ForgerGem`, `ForgerCrystal` anvil/totem behavior |

## Bucket D — verification

1. `.\gradlew.bat compileJava -PprominenceModsDir="G:/projects/prominence-ii-local/mods"`
2. Copy `build/libs/enigmatic-addons-fabric-0.1.0-alpha.1.jar` into
   `G:/projects/enigmatic-ports-smoke/mods/`
3. `python G:/projects/enigmatic-ports-smoke/run-smoke.py`
4. Check `G:/projects/enigmatic-ports-smoke/smoke.log` for `Done (` and absence of new errors.

## Feeding the local models

- Implementer: `qwen2.5-coder-14b-q4km:latest` (Ollama, `localhost:11434`)
- Reviewer: `qwen3.8:27b` (Ollama, `localhost:11434`)

```powershell
python tools/llm_pipeline.py --task EL-001 --task EL-002
```

The runner reads `docs/llm_tasks.json`, feeds a task (plus the upstream reference and port context files)
to the implementer, applies the returned files, gates on `compileJava`, then sends the result to the
reviewer model. Run artifacts land in `.llm-runs/<run>/`.
