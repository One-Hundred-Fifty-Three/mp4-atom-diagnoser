"""Read the top-level boxes (atoms) of an MP4 file and report structural faults.

This tool diagnoses. It never writes to the file it reads, and it does not repair anything.
Standard library only.
"""
import struct
import sys

# Boxes a playable MP4 normally needs at the top level.
REQUIRED = ("ftyp", "moov")
# Boxes that often hold the recording itself.
MEDIA = ("mdat",)


def read_top_level_boxes(path):
    """Return a list of (type, offset, size, truncated) for each top-level box.

    size is the declared size. truncated is True when the declared size runs past
    the end of the file. A declared size of 0 means "to end of file", as in the spec.
    """
    boxes = []
    with open(path, "rb") as fh:
        fh.seek(0, 2)
        file_size = fh.tell()
        offset = 0
        while offset < file_size:
            fh.seek(offset)
            header = fh.read(8)
            if len(header) < 8:
                boxes.append(("<partial header>", offset, file_size - offset, True))
                break
            size, kind = struct.unpack(">I4s", header)
            kind = kind.decode("latin-1")
            header_len = 8
            if size == 1:
                large = fh.read(8)
                if len(large) < 8:
                    boxes.append((kind, offset, file_size - offset, True))
                    break
                (size,) = struct.unpack(">Q", large)
                header_len = 16
            elif size == 0:
                size = file_size - offset
            if size < header_len:
                boxes.append((kind, offset, size, True))
                break
            truncated = offset + size > file_size
            boxes.append((kind, offset, size, truncated))
            if truncated:
                break
            offset += size
    return boxes


def diagnose(path):
    """Return (findings, boxes). findings is a list of plain-language strings."""
    boxes = read_top_level_boxes(path)
    kinds = [b[0] for b in boxes]
    findings = []
    if not boxes:
        findings.append("The file is empty or has no readable boxes.")
        return findings, boxes
    if boxes[0][0] != "ftyp":
        findings.append("The first box is not 'ftyp', so this may not be an MP4 file.")
    for needed in REQUIRED:
        if needed not in kinds:
            findings.append(f"No top-level '{needed}' box was found. Players usually need it to read the file.")
    for kind, offset, size, truncated in boxes:
        if truncated:
            findings.append(f"The '{kind}' box at byte {offset} declares {size} bytes, which runs past the end of the file. The file was probably cut short.")
    if "mdat" in kinds and "moov" not in kinds:
        findings.append("The recording data is present but the index is missing. Index recovery may be needed, and that step is outside this tool.")
    return findings, boxes


def main(argv):
    if len(argv) != 2:
        print("usage: python3 mp4_diagnose.py FILE.mp4", file=sys.stderr)
        return 2
    findings, boxes = diagnose(argv[1])
    print(f"Top-level boxes in {argv[1]}:")
    for kind, offset, size, truncated in boxes:
        flag = "  (truncated)" if truncated else ""
        print(f"  {kind:<12} offset {offset:<12} size {size}{flag}")
    print()
    if findings:
        print("Findings:")
        for f in findings:
            print(f"  - {f}")
    else:
        print("No structural faults found at the top level. The file may still be damaged inside a box.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
