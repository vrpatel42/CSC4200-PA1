
#!/usr/bin/env python3
"""ETP/1 client -- CSC 4200/5200 PA1 starter (Python).

    ./etp-client --host HOST --port PORT --name NAME list
    ./etp-client --host HOST --port PORT --name NAME get REMOTE LOCAL
    ./etp-client --host HOST --port PORT --name NAME put LOCAL REMOTE

The argument handling is done for you. Everything marked TODO is yours.
This file must not import socket: use the transport module (the seam).


"""
import argparse
import sys
import traceback
import os
import hashlib
import tempfile

import etp
import transport                     # the seam: see src/transport.py

# Exit status (Specification, Section 10)
EXIT_OK, EXIT_SERVER_ERROR, EXIT_FAILURE, EXIT_DIGEST = 0, 1, 2, 3


def run(args):
    """Perform one session and return the exit status.

    TODO: connect; HELLO with args.name; the one command; BYE; wait for the
    server to close; close. Output rules are in Specification, Section 10:
    `list` prints the LIST_OK payload exactly, `put` prints the 64-hex-digit
    digest, and every diagnostic goes to standard error.
    """
    conn = None
    session_ready = False

    def read_response(expected_type):
        header = transport.recv_exact(conn, etp.HEADER_SIZE)
        version, mtype, status, reserved, length = etp.HEADER.unpack(header)

        if version != etp.VERSION:
            raise ValueError("Invalid response version")

        if length > etp.MAX_LEN:
            raise ValueError("Response payload too large")

        if mtype not in (expected_type, etp.ERROR):
            raise ValueError("Unexpected response type")

        if mtype == etp.PUT_OK and length != 32:
            raise ValueError("Invalid PUT_OK digest length")

        payload = transport.recv_exact(conn, length)

        if mtype == etp.ERROR:
            message = payload.decode("utf-8", errors="replace")
            print(f"Server ERROR {status}: {message}", file=sys.stderr)
            return mtype, status, payload

        if status != 0:
            raise ValueError("Success response has nonzero status")

        return mtype, status, payload

    def send_request(mtype, payload=b""):
        transport.send_all(conn, etp.encode(mtype, payload))

    def finish_session():
        send_request(etp.BYE)
        mtype, status, payload = read_response(etp.BYE_OK)

        if mtype != etp.BYE_OK:
            return EXIT_SERVER_ERROR

        if payload:
            raise ValueError("BYE_OK must have an empty payload")

        try:
            extra = transport.recv_exact(conn, 1)
            raise ValueError("Server did not close after BYE_OK")
        except transport.ConnectionClosed:
            pass
        except (ConnectionResetError, BrokenPipeError):
            pass

        return EXIT_OK

    try:
        if args.command == "put":
            with open(args.local, "rb") as file:
                data = file.read(etp.MAX_LEN + 1)

            remote_name = os.fsencode(args.remote)
            put_payload = (
                len(remote_name).to_bytes(2, "big")
                + remote_name
                + data
            )

            if len(put_payload) > etp.MAX_LEN:
                raise ValueError("PUT payload exceeds maximum length")

            local_digest = hashlib.sha256(data).digest()

        conn = transport.connect(args.host, args.port)

        send_request(etp.HELLO, args.name.encode("utf-8"))
        mtype, status, payload = read_response(etp.HELLO_OK)

        if mtype == etp.ERROR:
            return EXIT_SERVER_ERROR

        if not (1 <= len(payload) <= 64):
            raise ValueError("Invalid HELLO_OK server name")

        if not all(0x20 <= byte <= 0x7E for byte in payload):
            raise ValueError("Invalid HELLO_OK server name")

        session_ready = True

        if args.command == "list":
            send_request(etp.LIST)
            mtype, status, payload = read_response(etp.LIST_OK)

            if mtype == etp.ERROR:
                if status not in etp.FATAL_ERRORS:
                    finish_session()
                return EXIT_SERVER_ERROR

            result = finish_session()
            if result != EXIT_OK:
                return result

            sys.stdout.buffer.write(payload)
            sys.stdout.buffer.flush()
            return EXIT_OK

        if args.command == "get":
            send_request(etp.GET, os.fsencode(args.remote))
            mtype, status, payload = read_response(etp.GET_OK)

            if mtype == etp.ERROR:
                if status not in etp.FATAL_ERRORS:
                    finish_session()
                return EXIT_SERVER_ERROR

            local_path = os.path.abspath(args.local)
            local_dir = os.path.dirname(local_path)
            temp_path = None

            try:
                fd, temp_path = tempfile.mkstemp(
                    prefix=".etp-get-",
                    dir=local_dir
                )

                with os.fdopen(fd, "wb") as file:
                    file.write(payload)

                result = finish_session()
                if result != EXIT_OK:
                    return result

                os.replace(temp_path, local_path)
                temp_path = None
                return EXIT_OK

            finally:
                if temp_path is not None:
                    try:
                        os.unlink(temp_path)
                    except OSError:
                        pass

        if args.command == "put":
            send_request(etp.PUT, put_payload)
            mtype, status, payload = read_response(etp.PUT_OK)

            if mtype == etp.ERROR:
                if status not in etp.FATAL_ERRORS:
                    finish_session()
                return EXIT_SERVER_ERROR

            if payload != local_digest:
                print("PUT digest mismatch", file=sys.stderr)
                finish_session()
                return EXIT_DIGEST

            result = finish_session()
            if result != EXIT_OK:
                return result

            print(payload.hex())
            return EXIT_OK

        raise ValueError("Unknown command")

    except (OSError, ValueError, OverflowError,
            transport.ConnectionClosed) as exc:
        print(f"etp-client: {exc}", file=sys.stderr)
        return EXIT_FAILURE

    finally:
        if conn is not None:
            try:
                transport.close(conn)
            except OSError:
                pass


def main():
    ap = argparse.ArgumentParser(description="ETP/1 client")
    ap.add_argument("--host", required=True)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--name", required=True)
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    g = sub.add_parser("get")
    g.add_argument("remote")
    g.add_argument("local")
    p = sub.add_parser("put")
    p.add_argument("local")
    p.add_argument("remote")
    try:
        args = ap.parse_args()
    except SystemExit as e:
        return EXIT_FAILURE if e.code else EXIT_OK     # bad arguments -> 2; --help -> 0
    try:
        return run(args)
    except Exception:                                  # a bug is never "server said ERROR"
        traceback.print_exc()
        return EXIT_FAILURE


if __name__ == "__main__":
    sys.exit(main())
