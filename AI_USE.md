# AI Use Disclosure — PA1

_Generative AI is allowed on PA1 as a tutor, reviewer, debugging partner and
helper with tooling. It is not allowed to be the author of your work. See the PA1
brief, "AI, Authorship and You". Fill in every section. "None" is an acceptable
answer only if it is true._

## 1. Did you use generative AI on this assignment?

- [ ] No. I did not use any generative AI tool for any part of PA1.
- [Y] Yes, as described below.

## 2. Statement (the syllabus form)

> The author acknowledges the utilization of Chatgpt
> developed by OpenAI, in the preparation of this assignment. Chatgpt was used as follows:
Python socket programming, review my implementation, troubleshoot errors, understand test results, and analyze TCP packet captures. I also used ChatGPT to help organize and write my README, DESIGN, and packet analysis documents.

I used the explanations and suggestions to help complete my assignment and checked my implementation using the provided self-check and my own testing.

## 3. Log

## 3. Log

| # | What I asked | What I used | How I checked |
|---|---|---|---|
| 1 | Help understanding the ETP/1 protocol and assignment. | Explanations of headers, commands, and errors. | Compared with the specification. |
| 2 | Help with Python sockets and debugging. | Explanations and troubleshooting suggestions. | Ran `make check`. |
| 3 | Help with TCP packet capture. | Guidance on tcpdump, sequence numbers, and TCP closing. | Checked my own packet capture. |
| 4 | Help writing project documentation. | Drafts for README, DESIGN, and ANALYSIS. | Reviewed against my code and test results. |
| 5 | Help with Git and submission. | Commands for committing and checking files. | Verified using `git status` and `git log`. |

I reviewed the AI suggestions, compared them with the assignment requirements, and tested my implementation. My final execution score was **30/30**.

## 4. Where AI-produced material remains

ChatGPT helped draft or edit text in these files:

README.md — Build instructions, test results, file descriptions, and project summary.

DESIGN.md — Architecture, transport seam, framing, error handling, security, and testing explanations.

evidence/ANALYSIS.md — Packet capture analysis and explanations of TCP behavior.

AI_USE.md — Organization and wording of this disclosure.

ChatGPT also provided programming explanations, debugging guidance, and suggestions during development.
## 5. One thing the AI got wrong — or how you checked it

 I checked ChatGPT's suggestions against the ETP/1 specification and the provided tests instead of assuming everything was correct.

For example, when working on my packet analysis, some ETP header bytes were calculated from the specification rather than directly verified from the capture. I made sure these were described as expected values instead of claiming they were directly observed.

I also ran make check to verify my implementation.

My final results were:

Execution: 30 / 30 points
Build and repository: 9 / 10

I understand that passing the automated tests does not replace reviewing my code and documentation.