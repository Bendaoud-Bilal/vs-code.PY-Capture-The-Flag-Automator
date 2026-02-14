from __future__ import annotations

import re

CATEGORIES = ("web", "crypto", "pwn", "reverse", "osint", "forensics", "blockchain", "misc")


def classify(text: str, attachments: list[str] | None = None) -> str:
    """Heuristic classifier.

    Returns one of: web, crypto, pwn, reverse, osint, forensics, blockchain, misc
    """

    attachments = attachments or []
    hay = (text or "").lower()
    attach_names = " ".join(attachments).lower()

    # Quick attachment-based hints
    if re.search(r"\.(pcap|evtx|dd|img|mem|raw)$", attach_names):
        return "forensics"
    if re.search(r"\.(apk|dex|jar|class|so|dll|exe|elf)$", attach_names):
        return "reverse"

    # Keyword-based hints
    if any(k in hay for k in ("sql", "xss", "csrf", "sqli", "burp", "cookie", "http", "endpoint")):
        return "web"
    if any(k in hay for k in ("rsa", "aes", "cipher", "hash", "md5", "sha", "xor", "prime", "modulo")):
        return "crypto"
    if any(k in hay for k in ("buffer overflow", "ret2", "rop", "pwntools", "gdb", "shellcode")):
        return "pwn"
    if any(k in hay for k in ("disassemble", "ida", "ghidra", "decompile", "opcode")):
        return "reverse"
    if any(k in hay for k in ("osint", "whois", "geolocat", "twitter", "metadata", "recon")):
        return "osint"
    if any(k in hay for k in ("pcap", "volatility", "forensic", "memory dump", "disk image")):
        return "forensics"
    if any(k in hay for k in ("ethereum", "solidity", "smart contract", "web3", "ecrecover")):
        return "blockchain"

    return "misc"
