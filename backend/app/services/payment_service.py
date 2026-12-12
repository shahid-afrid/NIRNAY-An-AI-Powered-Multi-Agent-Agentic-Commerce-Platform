"""The sandbox payment provider.

It stands in for a payment gateway's test mode. It is given an amount and, for testing, the outcome
to simulate. It never receives card numbers, CVVs, UPI ids or bank details, so none can be stored
or leaked. No money moves.
"""

import secrets
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

SimulatedOutcome = Literal["success", "decline"]


@dataclass(frozen=True)
class PaymentResult:
    status: Literal["succeeded", "failed"]
    reference: str
    failure_reason: str | None = None


class SandboxPaymentProvider:
    name = "sandbox"

    def charge(self, amount: Decimal, simulate: SimulatedOutcome = "success") -> PaymentResult:
        reference = f"SBX-{secrets.token_hex(6).upper()}"
        if simulate == "decline":
            return PaymentResult("failed", reference, "Declined by the sandbox (simulated). No money moved.")
        return PaymentResult("succeeded", reference)
