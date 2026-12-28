# Video Summary Helper

[中文](README.md) | English

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/1479650473/video-summary-helper)](https://github.com/1479650473/video-summary-helper/releases)

A Windows desktop assistant that turns recorded feedback, lectures, meetings and other audio or video into timestamped transcripts and useful summaries. It combines local Whisper speech recognition with DeepSeek-powered summarization, supports batch processing, and exports results as Word or Markdown.

**Import a recording → transcribe locally → generate a structured summary → ask follow-up questions → export.**

## Features

- Import MP4, MKV, MOV, WEBM and other video formats, or MP3 and WAV audio. Select multiple files for a sequential batch queue that you can stop.
- Local Whisper transcription with timestamps. Choose from three speech-recognition models; model sizes and use cases are described in Settings. Use Re-transcribe after switching models.
- Automatic conversion of incompatible playback codecs, including VP9/AV1 recordings from Tencent Meeting.
- Synchronized subtitles and video playback: highlight the current sentence, click to seek, and double-click to correct transcription errors.
- Three summary modes:
  - **Thesis revision feedback:** title, priority, time range, issue and suggested revision.
  - **General video summary:** key points and action items.
  - **Study notes:** concepts, conclusions and related study topics.
- Structured AI summaries with titles, priorities, time ranges, descriptions and additional details.
- Export transcripts (.txt) in `[mm:ss] text` format; export summaries (.md or .docx), sorted by priority and including follow-up records.
- Ask follow-up questions about the summary and include the resulting conversation in the export.
- Processing history stores local snapshots of transcripts, summaries and follow-ups for later review. Right-click to delete records, optionally including extracted audio. Data Management lets you remove extracted audio or recognition models.
- Light and dark themes, a non-interactive signature watermark and an optional author support dialog.
- Update checks through GitHub Releases once per day at startup, with a notification when a newer version is available.

## Requirements

- Windows 10/11 and Python 3.12 or later when running from source (tested with Python 3.14 according to the project documentation).
- Speech-recognition models download on first use: small (~460 MB), medium (~1.5 GB), large-v3 (~3 GB). Downloads use local cache, Hugging Face mirror and ModelScope fallbacks, and the models are stored in `work/models/`.
- AI summaries require your own [DeepSeek API key](https://platform.deepseek.com) and sufficient account balance. API costs depend on the chosen model and transcript length. Local transcription does not require an AI API key.

## Install

Download a ZIP package or Windows installer from [GitHub Releases](https://github.com/1479650473/video-summary-helper/releases), or run from source:

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python main.py
```

Open Settings and enter your DeepSeek API key if you want AI summarization. The key is stored locally in `settings.json`.

## Workflow

1. Import one or more video or audio files, such as a recorded thesis feedback session or lecture.
2. Wait for audio extraction and transcription. The status bar reports progress; batch items run one at a time.
3. Open the transcript view to review the recording and correct transcription errors.
4. Open the AI summary view, choose a summary mode and generate a summary. Ask further questions as needed.
5. Export a transcript (.txt), or a summary (.md / .docx) together with the follow-up record.
6. If recognition quality needs improvement, change the Whisper model in Settings and re-transcribe.

## Build a standalone application

PyInstaller is included in `requirements.txt`:

```powershell
.\.venv\Scripts\python -m PyInstaller "视频总结助手.spec" --noconfirm --clean
```

The application is built into `dist/视频总结助手/`. Launch `视频总结助手.exe` from that directory. Packaged data is stored next to the executable in `work/`, `records.json` and `settings.json`.

Optionally build a user-level installer with Inno Setup 6:

```powershell
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
```

The installer under `dist/` creates Start menu/desktop shortcuts and an uninstall entry without requiring administrator privileges. A package self-test checks FFmpeg, the model and the transcription pipeline:

```powershell
.\视频总结助手.exe --selftest path-to-test-audio.wav
```

A successful self-test reports `SELFTEST OK` with the number of recognized subtitle segments.

## Troubleshooting

- **Slow transcription:** The default small model is faster; medium is more accurate but slower. Split very long recordings if needed.
- **Model downloads fail:** Check the network; the application tries the configured mirrors and fallback sources.
- **Black screen or missing audio:** Some Tencent Meeting recordings use VP9/AV1. Automatic conversion may take a few minutes on first import.
- **Poor Chinese transcription:** Select `zh` as the recognition language. For noisy recordings, use suitable noise reduction before transcription.
- **AI summarization fails:** Check the API key and account balance. Use Settings to select a supported DeepSeek model (V4 Flash or V4 Pro as documented by the project).
- **Wrong summary format:** Switch the summary mode in Settings; the cards and exported files adapt to it.

## Project structure

```text
main.py                     # Entry point
app/
├── models.py                # Transcript, feedback and task models
├── config.py                # Settings and version
├── workers.py               # Background transcription/summary/follow-up workers
├── resources/               # Icons and other resources
├── services/
│   ├── audio_extract.py     # FFmpeg audio extraction
│   ├── asr.py               # Local faster-whisper transcription
│   ├── model_download.py    # Model acquisition and fallbacks
│   ├── playback.py          # Codec detection and conversion
│   ├── summarizer.py        # DeepSeek summary modes and follow-ups
│   ├── exporter.py          # TXT, Markdown and Word exports
│   ├── record_store.py      # Processing history
│   ├── updater.py           # GitHub Releases update checks
│   └── selftest.py          # Packaged self-test
└── ui/                      # Main window, transcript, summary, records,
                             # settings, support, help, icons and themes
```

## Privacy and data handling

Speech recognition runs locally; the application does not need to upload the raw audio/video to a transcription server. However, AI summarization and follow-up questions use DeepSeek: transcript text is sent to the configured AI service. Review the Settings notice, obtain any necessary permission for recordings and avoid sending confidential content without authorization. The API key and processing records remain in local `settings.json` and `records.json`, respectively. Protect those files and do not publish them.

## License and contributions

[Apache License 2.0](LICENSE). Issues and pull requests are welcome.
