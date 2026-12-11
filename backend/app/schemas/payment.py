from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import LedgerEntryType, PaymentStatus, ReturnStatus


class PaymentLedgerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    order_id: str
    entry_type: LedgerEntryType
    amount_inr: Decimal
    note: str | None
    created_by_user_id: str
    created_at: datetime


class OrderPaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    order_id: str
    payment_status: PaymentStatus
    subtotal_inr: Decimal
    return_status: ReturnStatus
    return_reason: str | None
    return_admin_note: str | None
    ledger_entries: list[PaymentLedgerRead]


class ReturnRequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=1, max_length=2000)

    @field_validator("reason")
    @classmethod
    def strip_reason(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Return reason cannot be blank")
        return value


class ReturnDecisionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal[ReturnStatus.APPROVED, ReturnStatus.REJECTED]
    admin_note: str | None = Field(default=None, max_length=2000)


class ReturnDecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["approve", "reject"]
    admin_note: str | None = Field(default=None, max_length=2000)
