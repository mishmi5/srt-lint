# SRT Lint

Check SubRip (`.srt`) subtitles before publishing a video or handing off a translation. SRT Lint reports issues with file and line numbers so you can find the affected cue in your editor.

## Run

Use Python 3.10 or newer. The tool uses only the Python standard library.

```sh
python3 srt_lint.py subtitles.srt
python3 srt_lint.py english.srt hebrew.srt
python3 srt_lint.py --check-overlaps subtitles.srt
```

The checker validates cue numbering, timestamp syntax, timing ranges, and cue text. It reads UTF-8 files with or without a byte-order mark and supports LF and CRLF line endings. Cue text can be in any language, including right-to-left languages such as Hebrew and Arabic. Use `--check-overlaps` when your delivery format requires cues to play without overlapping.

| Exit status | Meaning |
| --- | --- |
| `0` | All input files passed. |
| `1` | At least one subtitle validation issue was found. |
| `2` | The command could not read an input file or the arguments were invalid. |

## Example subtitle

```srt
1
00:00:01,000 --> 00:00:02,500
Hello!

2
00:00:03,000 --> 00:00:04,500
שלום!
```

## License

[MIT](LICENSE)
