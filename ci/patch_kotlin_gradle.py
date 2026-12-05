from pathlib import Path

ROOT = Path("PersianGameTranslator")


def replace_once(relative_path: str, candidates: tuple[str, ...], replacement: str) -> None:
    path = ROOT / relative_path
    source = path.read_text(encoding="utf-8")
    if replacement in source:
        print(f"Already patched: {relative_path}")
        return
    matches = [candidate for candidate in candidates if candidate in source]
    if len(matches) != 1:
        raise SystemExit(
            f"{relative_path}: expected one known source pattern, found {len(matches)}"
        )
    source = source.replace(matches[0], replacement, 1)
    path.write_text(source, encoding="utf-8")
    print(f"Patched {relative_path}")


# Kotlin 2.x requires the typed compilerOptions DSL instead of kotlinOptions.jvmTarget.
build_file = ROOT / "app/build.gradle.kts"
source = build_file.read_text(encoding="utf-8")
legacy = '    kotlinOptions { jvmTarget = "17" }'
replacement = """}

kotlin {
    compilerOptions {
        jvmTarget.set(JvmTarget.JVM_17)
    }
}"""

if legacy in source:
    if "import org.jetbrains.kotlin.gradle.dsl.JvmTarget" not in source:
        source = "import org.jetbrains.kotlin.gradle.dsl.JvmTarget\n\n" + source
    old_block = legacy + "\n\n}"
    if source.count(old_block) != 1:
        raise SystemExit("Unexpected app/build.gradle.kts layout; refusing unsafe migration.")
    source = source.replace(old_block, replacement, 1)
    build_file.write_text(source, encoding="utf-8")
    print("Migrated Kotlin JVM target to compilerOptions.")
elif (
    "import org.jetbrains.kotlin.gradle.dsl.JvmTarget" in source
    and "compilerOptions" in source
    and "JvmTarget.JVM_17" in source
):
    print("Kotlin compilerOptions migration already applied.")
else:
    raise SystemExit("Unexpected app/build.gradle.kts compiler target; refusing unsafe migration.")

# Fix Android API references surfaced by real Kotlin compilation.
replace_once(
    "app/src/main/java/com/parham/persiangametranslator/MainActivity.kt",
    ("scroll.addView(root, ScrollView.LayoutParams(-1, -2))",),
    "scroll.addView(root, android.view.ViewGroup.LayoutParams(-1, -2))",
)
replace_once(
    "app/src/main/java/com/parham/persiangametranslator/psn/PsnLoginActivity.kt",
    ("progress.visibility = View.GONE", "progress.setVisibility(View.GONE)"),
    "this@PsnLoginActivity.progress.visibility = View.GONE",
)
replace_once(
    "app/src/main/java/com/parham/persiangametranslator/stream/Ps5StreamManager.kt",
    ("import android.media.ImageFormat",),
    "import android.graphics.ImageFormat",
)
