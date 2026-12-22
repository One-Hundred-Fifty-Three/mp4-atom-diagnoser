# MP4 atom diagnoser

A small, local command-line tool that reads the top-level structure of an MP4 file and says what looks wrong with it. It is a diagnostic. It does not repair files and does not change the file it reads.

## What it checks

- That the first box is `ftyp`, so the file looks like an MP4.
- That the `moov` index box is present. Players usually need it.
- That every top-level box declares a size that fits inside the file. A box that runs past the end usually means the file was cut short, and the tool reports its byte offset.
- That a partial header at the end of the file is noticed.
- That the recording data (`mdat`) is not present without an index, which is a common failure after a camera or phone stops recording unexpectedly.

It handles size 0 (runs to end of file) and the 64-bit large-size header, both defined in the ISO base media file format.

## What it does not check

- Damage inside a box. A file can pass every check here and still be corrupt.
- Whether a repair would succeed.
- Codec, resolution, duration or audio problems.

## Use

    python3 mp4_diagnose.py path/to/file.mp4

The tool needs only Python 3, with no third-party packages. Run it on a copy of the file, not the only version.

## Tests

    python3 -m unittest -v test_mp4_diagnose.py

Nine tests build small synthetic files and check the findings. They cover a healthy file, a missing index, a truncated box, a partial header, a non-MP4 file, an empty file, the size-0 box, the large-size header, and a check that the tool leaves the file unchanged.

## Limits of the evidence

The tests use files written by the tests themselves, not real camera files. Before this is relied on, it should be run on real damaged recordings from several devices.

## Licence

No licence has been chosen. Until one is added, the code is not licensed for reuse by others.
