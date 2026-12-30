"""Failure classes: the whole evidence assumption of the method (plan v2, Section 6.2).

A transport signal is classified once, here, for the simulator, the live lane and the agent
lane alike. FAILPRE proves that the payload never left; UNKNOWN proves nothing. The soundness
conditions are recorded as constants so the manifest can state them.
"""
from __future__ import annotations

OK = "OK"
FAILPRE = "FAILPRE"
UNKNOWN = "UNKNOWN"

FAILPRE_SIGNALS = ("dns_failure", "connection_refused", "connect_timeout", "tls_handshake_failure",
                   "pre_write_exception")
UNKNOWN_SIGNALS = ("read_timeout", "reset_after_write", "gateway_502", "gateway_503", "gateway_504", "no_reply")
OK_SIGNALS = ("reply",)

# soundness conditions (plan v2, Section 6.2): stated here, asserted by the dispatcher
RESERVE_BEFORE_WRITE = True        # the ledger reservation precedes the socket write
EARLY_DATA_DISABLED = True         # the dispatcher never sends TLS 0-RTT data
DEDUP_DOES_NOT_REDUCE_LOGS = True  # a deduplicating provider has still read the request


def classify(signal: str) -> str:
    if signal in OK_SIGNALS:
        return OK
    if signal in FAILPRE_SIGNALS:
        if signal == "tls_handshake_failure" and not EARLY_DATA_DISABLED:
            return UNKNOWN
        return FAILPRE
    if signal in UNKNOWN_SIGNALS:
        return UNKNOWN
    raise ValueError(f"unknown transport signal {signal!r}")


def proves_non_receipt(signal: str) -> bool:
    return classify(signal) == FAILPRE
