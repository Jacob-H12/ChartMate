# Mac acceptance checklist

Run on the build Mac, then on a second Apple Silicon Mac without Homebrew, Python, FFmpeg or Ollama installed. This checklist is not yet completed.

- [ ] Build on native arm64, macOS 14+, from a folder containing spaces and parentheses.
- [ ] `audit-bundle.py` passes. Native libraries have no absolute developer-machine references.
- [ ] Drag the app from the DMG to Applications. Launch outside Terminal.
- [ ] First launch shows missing models and accurate model download progress.
- [ ] Disconnect during speech download, retry, verify it resumes; corrupt completed bytes are rejected.
- [ ] Interrupt text-model download, retry, confirm the service completes the pull.
- [ ] Confirm a download failure does not open a workspace with missing models.
- [ ] Relaunch with installed models and no Internet connection; no download required.
- [ ] Microphone allow: record, stop, play back, transcribe.
- [ ] Microphone deny: clear message; allow through System Settings, relaunch, record.
- [ ] Compare the same transcript with spaces vs line breaks, including explicit times and multiple observations.
- [ ] Record >120 seconds; confirm all segments are processed, review segment boundaries.
- [ ] Save audio, TXT, CSV, session JSON, all AI drafts, and print/PDF. Restore session JSON.
- [ ] Close with unsaved data, choose Keep Working; model services remain available.
- [ ] Close and confirm discard; no app-owned Ollama/Whisper/backend process remains.
- [ ] Force-quit Electron during setup and during transcription; watchdog stops its process groups.
- [ ] Launch twice: only one workspace and one set of local services.
- [ ] Run original browser app and independent Ollama simultaneously; ChartMate uses private ports and never stops them.
- [ ] Test low disk space and service startup failure; readable error and working Retry.
- [ ] Test under the intended RAM size; document actual latency and memory usage.
- [ ] Developer ID signature and Apple notarization accepted; staple DMG and test on second Mac.

Do not mark model accuracy as verified merely because a JSON response passes schema/source checks.

## 0.2.0 新流程
- [ ] 使用两段明确时间的文字，一键生成两个独立观察列。
- [ ] 模型未确定的时间留空，自动记录显示 unreviewed。
- [ ] 手动模式可分段、确认、提取并添加。
- [ ] 同一输入再次一键运行不重复添加已有列。
- [ ] 导出 CSV/JSON/PDF 包含未经人工核对标记。
- [ ] 关闭旧 APP 后再打开 0.2.0；检查模型为 qwen3:8b-q4_K_M。
