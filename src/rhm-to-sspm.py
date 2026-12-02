"""RHM to SSPM: local RHM to SSPM v2 converter. Python 3.10+ standard library."""
import hashlib
import io
import json
import math
import os
from pathlib import Path
import struct
import tempfile
import zipfile

LIMIT = 200 * 1024 * 1024

def string(value, long=False):
    raw = str(value).encode('utf-8')
    if len(raw) > (0xffffffff if long else 65535):
        raise ValueError('A metadata text field is too long for SSPM.')
    return struct.pack('<I' if long else '<H', len(raw)) + raw

def convert(data):
    if len(data) > LIMIT:
        raise ValueError('The file exceeds the 200 MB limit.')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for key in ('map', 'audio', 'cover'):
            if archive.namelist().count(key) > 1:
                raise ValueError('The RHM archive contains a duplicate entry: ' + key)
        if sum(i.file_size for i in archive.infolist()) > LIMIT:
            raise ValueError('The unpacked archive exceeds the 200 MB limit.')
        m = json.loads(archive.read('map'))
        audio = archive.read('audio') if 'audio' in archive.namelist() else b''
        cover = archive.read('cover') if 'cover' in archive.namelist() else b''
    if not isinstance(m, dict) or not isinstance(m.get('Notes'), list):
        raise ValueError('The RHM map does not contain a valid Notes list.')
    notes = bytearray()
    last = 0
    quantum = 0
    rounded = 0
    for n in m['Notes']:
        t, x, y = n['Time'], n['X'], n['Y']
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in (t, x, y)):
            raise ValueError('The map contains invalid note coordinates or timestamps.')
        if t != int(t) or not 0 <= t <= 0xffffffff:
            raise ValueError('Note timestamps must be whole milliseconds between 0 and 4294967295.')
        t = int(t)
        last = max(last, t)
        grid = all(float(v).is_integer() and 0 <= v <= 2 for v in (x, y))
        notes += struct.pack('<IBB', t, 0, 0 if grid else 1)
        if grid:
            notes += struct.pack('<BB', int(x), int(y))
        else:
            for v in (x, y):
                packed = struct.pack('<f', v)
                if struct.unpack('<f', packed)[0] != v:
                    rounded += 1
            notes += struct.pack('<ff', x, y)
        if any(v < 0 or v > 2 or not float(v).is_integer() for v in (x, y)):
            quantum += 1
    difficulty = m.get('Difficulty', 0)
    rating_value = m.get('StarRating', 0) or 0
    if not isinstance(difficulty, int) or not 0 <= difficulty <= 255:
        raise ValueError('Difficulty must be an integer between 0 and 255.')
    if not isinstance(rating_value, (int, float)) or not math.isfinite(rating_value) or not 0 <= rating_value <= 6553.5:
        raise ValueError('The map contains an invalid star rating.')
    rating = int(math.floor(rating_value * 10 + 0.5))
    map_id = m.get('LegacyId') or hashlib.sha256(data).hexdigest()[:32]
    map_id = ''.join('_' if c in '/\\:*?"<>|' else c for c in str(map_id) if c != ',')
    mappers = m.get('Mappers') or []
    if not isinstance(mappers, list) or len(mappers) > 65535:
        raise ValueError('The map contains an invalid mapper list.')
    strings = string(map_id) + string(m.get('Title') or m.get('SongName') or 'Untitled') + string(m.get('SongName') or '')
    strings += struct.pack('<H', len(mappers)) + b''.join(string(x) for x in mappers)
    extra = {k: v for k, v in m.items() if k != 'Notes'}
    # Compatible field names used by rhm2sspm; keep original metadata as well.
    extra.update(online_id=m.get('OnlineId'), online_status=m.get('OnlineStatus'), tags=m.get('Tags') or [], audio_timing_mode=m.get('AudioTimingMode'), timing_points=m.get('TimingPoints') or [])
    fields = [('rhm_extra_json', json.dumps(extra, ensure_ascii=False, separators=(',', ':'), allow_nan=False))]
    if m.get('CustomDifficultyName'):
        fields.append(('difficulty_name', str(m['CustomDifficultyName'])))
    custom = struct.pack('<H', len(fields))
    for key, value in fields:
        custom += string(key) + bytes([11]) + string(value, long=True)
    defs = bytes([1]) + string('ssp_note') + bytes([1, 7, 0])
    blocks = [custom, audio, cover, defs, bytes(notes)]
    offset = 128 + len(strings)
    pointers = bytearray()
    for block in blocks:
        pointers += struct.pack('<QQ', offset if block else 0, len(block))
        offset += len(block)
    digest = hashlib.sha1(defs + notes).digest()
    count = len(m['Notes'])
    header = b'SS+m' + struct.pack('<H', 2) + bytes(4) + digest
    # SSPM byte 47 means "requires mods", not "contains quantum notes".
    # Like SSQE, ordinary and quantum maps do not require a modified client.
    # The legacy client rejects this flag before reading any notes.
    header += struct.pack('<IIIBHBBB', last, count, count, difficulty, rating, bool(audio), bool(cover), False)
    output = header + pointers + strings + b''.join(blocks)
    warnings = []
    if rounded:
        warnings.append('Fractional coordinates are stored with SSPM float32 precision.')
    if rating / 10 != rating_value:
        warnings.append('SSPM stores ratings to one decimal place; the rating was rounded.')
    return output, {'title': m.get('Title') or m.get('SongName') or 'Untitled', 'notes': count, 'audio': len(audio), 'cover': len(cover), 'quantum': quantum, 'warnings': warnings}

def save_atomic(path, data):
    path = Path(path)
    fd, temporary = tempfile.mkstemp(prefix='.pulse-', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)

def main():
    from pulse_ui import run
    run(convert, save_atomic)

if __name__ == '__main__':
    main()
