"""
YouTube Transcript Downloader
Usage: python youtube_transcript.py
"""

import subprocess, sys

# Auto-install dependency if missing
try:
    from youtube_transcript_api import YouTubeTranscriptApi
    from youtube_transcript_api.formatters import TextFormatter
except ImportError:
    print("Installiere youtube-transcript-api...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "youtube-transcript-api"])
    from youtube_transcript_api import YouTubeTranscriptApi
    from youtube_transcript_api.formatters import TextFormatter

VIDEO_ID = "K4-flzsPraE"
OUTPUT_FILE = "transcript_K4-flzsPraE.txt"

api = YouTubeTranscriptApi()

print(f"Lade Transcript für: https://www.youtube.com/watch?v={VIDEO_ID}\n")

# Verfügbare Sprachen anzeigen
print("Verfügbare Transkripte:")
transcript_list = api.list(VIDEO_ID)
available = []
for t in transcript_list:
    print(f"  • {t.language} ({t.language_code})  {'[auto-generiert]' if t.is_generated else '[manuell]'}")
    available.append(t.language_code)

# Transcript holen: Deutsch bevorzugt, dann Englisch, dann erste verfügbare
preferred = ['de', 'en'] + available
transcript = api.fetch(VIDEO_ID, languages=preferred)

formatter = TextFormatter()
text = formatter.format_transcript(transcript)

# In Datei speichern
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write(text)

print(f"\n✅ Transcript gespeichert: {OUTPUT_FILE}")
print(f"   Länge: {len(text)} Zeichen / {len(transcript)} Segmente")
print("\n--- Vorschau (erste 500 Zeichen) ---")
print(text[:500])
