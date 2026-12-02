# Converts a phone video to what Mock Device Kit's setCameraFeed expects: H.265 (HEVC) mp4, portrait 9:16, no audio.
# Docs give a macOS-only command (hevc_videotoolbox); libx265 is the Windows equivalent. UNVERIFIED on a device until the first phone run.
# Usage: .\tools\to_hevc.ps1 data\video\in.mp4 [out.mp4]
param([Parameter(Mandatory)][string]$In, [string]$Out = ($In -replace '\.\w+$', '_hevc.mp4'))
ffmpeg -y -i $In -an -vf "scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2" -r 30 -c:v libx265 -pix_fmt yuv420p -tag:v hvc1 $Out
