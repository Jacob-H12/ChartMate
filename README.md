# ChartMate

ChartMate converts English obstetric dictation into transcripts
and structured documentation for manual review and export.

## Source code

- macOS/: macOS desktop application source code.
- Windows/: Windows desktop application source code.

Each folder contains the application code, build scripts,
dependency configuration, tests, and documentation.

## Setup and build

See README_CN.md inside each platform folder for setup
and build instructions.

Model weights, installed dependencies, bundled runtimes,
and compiled applications are not included in this repository.
Follow the platform-specific instructions to prepare them.

## Workflow

1. Record audio.
2. Transcribe speech into text.
3. Review and edit the transcript.
4. Extract structured information by observation time.
5. Review and export the resulting tables.

## Third-party components

See THIRD_PARTY.md inside each platform folder.
