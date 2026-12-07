# Chess Bubble

Android floating-panel starter for offline chess practice, post-game analysis, and staged video demonstrations.

## Build with GitHub Actions
Open the repository's Actions tab and run **Build Chess Bubble APK**, or push a change under `ChessBubble/`. The workflow uploads `ChessBubble-debug-apk` as an artifact.

## Install
Download and extract the APK artifact, install `app-debug.apk` on Android, open Chess Bubble, grant **Display over other apps**, and launch the floating bubble.

## Current scope
This first build provides the draggable bubble and expandable panel only. It does not connect to Chess.com, read live games, or provide live-game move suggestions. Board entry and a local Stockfish engine for offline/demo positions are planned next.
