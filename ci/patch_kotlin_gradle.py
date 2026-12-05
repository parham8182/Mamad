from pathlib import Path

build_file = Path("PersianGameTranslator/app/build.gradle.kts")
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
    source = source.replace(legacy + "\n\n}", replacement, 1)
elif (
    "import org.jetbrains.kotlin.gradle.dsl.JvmTarget" in source
    and "compilerOptions" in source
    and "JvmTarget.JVM_17" in source
):
    print("Kotlin compilerOptions migration already applied.")
else:
    raise SystemExit(
        "Unexpected app/build.gradle.kts layout: refusing to apply an unsafe patch."
    )

build_file.write_text(source, encoding="utf-8")
print("Migrated Kotlin JVM target to the typed compilerOptions DSL.")
