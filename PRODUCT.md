# Product

<!-- impeccable:product-schema 1 -->

## Platform

Windows desktop

## Users

People downloading video or audio on a Windows PC. The owner intends to share the portable application with other users.

## Product Purpose

TubeDrop analyzes a YouTube link, lets the user select output format and resolution or bitrate, and saves a full video, audio track, or selected time range to a chosen local folder.

## Operating Context

The application runs as a standalone Windows executable. The screen should support detailed format and download information, with a clear path from link analysis through clip selection to saving. Video duration, available formats, and estimated sizes come from the media analysis.

## Capabilities and Constraints

- YouTube individual video and Shorts links, with finished videos only.
- MP4, MKV, WebM, MOV, MP3, M4A, WAV, FLAC, Opus, and MP3 bitrate selection.
- Full-length or timestamp-based downloads, cancellation, progress, and opening the saved file or folder.
- Use the native Windows controls and package the runtime dependencies with the application.
- YouTube may require a signed-in session. Let the user choose local authentication when needed.

## Brand Commitments

Preserve the TubeDrop name and existing application icon.

## Evidence on Hand

Existing app implementation, media download engine, README, and earlier desktop design prototypes.

## Product Principles

- Make analysis, available streams, range and output details readily visible.
- Give users control of local authentication and output choices.
- Report real download progress and actionable errors.
