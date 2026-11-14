# PA1 — ETP/1 Client and Server

**Student:** Vraj Patel (vrpatel42)  
**Course:** CSC 4200 — Fall 2026  
**Language:** Python  
**Submitted commit:** `git rev-parse HEAD` (replace with the actual SHA before submitting)

## Build and run

I used Python 3 on Ubuntu Linux to build and test my project.

To build the project:

make build

To start the server:

make run-server PORT=9090 ROOT=testroot

In another terminal, I can run the client:

./etp-client --host 127.0.0.1 --port 9090 --name eagle01 list

To upload a file:

./etp-client --host 127.0.0.1 --port 9090 --name eagle01 put scratch/photo.bin photo.bin


To download a file:

./etp-client --host 127.0.0.1 --port 9090 --name eagle01 get photo.bin scratch/copy.bin

To run the provided tests:

make check

The project uses Python's standard library for the networking and protocol code. I used tcpdump to capture packets for my analysis.

## What works and what does not

My server and client passed all the execution tests in the provided self-check.

Execution: 30 / 30 points
Build and repository: 9 / 10

All 18 server tests and all 6 client tests passed.

The project supports HELLO, LIST, GET, PUT, and BYE. It also handles invalid requests, fragmented TCP messages, multiple clients, and file transfers.

The self-check did not report any failed execution tests.

I lost one repository point because my commit history did not meet the required number of commits across three different days.

My packet capture contains two TCP connections, one PUT and one GET. The GET session was recognized as complete by the self-check.

The automated tests passed, but my documentation and packet analysis are still subject to manual grading.

## Files

| File | What it is |
|---|---|
| `src/etp.py` | ETP/1 protocol constants and message handling |
| `src/transport.py` | Transport interface |
| `src/transport_tcp.py` | TCP transport and exact-byte reading |
| `src/server.py` | Server implementation |
| `src/client.py` | Client implementation |
| `etp-server` | Server launcher |
| `etp-client` | Client launcher |
| `Makefile` | Build, run, and test commands |
| `README.md` | Project instructions and test results |
| `DESIGN.md` | Design document |
| `AI_USE.md` | AI-use disclosure and log |
| `evidence/pa1-capture.pcap` | Packet capture of my PUT and GET sessions |
| `evidence/time-wait.txt` | Saved TIME-WAIT command output |
| `evidence/ANALYSIS.md` | My packet capture analysis |

## Authorship statement

I am the author of this submission. Except where this README or `AI_USE.md` says otherwise, I wrote, or rewrote and understand, every part of it — code, documents, and evidence — and I can explain any line of it to the instructor or GTA.

I am responsible for its correctness, including any part a generative AI tool helped me produce. My use of AI tools is disclosed in `AI_USE.md`. The capture and measurements in `evidence/` come from my own programs, run by me.

**Signed:** Vraj Patel   **Date:** November 13, 2026