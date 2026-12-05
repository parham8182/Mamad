# Persian Game Translator — Android 1.6.0

This repository contains the Android 1.6.0 source project for Persian Game Translator.

## Build APK

The GitHub Actions workflow reconstructs the source archive, builds the Chiaki-ng native bridge for `arm64-v8a`, runs the Android unit tests, and assembles the debug APK.

1. Open the **Actions** tab.
2. Select **Build Persian Game Translator APK**.
3. Open the latest successful run.
4. Download the `PersianGameTranslator-1.6.0-debug-arm64` artifact.

The APK is not considered built until the workflow completes successfully and the artifact is present. A CI build also does not replace testing on a real phone and PS5.

## Source

The original `PersianGameTranslator-Android-1.6.0-source.zip` archive is stored as five base64 chunks under `_source/`. The workflow reconstructs and extracts it before building.

## License and notices

Refer to the source archive's own README and third-party notices for project licensing and dependency attributions.
