# Dependency reproducibility and test coverage

## Dependency resolution status

This checkout is **not currently dependency-reproducible from a clean checkout**.
The Java build does not resolve all mod dependencies from declared Maven
coordinates. In `build.gradle`, `installedMod(...)` reads these exact JARs from
`-PprominenceModsDir`, which defaults to the untracked `local-mods` directory:

| Artifact | Version / filename | Build configuration |
| --- | --- | --- |
| Enigmatic Legacy | `enigmaticlegacy-1.20.1-fabric-1.0.0.jar` | `modImplementation` |
| Trinkets | `trinkets-3.7.2.jar` | `modImplementation` |
| Cardinal Components API | `cardinal-components-api-5.2.3.jar` | `modImplementation` |
| Patchouli | `Patchouli-1.20.1-85-FABRIC.jar` | `modRuntimeOnly` |

The build configuration uses Maven coordinates for Minecraft 1.20.1, Fabric
Loader `0.19.5`, and Fabric API `0.92.13+1.20.1`; plugin resolution is configured
in `settings.gradle` for Fabric Maven and the Gradle Plugin Portal. Those
repositories do not provide a configured resolution path for the four local mod
JARs above. This document does not claim that the artifacts are hosted at a
particular public repository or provide an unverified download URL.

For a checkout where the four artifacts have been obtained through the project's
authorized modpack/dependency distribution, put them in `local-mods`, or point
the build at their existing directory:

```powershell
.\gradlew.bat compileJava -PprominenceModsDir="C:\path\to\mods" --console=plain
```

The path is a caller-provided directory, not a repository-controlled download
step. A clean checkout without those artifacts will fail dependency validation
in `build.gradle`; the missing artifacts and their filenames are the current
external reproducibility blocker. No dependency download or installation is
performed by the tests documented here.

## GitHub Actions release builds

The `Build and release` workflow runs on each push to `main` (once per push,
including a push containing multiple commits) and can also be started manually.
It builds Enigmatic Legacy from pinned source commit
`8098228706637c6923ec333609faddd73951bb2a`, downloads the pinned Trinkets,
Cardinal Components, and Patchouli releases listed above, then builds this
add-on. On success, it creates a GitHub Release tagged
`build-<run number>-<attempt>` with the add-on JAR and its SHA-256 checksum.
Dependency JARs are used during CI but are not attached to the release.

## Tests and what they establish

Run the dependency-independent static/resource checks from the repository root:

```powershell
python tools/test_port_resources.py
python tools/test_soul_flame_persistence.py
python tools/test_progress_dashboard.py
python tools/test_pipeline_handoff.py
```

`test_port_resources.py` parses resource JSON and checks source/resource
invariants. Without the Enigmatic Legacy JAR it reports dependency-backed
texture/archive checks as `SKIP`; it does not silently treat the absent JAR as a
successful archive validation. To enable those checks when the authorized
artifact is available:

```powershell
$env:PROMINENCE_MODS_DIR = "C:\path\to\mods"
python tools/test_port_resources.py
```

`compileJava` is a **compile check**, not a runtime test. It requires the local
artifacts above and verifies compilation only; it does not prove mod
initialization, item behavior, or client rendering.

There is currently **no automated client or dedicated-server runtime test
suite** configured in this repository. Client runtime behavior requires launching
a client with the dependencies and checking rendering/lifecycle behavior.
Dedicated-server behavior requires starting a server with the dependencies and
checking initialization and gameplay. `runClient`/`runServer` development
launches are not classified here as automated tests: they are interactive
manual launch paths and do not assert the behaviors in a repeatable test
harness. Use the manual scenarios in `docs/runtime-smoke-tests.md` after a
successful launch. Consequently, runtime coverage remains unverified until
those manual checks are performed; static tests and compilation are not
substitutes.
