"""Run a reproducible local filter comparison."""

import argparse
import csv
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlsplit

import numpy as np
from dsp import DEMO_RATE, example, process, wave_bytes

WEB = Path(__file__).resolve().with_name("web")
ASSETS = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
          "/app.js": ("app.js", "text/javascript")}


class Handler(BaseHTTPRequestHandler):
    def send(self, status, payload, mime="application/json"):
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        try:
            target = urlsplit(self.path)
            if target.path in ASSETS:
                file, mime = ASSETS[target.path]
                self.send(200, (WEB / file).read_bytes(), mime + "; charset=utf-8")
                return
            if target.path not in {"/api/compare", "/api/audio"}:
                self.send(404, {"error": "Unknown route."})
                return
            parameters = {key: values[0] for key, values in parse_qs(target.query, max_num_fields=5).items()}
            clean, noisy = example(int(parameters.get("seed", "42")))
            report, filtered = process(clean, noisy, DEMO_RATE, float(parameters.get("cutoff", "700")),
                                       int(parameters.get("taps", "63")))
            if target.path == "/api/compare":
                self.send(200, report)
            else:
                variants = {"noisy": noisy, "filtered": filtered}
                choice = parameters.get("kind", "")
                if choice not in variants:
                    raise ValueError("Choose noisy or filtered audio.")
                scale = max(float(np.max(np.abs(noisy))), float(np.max(np.abs(filtered))))
                self.send(200, wave_bytes(variants[choice], DEMO_RATE, scale), "audio/wav")
        except (ValueError, OverflowError) as error:
            self.send(400, {"error": str(error)})
        except (BrokenPipeError, ConnectionResetError):
            pass


def load(path):
    if not path.is_file() or path.stat().st_size > 4 * 1024 * 1024:
        raise ValueError("Choose a regular UTF-8 CSV of at most 4 MiB.")
    clean, measured = [], []
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.reader(source, strict=True)
        if next(rows, None) != ["reference", "observed"]:
            raise ValueError("Use the CSV header reference,observed.")
        for line in rows:
            if len(line) != 2 or len(clean) >= 100_000:
                raise ValueError("Use exactly two columns and at most 100,000 rows.")
            clean.append(float(line[0]))
            measured.append(float(line[1]))
    return clean, measured


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo")
    demo.add_argument("--seed", type=int, default=42)
    analyze = commands.add_parser("analyze")
    analyze.add_argument("file", type=Path)
    analyze.add_argument("--rate", type=int, required=True)
    for command in (demo, analyze):
        command.add_argument("--cutoff", type=float, default=700)
        command.add_argument("--taps", type=int, default=63)
    serve = commands.add_parser("serve")
    serve.add_argument("--port", default=8213, type=int)
    args = parser.parse_args()
    try:
        if args.command == "serve":
            if not 1 <= args.port <= 65535:
                raise ValueError("Choose a port from 1 to 65535.")
            with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
                print(f"SoundField is available at http://127.0.0.1:{args.port}/", flush=True)
                try:
                    server.serve_forever()
                except KeyboardInterrupt:
                    pass
            return 0
        reference, observed = example(args.seed) if args.command == "demo" else load(args.file)
        report, _ = process(reference, observed, getattr(args, "rate", DEMO_RATE), args.cutoff, args.taps)
        print(json.dumps(report, indent=2))
        return 0
    except (OSError, ValueError, csv.Error) as error:
        print(f"SoundField: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
