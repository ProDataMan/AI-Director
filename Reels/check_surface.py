"""Hosted Mac smoke test with a synthetic moving sign and actual Vision requests."""
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib
from surfaces import detect
from planes import expand


def chunk(tag,data):
    return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))


def sign(x):
    row = bytes([25])*x+bytes([230])*320+bytes([25])*(320-x)
    background = bytes([25])*640
    raw = b''.join(b'\0'+(row if 100<=y<260 else background) for y in range(480))
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',640,480,8,0,0,0,0))
            +chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))


with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    for i in range(4):
        (folder/f'{i}.png').write_bytes(sign(100+10*i))
    recipe = detect(folder,folder)
    assert recipe, (folder/'Tracking.json').read_text()
    frames = expand(recipe,4)
    for i,q in enumerate(frames):
        assert abs(q[0]-(100+10*i)/640)<.02 and abs(q[1]-100/480)<.02, q
    assert frames[-1][0]-frames[0][0]>.03
    path = folder/'corners.json'
    path.write_text(json.dumps(frames))
    subprocess.run(['swift','Portrait.swift',str(folder),str(folder/'layers'),'TRAVEL','track:'+str(path)],check=True)
    assert (folder/'layers'/'Behind-000004.png').stat().st_size>0
    for style in ['road','graffiti','billboard']:
        dest = folder/style
        title = 'SEATTLE' if style=='graffiti' else 'SEATTLE|WASHINGTON'
        subprocess.run(['swift','Portrait.swift',str(folder),str(dest),title,
                        'track:'+str(path),style],check=True)
        for index in (1,4):
            name = f'Behind-{index:06}.png'
            assert (dest/name).read_bytes()!=(folder/'layers'/name).read_bytes(),style
    assert (folder/'0.png').read_bytes()==sign(100)
