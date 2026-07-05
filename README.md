<img width="1310" height="1062" alt="Screenshot 2026-07-05 at 13 03 55" src="https://github.com/user-attachments/assets/da64a15a-cbe6-44f0-8e8f-52a8c9ef99da" />
# ICS/SCADA Security Lab — Cyber-Attack Simulation & Defense Plan

> Master's thesis · Rakovski National Defence College · Cybersecurity · 2026
> **Author:** Radoslav Vasilev Rusokanski · **Supervisor:** Col. Assoc. Prof. Ivan Chakarov, PhD

A hands-on industrial control system (ICS/SCADA) security lab built on real
**Raspberry Pi** hardware. The project runs **seven structured cyber-attacks**
against an OpenPLC + Scada-LTS pump-station process over **Modbus/TCP**, each mapped
to **MITRE ATT&CK for ICS**, then designs and **verifies a four-layer defense-in-depth
plan** aligned with **ISA/IEC 62443** and **NIST SP 800-82**.

Because the controller drives physical actuators (a relay and status LEDs), every
attack and every defense produces a result that **cannot be faked** — the relay
either closes the circuit or it does not.

---

## ⚠️ Disclaimer — Ethical & Legal

This repository is **strictly for educational and research purposes**. All attacks were
performed **only on the author's own, fully isolated, air-gapped lab**, with no connection
to the internet or to any production system. The ransomware component (Attack 7) is a
**controlled simulation** — it only renames files, with no real cryptography.

Do **not** use anything here against systems you do not own or lack **explicit written
authorization** to test. Unauthorized access to computer systems is a crime. The author
accepts no liability for misuse. **For educational and authorized testing only.**

---

## Lab Architecture

The testbed follows the **Purdue model** for industrial network segmentation:

| Level | Component | Role |
|-------|-----------|------|
| IT | Kali Linux (attacker) | source of the attacks |
| 2/3 | Raspberry Pi 5 · Scada-LTS + Historian | SCADA / HMI, data storage |
| 1 | Raspberry Pi 4 · OpenPLC Runtime | programmable controller, Modbus/TCP :502 |
| 0 | GPIO: HC-SR04, DHT22, relay, LEDs | physical sensors and actuators |

**Simulated process:** a pump station — tank level (0–100%), temperature and humidity,
a relay-driven valve, and status LEDs. Alarm thresholds: level 15–85%, temperature > 55 °C.

## Simulated Attacks (MITRE ATT&CK for ICS)

| # | Attack | Technique | Effect |
|---|--------|-----------|--------|
| 1 | Network reconnaissance | T0888 / T0846 | assets discovered in ~18 s |
| 2 | Man-in-the-Middle capture | T0842 / T0802 | 100% plaintext traffic |
| 3 | Unauthorized Modbus write | T0855 | physical effect in ~0.8 s |
| 4 | Denial of Service on the HMI | T0826 | HMI made unavailable |
| 5 | Automated data collection | T0802 | full process profile |
| 6 | Config theft + stealth manipulation | T0877 / T0873 | manipulation below the alarm threshold |
| 7 | Ransomware on the HMI (simulation) | T0886 / T0826 | operator loses visibility |

## Defense Plan (Defense-in-Depth)

1. **Network segmentation** — nftables default-deny, IT/OT boundary, jump server with MFA
2. **Protocol hardening** — Modbus function allowlist, HTTPS/TLS for the HMI, disabling insecure services
3. **Endpoint hardening** — change default passwords, least-privilege roles, immutable backups
4. **Monitoring & response** — Snort + Zeek with OT rules, central logging, incident-response plan

**Verification results:** 6/7 attacks fully blocked (the 7th mitigated); 7/7 detected by the
monitoring stack (vs. 0 at baseline); average risk reduction of **−62%** (ISA/IEC 62443-3-2).

---

## Repository Structure

```
docs/        thesis, defense presentation, speaker script, technical documentation
plc/         pump_station.st — Structured Text program for OpenPLC
bridge/      modbus_bridge.py — bridge between GPIO and Modbus registers
sensors/     sensor test scripts
attacks/     scripts for the seven attacks (educational)
defense/     defensive configuration (nftables) and OpenPLC / Scada-LTS notes
evidence/    screenshots, pcap and data captured during the tests
VIDEOS.md    where to find the video demonstrations (not in the repo — see the file)
```

> **Note:** the documents in `docs/` (thesis, presentation, speaker script) are the original
> academic deliverables and are written in **Bulgarian**, as submitted to the academy.

Full assembly, wiring and startup instructions are in
[`docs/technical-documentation.md`](docs/technical-documentation.md).

## Technology Stack

Raspberry Pi 4/5 · OpenPLC Runtime v3 · Scada-LTS · Modbus/TCP (pymodbus) · Python 3 ·
Scapy · nmap · Wireshark/tcpdump · Snort · Zeek · nftables · Kali Linux

## Standards & Frameworks

MITRE ATT&CK for ICS · ISA/IEC 62443 · NIST SP 800-82 Rev.3 · NIS2

## License

The code is released under the **MIT License** (see [`LICENSE`](LICENSE)). The thesis,
presentation and documentation in `docs/` are original authored content — if you use them,
please cite the author.
