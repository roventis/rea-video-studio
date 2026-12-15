# User Guide

## Install

Download from the [latest release](https://github.com/roventis/rea-video-studio/releases/latest):
`rea-video-studio.exe` (portable, no install) or
`rea-video-studio-setup.exe` (installer). Windows 10/11 x64. No Python,
WebView2, or Visual C++ Redistributable required. The exe is unsigned;
SmartScreen may warn on first launch.

## First run

The setup wizard checks ffmpeg and the rea-video engine and can download
ffmpeg for you. Audio separation models (~216 MB) download automatically
on the first breakdown.

## Run a breakdown

![New Breakdown](screenshots/new-breakdown.png)

1. Drag a video (mp4, mov, mkv, webm) onto the window, or Browse.
2. Choose report language (English / 中文) and mode:
   - **Tools only** — fully offline, free.
   - **Vision model** — better labels; enter a Gemini key, or an
     OpenAI-compatible endpoint + model + key (e.g. Doubao). Keys are saved
     in Windows Credential Manager, never in a file. Highlights analysis
     needs this mode.
3. Run. Watch the pipeline stages; Cancel stops the whole job.

## Read the result

![Result](screenshots/result.png)

The timeline colours each shot by production type (filmed green,
AI-generated violet, coded blue, uncertain amber). Click a shot for its
evidence and remake notes. Buttons open the HTML report in your browser,
open the `VIDEO.md` folder, or export a PDF.

## Library and settings

![Library](screenshots/library.png)

Past breakdowns live in the Library (default
`Documents\rea-video-breakdowns`). Settings covers language, theme, ffmpeg
folder, output folder, model endpoint, and reduce motion.

![Settings](screenshots/settings.png)
