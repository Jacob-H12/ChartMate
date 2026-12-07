# Third-party components and provenance

ChartMate Desktop is a research prototype. The labour care table includes a field-based adaptation of the WHO Labour Care Guide. It is not the official form and does not imply WHO endorsement. Existing attribution and review notices remain visible in the interface.

- WHO Labour Care Guide (2021): CC BY-NC-SA 3.0 IGO. Original reference PDF is in `backend/reference/`. The adaptation retains the non-commercial/share-alike attribution from the original project. Review these terms before commercial redistribution.
- Electron: MIT and bundled Chromium/Node notices. Electron's distribution includes its licenses and third-party notices.
- Python: PSF license; PyInstaller: GPL with its bootloader distribution exception. The build bundles Python; source application code is retained in this engineering package.
- whisper.cpp and Whisper weights: MIT. https://github.com/ggml-org/whisper.cpp and https://huggingface.co/ggerganov/whisper.cpp
- Ollama: MIT. https://github.com/ollama/ollama . The complete native archive, including its runtime libraries, is retained during packaging.
- Qwen3 8B: Apache 2.0. https://github.com/QwenLM/Qwen3 . Model is downloaded separately on first launch through the local Ollama registry pull API.
- FFmpeg: built from official 8.1.3 source with GPL/nonfree components disabled and external libraries disabled. The application invokes a separate executable dynamically linked with the included LGPL FFmpeg libraries. The exact source tarball, LGPL text, build script and configuration log are bundled under `Resources/runtime/licenses/` so recipients can rebuild and replace those libraries.

The native build stores licenses and provenance under `Resources/runtime/licenses/`; the engineering source contains the build and bundling scripts. Python and Electron packaging also retain their upstream distribution license material. Review the final artifact's notices when changing dependency versions.

No commercial distribution license for the ChartMate-specific code is asserted by this generated prototype package.

## Implementation references

- Electron security: https://www.electronjs.org/docs/latest/tutorial/security
- Electron microphone access: https://www.electronjs.org/docs/latest/api/system-preferences
- Ollama configuration: https://docs.ollama.com/faq
- Ollama model pull: https://docs.ollama.com/api/pull
- electron-builder v26: https://www.electron.build/v26/docs/mac/
