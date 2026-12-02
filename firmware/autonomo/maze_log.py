"""Registro limitado em JSONL; gravado somente com motores parados."""
import json
import os
import maze_config as cfg


class RunLog:
    def __init__(self, path, metadata, max_records=1200):
        self.file = None
        self.count = 0
        self.max_records = max_records
        try:
            previous = path + '.previous'
            try:
                os.stat(path)
            except OSError:
                pass
            else:
                try:
                    os.remove(previous)
                except OSError:
                    pass
                os.rename(path, previous)
            self.file = open(path, 'w')
            self._write(dict(event='inicio', config=metadata))
        except OSError as error:
            self._disable(error)

    def _disable(self, error):
        if cfg.CONSOLE_TELEMETRY:
            print('REGISTRO_INDISPONIVEL', str(error))
        if self.file is not None:
            try:
                self.file.close()
            except OSError:
                pass
        self.file = None

    def _write(self, record):
        if self.file is not None:
            try:
                self.file.write(json.dumps(record) + '\n')
                self.file.flush()
            except OSError as error:
                self._disable(error)

    def sample(self, elapsed_ms, frame, action, lp, rp, duration):
        if self.count < self.max_records:
            self._write(dict(ms=elapsed_ms, front=frame['front'], left=frame['left'],
                             right=frame['right'], action=action, lp=lp, rp=rp, pulse_ms=duration))
            self.count += 1

    def finish(self, elapsed_ms, reason):
        self._write(dict(event='fim', ms=elapsed_ms, reason=reason, samples=self.count))
        if self.file is not None:
            try:
                self.file.close()
            except OSError as error:
                if cfg.CONSOLE_TELEMETRY:
                    print('ERRO_FECHANDO_REGISTRO', str(error))
            self.file = None
