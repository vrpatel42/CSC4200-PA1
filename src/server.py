
#!/usr/bin/env python3
"""ETP/1 server -- CSC 4200/5200 PA1 starter (Python).

    ./etp-server --port PORT --root DIR [--bind ADDR]

The argument handling is done for you. Everything marked TODO is yours.
This file must not import socket: use the transport module (the seam).


"""
import argparse
import os
import sys
import threading
import hashlib
import tempfile
import stat
from datetime import datetime

import etp
import transport                     # the seam: see src/transport.py


log_lock = threading.Lock()


def handle_session(conn, peer, root):
    """Serve one client from HELLO to BYE (Specification, Sections 5-8).

    TODO: loop reading requests with etp.read_message, apply the checks in
    Section 8.1 in order, send exactly one response per request, log one line
    per response (Section 9), and close when the session ends -- for any reason.
    A failure here must end THIS session only, never the server.
    """
    state = "AWAIT_HELLO"
    names = {
        etp.HELLO: "HELLO",
        etp.LIST: "LIST",
        etp.GET: "GET",
        etp.PUT: "PUT",
        etp.BYE: "BYE"
    }

    def send_response(response_type, response_payload, response_status, request_type, request_length):
        transport.send_all(conn, etp.encode(response_type, response_payload, response_status))
        timestamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
        request_name = names.get(request_type, f"0x{request_type:02x}")
        with log_lock:
            print(f"{timestamp} {peer[0]}:{peer[1]} {request_name} {response_status} {request_length}", flush=True)

    def send_error(code, message, request_type, request_length):
        send_response(etp.ERROR, message.encode("utf-8")[:200], code, request_type, request_length)

    try:
        while True:
            try:
                version, mtype, status, length, payload = etp.read_message(conn, transport)
            except etp.MessageError as exc:
                send_error(exc.code, "Invalid ETP header", exc.mtype, exc.length)
                break

            if mtype not in names:
                send_error(etp.BAD_TYPE, "Invalid message type", mtype, length)
                continue

            if state == "AWAIT_HELLO" and mtype != etp.HELLO:
                send_error(etp.NOT_READY, "HELLO required", mtype, length)
                break

            if mtype == etp.HELLO:
                if state == "READY" or not (1 <= len(payload) <= 32 and all(0x21 <= byte <= 0x7e for byte in payload)):
                    send_error(etp.BAD_REQUEST, "Invalid HELLO request", mtype, length)
                    continue
                send_response(etp.HELLO_OK, b"ETP server 1.0", 0, mtype, length)
                state = "READY"
                continue

            if mtype == etp.LIST:
                if payload:
                    send_error(etp.BAD_REQUEST, "LIST payload must be empty", mtype, length)
                    continue
                try:
                    entries = []
                    with os.scandir(root) as directory:
                        for entry in directory:
                            name = os.fsencode(entry.name)
                            if etp.valid_name(name) and entry.is_file(follow_symlinks=False):
                                size = entry.stat(follow_symlinks=False).st_size
                                entries.append((name, size))
                    entries.sort(key=lambda item: item[0])
                    listing = b"".join(name + b"\t" + str(size).encode("ascii") + b"\n" for name, size in entries)
                    if len(listing) > etp.MAX_LEN:
                        raise ValueError("Listing exceeds maximum length")
                except (OSError, ValueError):
                    send_error(etp.SERVER_ERROR, "Cannot generate directory listing", mtype, length)
                    continue
                send_response(etp.LIST_OK, listing, 0, mtype, length)
                continue

            if mtype == etp.GET:
                if not etp.valid_name(payload):
                    send_error(etp.BAD_NAME, "Invalid file name", mtype, length)
                    continue
                path = os.path.join(root, os.fsdecode(payload))
                try:
                    file_info = os.lstat(path)
                except FileNotFoundError:
                    send_error(etp.NOT_FOUND, "File not found", mtype, length)
                    continue
                except OSError:
                    send_error(etp.SERVER_ERROR, "Cannot inspect file", mtype, length)
                    continue
                if not stat.S_ISREG(file_info.st_mode):
                    send_error(etp.NOT_FOUND, "File not found", mtype, length)
                    continue
                if file_info.st_size > etp.MAX_LEN:
                    send_error(etp.SERVER_ERROR, "File exceeds maximum length", mtype, length)
                    continue
                try:
                    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                    fd = os.open(path, flags)
                    with os.fdopen(fd, "rb") as file:
                        if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
                            raise OSError("Not a regular file")
                        data = file.read(etp.MAX_LEN + 1)
                    if len(data) > etp.MAX_LEN:
                        raise ValueError("File exceeds maximum length")
                except (OSError, ValueError):
                    send_error(etp.SERVER_ERROR, "Cannot read file", mtype, length)
                    continue
                send_response(etp.GET_OK, data, 0, mtype, length)
                continue

            if mtype == etp.PUT:
                if length < 2:
                    send_error(etp.BAD_REQUEST, "Invalid PUT payload", mtype, length)
                    continue
                name_length = int.from_bytes(payload[:2], "big")
                if name_length > length - 2:
                    send_error(etp.BAD_REQUEST, "Invalid PUT name length", mtype, length)
                    continue
                name = payload[2:2 + name_length]
                data = payload[2 + name_length:]
                if not etp.valid_name(name):
                    send_error(etp.BAD_NAME, "Invalid file name", mtype, length)
                    continue
                path = os.path.join(root, os.fsdecode(name))
                temp_path = None
                try:
                    try:
                        file_info = os.lstat(path)
                    except FileNotFoundError:
                        file_info = None
                    if file_info is not None and not (stat.S_ISREG(file_info.st_mode) or stat.S_ISLNK(file_info.st_mode)):
                        raise OSError("Target is not a regular file")
                    fd, temp_path = tempfile.mkstemp(prefix=".etp-", dir=root)
                    with os.fdopen(fd, "wb") as file:
                        file.write(data)
                    os.replace(temp_path, path)
                    temp_path = None
                except OSError:
                    send_error(etp.SERVER_ERROR, "Cannot store file", mtype, length)
                    continue
                finally:
                    if temp_path is not None:
                        try:
                            os.unlink(temp_path)
                        except OSError:
                            pass
                send_response(etp.PUT_OK, hashlib.sha256(data).digest(), 0, mtype, length)
                continue

            if mtype == etp.BYE:
                if payload:
                    send_error(etp.BAD_REQUEST, "BYE payload must be empty", mtype, length)
                    continue
                send_response(etp.BYE_OK, b"", 0, mtype, length)
                break

    except (transport.ConnectionClosed, OSError):
        pass
    finally:
        try:
            transport.close(conn)
        except OSError:
            pass


def main():
    ap = argparse.ArgumentParser(description="ETP/1 server")
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--root", required=True)
    ap.add_argument("--bind", default="127.0.0.1")
    args = ap.parse_args()
    if not os.path.isdir(args.root):
        print(f"etp-server: root directory {args.root!r} does not exist", file=sys.stderr)
        return 2

    # TODO: listen through the transport, then accept sessions forever,
    # serving each one so that a stalled client cannot delay the others
    # (Specification, Section 9: Concurrency).
    if not 1 <= args.port <= 65535:
        print("etp-server: port must be between 1 and 65535", file=sys.stderr)
        return 2
    try:
        listener = transport.listen(args.bind, args.port)
    except OSError as exc:
        print(f"etp-server: cannot listen: {exc}", file=sys.stderr)
        return 2

    try:
        while True:
            try:
                conn, peer = transport.accept(listener)
            except OSError as exc:
                print(f"etp-server: accept failed: {exc}", file=sys.stderr)
                continue
            worker = threading.Thread(
                target=handle_session,
                args=(conn, peer, args.root),
                daemon=True
            )
            worker.start()
    finally:
        listener.close()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
