"""Run both MTG Scanner development servers on Linux or macOS."""

import os
import shutil
import signal
import subprocess
import sys
import time
from contextlib import suppress
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SERVICES = (
    ("Backend", "server", ("uv", "run", "--locked", "python", "src/main.py")),
    ("Frontend", "client", ("npm", "run", "dev")),
)


def stop_services(processes):
    for process in processes.values():
        with suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGTERM)

    deadline = time.monotonic() + 5
    for process in processes.values():
        try:
            process.wait(timeout=max(0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            with suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
            process.wait()


def main():
    for _, _, command in SERVICES:
        if shutil.which(command[0]) is None:
            print(f"Install {command[0]} before starting the app.", file=sys.stderr)
            return 1

    received_signal = None

    def request_stop(signum, _frame):
        nonlocal received_signal
        received_signal = signum

    signal.signal(signal.SIGINT, request_stop)
    signal.signal(signal.SIGTERM, request_stop)
    processes = {}
    try:
        for name, directory, command in SERVICES:
            if received_signal is not None:
                break
            processes[name] = subprocess.Popen(
                command, cwd=ROOT / directory, start_new_session=True
            )

        if received_signal is None:
            print("Open http://localhost:5173 when the servers are ready.", flush=True)
        while received_signal is None:
            for name, process in processes.items():
                status = process.poll()
                if status is not None:
                    print(
                        f"{name} exited ({status}). Stopping the app.", file=sys.stderr
                    )
                    return status if status > 0 else 1
            time.sleep(0.2)
        return 128 + received_signal
    except OSError as error:
        print(f"Could not start the app: {error}", file=sys.stderr)
        return 1
    finally:
        stop_services(processes)


if __name__ == "__main__":
    sys.exit(main())
