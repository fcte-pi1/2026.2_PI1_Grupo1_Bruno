"""Acesso ao MicroPython via raw REPL, sem soft reset nem execucao de boot.py.

Backup copia arquivos, nao constitui uma imagem completa da flash.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.tools' / 'python-packages'))
import serial


class Board:
    def __init__(self, port):
        self.serial = serial.Serial(baudrate=115200, timeout=0.1, write_timeout=2)
        self.serial.dtr = True
        self.serial.rts = False
        self.serial.port = port

    def read_until(self, marker, timeout=10):
        end = time.monotonic() + timeout
        data = bytearray()
        while time.monotonic() < end:
            data += self.serial.read(1)
            if data.endswith(marker):
                return bytes(data[:-len(marker)])
            if len(data) > 2_000_000:
                raise RuntimeError('Resposta serial excedeu o limite')
        raise TimeoutError(f'Sem resposta esperada {marker!r}; recebidos {len(data)} bytes')

    def __enter__(self):
        self.serial.open()
        try:
            self.serial.write(b'\r\x03\x03')
            time.sleep(0.15)
            self.serial.reset_input_buffer()
            self.serial.write(b'\x01')
            self.read_until(b'raw REPL; CTRL-B to exit\r\n>', 3)
            return self
        except BaseException:
            self.serial.close()
            raise

    def execute(self, code, timeout=10):
        data = code.encode('utf-8')
        for i in range(0, len(data), 128):
            self.serial.write(data[i:i + 128])
            time.sleep(0.005)
        self.serial.write(b'\x04')
        acknowledgement = self.serial.read(2)
        if acknowledgement != b'OK':
            raise RuntimeError(f'Raw REPL nao confirmou o codigo: {acknowledgement!r}')
        result = self.read_until(b'\x04', timeout)
        errors = self.read_until(b'\x04', timeout)
        self.read_until(b'>', 2)
        if errors:
            raise RuntimeError(errors.decode('utf-8', errors='replace'))
        return result

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type:
                self.serial.write(b'\x03\x03')
                time.sleep(0.1)
            self.serial.write(b'\x02')
        finally:
            self.serial.close()


def backup(board, destination):
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    # Nao importa nem executa os arquivos recuperados.
    raw = board.execute('''import os, json
def _walk_backup(path, depth=0):
    if depth > 8:
        raise ValueError("Arvore muito profunda")
    result = []
    for name in os.listdir(path):
        full = path.rstrip('/') + '/' + name
        stat = os.stat(full)
        if stat[0] & 0x4000:
            result.extend(_walk_backup(full, depth + 1))
        else:
            result.append([full, stat[6]])
    return result
print(json.dumps(_walk_backup('/')))
''')
    files = json.loads(raw)
    if sum(size for _, size in files) > 2_000_000:
        raise ValueError('Backup excede o limite de 2 MB; revisar a lista antes de prosseguir')
    manifest = []
    for remote, size in files:
        if not 0 <= size <= 262144:
            raise ValueError('Arquivo maior que o limite por arquivo')
        relative = PurePosixPath(remote.lstrip('/'))
        if any(part in ('..', '.') or ':' in part or '\\' in part for part in relative.parts):
            raise ValueError('Caminho remoto inesperado')
        target = (destination / str(relative)).resolve()
        if not target.is_relative_to(destination):
            raise ValueError('Destino fora da pasta de backup')
        content = bytearray()
        for offset in range(0, size, 1024):
            code = ("import binascii\n"
                    f"with open({remote!r}, 'rb') as _bf:\n"
                    f"    _bf.seek({offset})\n"
                    "    print(binascii.hexlify(_bf.read(1024)).decode())\n")
            content.extend(bytes.fromhex(board.execute(code).decode().strip()))
        if len(content) != size:
            raise ValueError(f'Tamanho divergente: {remote}')
        local_hash = hashlib.sha256(content).hexdigest()
        code = ("import hashlib, binascii\n"
                f"with open({remote!r}, 'rb') as _bf:\n"
                "    _bh = hashlib.sha256()\n"
                "    while True:\n"
                "        _chunk = _bf.read(1024)\n"
                "        if not _chunk: break\n"
                "        _bh.update(_chunk)\n"
                "print(binascii.hexlify(_bh.digest()).decode())\n")
        remote_hash = board.execute(code).decode().strip()
        if local_hash != remote_hash:
            raise ValueError(f'SHA256 divergente: {remote}')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        manifest.append({'path': remote, 'bytes': size, 'sha256': local_hash})
        print(f'Copiado e verificado: {remote} ({size} bytes)')
    (destination / '_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(f'Backup de arquivos concluido: {destination}')


def put_file(board, local_file, remote_name, replace=False):
    remote_name = '/' + remote_name.lstrip('/')
    if '/' in remote_name[1:] or not remote_name.endswith('.py'):
        raise ValueError('Upload permitido somente para arquivos .py na raiz')
    content = Path(local_file).read_bytes()
    if len(content) > 65536:
        raise ValueError('Arquivo excede 64 KB')
    exists = json.loads(board.execute(
        "import os, json\nprint(json.dumps(" + repr(remote_name[1:]) + " in os.listdir('/')))\n"))
    if exists and not replace:
        raise FileExistsError(remote_name)
    temporary = remote_name + '.upload-' + uuid.uuid4().hex[:8]
    board.execute(f"with open({temporary!r}, 'wb') as _uf:\n    pass\n")
    for offset in range(0, len(content), 512):
        payload = content[offset:offset + 512].hex()
        board.execute("import binascii\n" + f"with open({temporary!r}, 'ab') as _uf:\n"
                      + f"    _uf.write(binascii.unhexlify({payload!r}))\n")
    digest = board.execute("import hashlib, binascii\n" + f"with open({temporary!r}, 'rb') as _uf:\n"
                           + "    print(binascii.hexlify(hashlib.sha256(_uf.read()).digest()).decode())\n").decode().strip()
    if digest != hashlib.sha256(content).hexdigest():
        raise ValueError('SHA256 divergente no upload; original preservado')
    if exists:
        backup_name = remote_name + '.bak-' + uuid.uuid4().hex[:8]
        board.execute(f"import os\nos.rename({remote_name!r}, {backup_name!r})\n")
        print('Versao anterior preservada em', backup_name)
    board.execute(f"import os\nos.rename({temporary!r}, {remote_name!r})\nos.sync()\n")
    print(f'Gravado e verificado: {remote_name} ({len(content)} bytes)')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', default='COM3')
    sub = parser.add_subparsers(dest='action', required=True)
    p = sub.add_parser('backup')
    p.add_argument('destination')
    p = sub.add_parser('exec')
    p.add_argument('file', type=Path)
    p.add_argument('--timeout', type=float, default=10)
    p = sub.add_parser('put')
    p.add_argument('file', type=Path)
    p.add_argument('--name', required=True)
    p.add_argument('--replace', action='store_true')
    args = parser.parse_args()
    with Board(args.port) as board:
        if args.action == 'backup':
            backup(board, args.destination)
        elif args.action == 'exec':
            print(board.execute(args.file.read_text(encoding='utf-8'), args.timeout).decode('utf-8', errors='replace'))
        elif args.action == 'put':
            put_file(board, args.file, args.name, args.replace)


if __name__ == '__main__':
    main()
