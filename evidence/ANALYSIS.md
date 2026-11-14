# PA1 Capture Analysis

I captured two ETP/1 sessions, one PUT and one GET, using tcpdump. I transferred a 256 KiB (262,144-byte) file and checked that the downloaded copy matched the original. Most of my analysis focuses on the GET session.

## How I captured it

I started the server on port 9090 and captured traffic on the loopback interface.

```bash
python3 src/server.py --port 9090 --root testroot
sudo tcpdump -i lo -s 200 -w evidence/pa1-capture.pcap 'tcp port 9090'

mkdir -p scratch
head -c 262144 /dev/urandom > scratch/photo.bin

./etp-client --host 127.0.0.1 --port 9090 --name eagle01 put scratch/photo.bin photo.bin
./etp-client --host 127.0.0.1 --port 9090 --name eagle01 get photo.bin scratch/copy.bin

cmp scratch/photo.bin scratch/copy.bin && echo identical
ss -tan state time-wait '( sport = :9090 or dport = :9090 )' > evidence/time-wait.txt
```

I stopped tcpdump using Ctrl+C. The file comparison printed `identical`, and the capture contained 53 packets across two TCP connections.

## Facts

```etp-facts
server_port: 9090
client_port: 52646
client_isn: 2740309698
server_isn: 2300431966
client_mss: 65495
server_to_client_payload_bytes: 295462
server_to_client_data_segments: 11
first_fin_from: server
```

## Q1. TCP Handshake

My GET connection used the normal three-way handshake.

- **Frame 25:** Client sent SYN, sequence number 2740309698.
- **Frame 26:** Server replied with SYN-ACK, sequence number 2300431966 and ACK 2740309699.
- **Frame 27:** Client sent ACK 2300431967, completing the handshake.

The ACK numbers increase by one because SYN uses one sequence number. The client MSS was 65495 bytes, which is large because I used the Linux loopback interface.

## Q2. ETP/1 Messages

The client requested `photo.bin` in **frame 32**, and the server started sending GET_OK in **frame 33**.

The expected GET header is:

`01 03 00 00 00 00 00 09`

This means version 1, GET type (`0x03`), status 0, reserved 0, and payload length 9 for the filename.

The expected GET_OK header is:

`01 83 00 00 00 04 00 00`

This means version 1, GET_OK type (`0x83`), status 0, reserved 0, and payload length 262,144 bytes.

These header values match the ETP/1 format and message sizes, but I still need to verify the actual hexadecimal bytes in the capture.

The server sent the following responses:

| Response | Bytes |
|---|---:|
| HELLO_OK | 22 |
| GET_OK | 262,152 |
| BYE_OK | 8 |
| Total unique payload | 262,182 |

Frame 40 shows a retransmission of 33,280 bytes that was already sent in frame 39.

So the total captured server-to-client payload was:

**262,182 + 33,280 = 295,462 bytes.**

I counted 11 server-to-client segments containing data, including the retransmission.

## Q3. TCP Is a Byte Stream

My GET_OK response was split into nine captured TCP data segments, including one retransmission.

The segment sizes were:

`32768, 32768, 61440, 33280, 33280, 33280, 47360, 21248, 8`

This shows that TCP does not keep application message boundaries. One ETP message can arrive in several pieces.

Because of this, my program uses `recv_exact()` in `src/transport_tcp.py`. It first reads the 8-byte header, then reads the payload based on LENGTH, as required by ETP/1 Specification Section 3.

## Q4. Connection Closing and TIME-WAIT

The server closed the GET connection first.

- **Frame 47:** Client sent BYE.
- **Frame 48:** Server replied with BYE_OK.
- **Frame 49:** Server sent the first FIN.
- **Frame 50:** Server retransmitted FIN.
- **Frame 52:** Client sent FIN.
- **Frame 53:** Server sent the final ACK.

The server's first FIN was at 04:56:26.474862, and the client's FIN was at 04:56:26.490984.

This matches ETP/1 Specification Section 5, rule 4, where the server closes after BYE_OK and the client waits for EOF before closing.

Since the server closed first, I expect its connection to enter TIME-WAIT for about 60 seconds. This helps prevent old packets from affecting new connections. The server uses `SO_REUSEADDR` to allow restarting without unnecessary binding problems.

I saved the TIME-WAIT check in `evidence/time-wait.txt`, but its contents still need to be confirmed.

## Q5. What Someone Can See

Anyone looking at my capture can see IP addresses, ports, TCP flags, packet sizes, sequence numbers, and timing.

Since ETP/1 is not encrypted, they can also inspect application data such as my client name `eagle01`, filename `photo.bin`, and the transferred file size.

I used a 200-byte snapshot length, so tcpdump only saved the first 200 bytes of each packet, not the entire file.

TLS encryption would protect the file contents and ETP messages. However, information like IP addresses, ports, timing, and approximate transfer sizes could still be visible.

PA1 uses ETP/1 without TLS encryption.