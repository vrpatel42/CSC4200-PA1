# PA1 Design — ETP/1 Client and Server

## 1. Architecture

I divided my project into separate files so the protocol, networking, and client/server logic are easier to understand.

- `src/etp.py` — Contains the ETP/1 protocol constants and message encoding/decoding.
- `src/transport.py` — Defines the transport interface.
- `src/transport_tcp.py` — Handles TCP communication and reading exact numbers of bytes.
- `src/server.py` — Handles client sessions, file requests, and protocol errors.
- `src/client.py` — Sends client requests and processes server responses.

The client and server use the protocol module to format messages and the transport module to communicate over TCP.

## 2. The transport seam

I used transport.py as the transport seam. It imports transport_tcp.py, which handles the TCP connections.

My transport has six functions:

listen() — Creates a TCP listener and uses SO_REUSEADDR.

accept() — Accepts a client connection.

connect() — Connects the client to the server.

send_all() — Sends all the data.

recv_exact() — Keeps reading until the requested number of bytes is received.

close() — Shuts down the sending side, waits briefly for remaining data, and closes the connection.

I kept the socket operations in transport_tcp.py. My client and server use transport.py instead of importing TCP directly.

For PA2, I would change the import in transport.py to use the new transport. The ETP protocol and client/server logic would stay the same as long as the new transport uses the same six functions.

## 3. Framing

TCP sends a stream of bytes, so one TCP read does not always contain one complete ETP message.

My code uses `recv_exact()` to read the required number of bytes. It first reads the 8-byte ETP header and then reads the payload based on the LENGTH field.

This handles messages that arrive in smaller pieces or multiple messages sent together. The server also checks the VERSION and LENGTH fields before processing the payload.

Checking the length first helps prevent the server from accepting oversized messages.

## 4. Concurrency

My server can handle multiple clients at the same time. The self-check confirmed that it can serve eight clients while two other clients are stalled.

A stalled client does not prevent other clients from making progress.

## 5. Errors and disconnects

My server handles fatal and non-fatal protocol errors differently.

For non-fatal errors, such as NOT_FOUND or BAD_NAME, the server sends an error response and allows the session to continue.

For fatal errors, such as an unsupported protocol version, an oversized message, or a request before HELLO, the server sends an error and closes the connection.

If a client disconnects during a transfer, the server handles the connection failure without crashing the whole program.

My client uses different exit codes depending on the result:

- `0` — Successful operation.
- `1` — Server returned an error.
- `2` — Connection or transport failure.
- `3` — File digest mismatch.

These behaviors were checked by the provided tests.

## 6. Threat model

An attacker could connect to the ETP server and send invalid requests or try to access files outside the server directory. My server protects against path traversal by rejecting invalid filenames, which was confirmed by test S08. It also rejects oversized message lengths before accepting the payload, as checked by S13. However, ETP/1 does not provide encryption or user authentication, so it is not suitable for transferring private files over an untrusted network without additional protection.

## 7. Testing

I ran the provided self-check using:

make check

My final results were:

Execution: 30 / 30 points
Build and repository: 9 / 10

All server and client execution tests passed.

I also tested a file upload and download using my client and server. I transferred a 262,144-byte file, downloaded it again, and compared the two files using `cmp`. The files were identical.

I used `tcpdump` to capture the PUT and GET sessions and analyzed the TCP handshake, message framing, retransmission, and connection closing.
