from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class PaymentEvent:
    reference: str
    status: str  # "paid" | "failed"
    provider_payment_id: str | None = None


class PaymentProvider(ABC):
    name: str

    @abstractmethod
    def create_checkout(self, payment) -> str:
        """Create a payment session at the provider; return the URL the user is sent to."""

    @abstractmethod
    def parse_webhook(self, request) -> PaymentEvent:
        """Verify the provider's callback signature and normalize it. Raise ApiError if invalid."""
