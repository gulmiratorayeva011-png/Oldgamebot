"""Sinovlar uchun kichik PostgreSQL klienti (asyncpg kerak emas).

Kengaytirilgan protokoldan foydalanadi va parametr turlarini asyncpg kabi qat'iy tekshiradi.
Faqat mahalliy, "trust" rejimidagi sinov bazasi uchun.
"""
import os
import re
import socket
import struct
from contextlib import asynccontextmanager
from datetime import date, datetime
from decimal import Decimal

PARAM = re.compile(r"(?<![:\w\\]):(\w+)(?!:)")   # SQLAlchemy text() bilan bir xil qoida
TYPES = {16: bool, 20: int, 21: int, 23: int, 25: str, 1043: str, 1082: date, 1184: datetime}


class PgError(Exception):
    pass


class Pg:
    def __init__(self, dbname="postgres"):
        self.sock = socket.create_connection((os.environ.get("PGHOST", "127.0.0.1"),
                                              int(os.environ.get("PGPORT", "55432"))), timeout=30)
        body = struct.pack("!I", 196608) + f"user\0{os.environ.get('PGUSER', 'nobody')}\0database\0{dbname}\0\0".encode()
        self.sock.sendall(struct.pack("!I", len(body) + 4) + body)
        self._until_ready()

    def _read(self, n):
        data = b""
        while len(data) < n:
            chunk = self.sock.recv(n - len(data))
            if not chunk:
                raise PgError("ulanish uzildi")
            data += chunk
        return data

    def _send(self, kind, body=b""):
        self.sock.sendall(kind + struct.pack("!I", len(body) + 4) + body)

    def _until_ready(self):
        messages, error = [], None
        while True:
            kind = self._read(1)
            body = self._read(struct.unpack("!I", self._read(4))[0] - 4)
            if kind == b"E":
                error = next(p[1:].decode() for p in body.split(b"\0") if p[:1] == b"M")
            messages.append((kind, body))
            if kind == b"Z":
                if error:
                    raise PgError(error)
                return messages

    def script(self, sql):
        self._send(b"Q", sql.encode() + b"\0")
        self._until_ready()

    def query(self, sql, params):
        names = []

        def number(match):
            if match[1] not in names:
                names.append(match[1])
            return f"${names.index(match[1]) + 1}"

        sql = PARAM.sub(number, sql)
        missing = set(names) - set(params)
        if missing:
            raise PgError(f"parametr berilmagan: {missing}")
        self._send(b"P", b"\0" + sql.encode() + b"\0" + struct.pack("!H", 0))
        self._send(b"D", b"S\0")
        self._send(b"S")
        oids = []
        for kind, body in self._until_ready():
            if kind == b"t":
                oids = list(struct.unpack(f"!{(len(body) - 2) // 4}I", body[2:]))
        bind = b"\0\0" + struct.pack("!HH", 0, len(names))
        for name, oid in zip(names, oids):
            value = params[name]
            if value is None:
                bind += struct.pack("!i", -1)
                continue
            if oid in TYPES and type(value) is not TYPES[oid]:
                raise PgError(f"asyncpg turi mos emas: :{name} kutilgan {TYPES[oid].__name__}, {type(value).__name__} keldi")
            raw = ("t" if value else "f") if isinstance(value, bool) else str(value)
            data = raw.encode()
            bind += struct.pack("!i", len(data)) + data
        self._send(b"B", bind + struct.pack("!H", 0))
        self._send(b"D", b"P\0")
        self._send(b"E", b"\0" + struct.pack("!I", 0))
        self._send(b"S")
        columns, rows = [], []
        for kind, body in self._until_ready():
            if kind == b"T":
                pos = 2
                for _ in range(struct.unpack("!H", body[:2])[0]):
                    end = body.index(b"\0", pos)
                    columns.append((body[pos:end].decode(), struct.unpack("!I", body[end + 7:end + 11])[0]))
                    pos = end + 19
            elif kind == b"D":
                pos, row = 2, {}
                for name, oid in columns:
                    size = struct.unpack("!i", body[pos:pos + 4])[0]
                    pos += 4
                    if size < 0:
                        row[name] = None
                        continue
                    row[name] = self._decode(body[pos:pos + size].decode(), oid)
                    pos += size
                rows.append(row)
        return rows

    @staticmethod
    def _decode(text, oid):
        if oid == 16:
            return text == "t"
        if oid in (20, 21, 23):
            return int(text)
        if oid == 1700:
            return Decimal(text)
        if oid == 1184:
            return datetime.fromisoformat(text)
        if oid == 1082:
            return date.fromisoformat(text)
        return text

    def close(self):
        self.sock.close()


class Connection:
    def __init__(self, pg):
        self.pg = pg

    async def all(self, sql, /, **params):
        return self.pg.query(sql, params)

    async def one(self, sql, /, **params):
        rows = self.pg.query(sql, params)
        return rows[0] if rows else None


class Database:
    def __init__(self, dbname):
        self.dbname = dbname

    @asynccontextmanager
    async def tx(self):
        pg = Pg(self.dbname)
        try:
            pg.script("BEGIN")
            yield Connection(pg)
            pg.script("COMMIT")
        finally:
            pg.close()
