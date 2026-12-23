"""Decode Audacity aup3/aup4 binary project XML into plain XML text."""
import sqlite3, struct, sys

def decode(dict_blob, doc_blob):
    names = {}
    out = []
    stack = []
    charsize = 2

    def rd_str(buf, pos, n):
        raw = buf[pos:pos + n]
        enc = {1: 'latin-1', 2: 'utf-16-le', 4: 'utf-32-le'}[charsize]
        return raw.decode(enc), pos + n

    # dictionary
    p = 0
    while p < len(dict_blob):
        t = dict_blob[p]; p += 1
        if t == 0:
            charsize = dict_blob[p]; p += 1
        elif t == 15:
            i, n = struct.unpack_from('<HH', dict_blob, p); p += 4
            s, p = rd_str(dict_blob, p, n)
            names[i] = s
        else:
            raise ValueError(f'dict type {t} at {p}')

    buf = doc_blob
    p = 0
    tag_open = False

    def esc(s):
        return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')

    def close_open():
        nonlocal tag_open
        if tag_open:
            out.append('>')
            tag_open = False

    depth = 0
    while p < len(buf):
        t = buf[p]; p += 1
        if t == 0:
            charsize = buf[p]; p += 1
        elif t == 1:  # start tag
            (i,) = struct.unpack_from('<H', buf, p); p += 2
            close_open()
            out.append('\n' + '  ' * depth + '<' + names[i])
            stack.append(names[i]); depth += 1
            tag_open = True
        elif t == 2:  # end tag
            (i,) = struct.unpack_from('<H', buf, p); p += 2
            depth -= 1
            if tag_open:
                out.append('/>'); tag_open = False
            else:
                out.append('\n' + '  ' * depth + '</' + names[i] + '>')
            stack.pop()
        elif t == 3:  # string attr
            i, n = struct.unpack_from('<Hi', buf, p); p += 6
            s, p = rd_str(buf, p, n)
            out.append(f' {names[i]}="{esc(s)}"')
        elif t == 4:
            i, v = struct.unpack_from('<Hi', buf, p); p += 6
            out.append(f' {names[i]}="{v}"')
        elif t == 5:
            i, v = struct.unpack_from('<HB', buf, p); p += 3
            out.append(f' {names[i]}="{int(v)}"')
        elif t == 6:
            i, v = struct.unpack_from('<Hi', buf, p); p += 6
            out.append(f' {names[i]}="{v}"')
        elif t == 7:
            i, v = struct.unpack_from('<Hq', buf, p); p += 10
            out.append(f' {names[i]}="{v}"')
        elif t == 8:
            i, v = struct.unpack_from('<HI', buf, p); p += 6
            out.append(f' {names[i]}="{v}"')
        elif t == 9:
            i, v, d = struct.unpack_from('<Hfi', buf, p); p += 10
            out.append(f' {names[i]}="{v:.{max(d,0)}f}"' if d >= 0 else f' {names[i]}="{v}"')
        elif t == 10:
            i, v, d = struct.unpack_from('<Hdi', buf, p); p += 14
            out.append(f' {names[i]}="{v!r}"')
        elif t in (11, 12):  # data / raw
            (n,) = struct.unpack_from('<i', buf, p); p += 4
            s, p = rd_str(buf, p, n)
            if t == 11:
                close_open()
                out.append(esc(s))
            else:
                close_open()
                out.append(s)
        elif t in (13, 14):
            pass
        elif t == 16:  # binary attribute (aup4): id, int32 length, bytes
            i, n = struct.unpack_from('<Hi', buf, p); p += 6 + n
            out.append(f' {names[i]}="[binary {n} bytes]"')
        else:
            raise ValueError(f'doc type {t} at {p - 1}')
    return ''.join(out)

if __name__ == '__main__':
    path, dst = sys.argv[1], sys.argv[2]
    c = sqlite3.connect(path)
    d, doc = c.execute('select dict, doc from project').fetchone()
    xml = decode(d, doc)
    open(dst, 'w', encoding='utf-8').write(xml)
    print(len(xml))
