from pathlib import Path
from typing import Type
import pandas as pd
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
ORDERS_PATH = ROOT / "data" / "order_details.csv"

PUBLIC_FIELDS = [
    "order_id", "customer_name", "delivery_city", "product", "quantity",
    "order_total_pkr", "payment_method", "payment_status", "order_status",
    "order_date", "estimated_delivery_date", "tracking_number",
    "shipping_method", "delivered_date", "return_refund_status"
]

def lookup_order(order_id: str, email: str = "", phone: str = "") -> str:
    if not order_id.strip():
        return "Please provide an order ID."
    if not email.strip() and not phone.strip():
        return (
            "VERIFICATION_REQUIRED: Ask the customer for the registered email "
            "or registered phone number before disclosing order information."
        )
    if not ORDERS_PATH.is_file():
        return "Order database unavailable. Escalate this issue."

    try:
        df = pd.read_csv(ORDERS_PATH, dtype=str).fillna("")
        required = {"order_id", "registered_email", "registered_phone"}
        if not required.issubset(df.columns):
            return "Order database is missing required verification columns."

        matches = df[
            df["order_id"].str.strip().str.casefold()
            == order_id.strip().casefold()
        ]
        if matches.empty:
            return "No order was found with that order ID."

        row = matches.iloc[0]
        supplied_email = email.strip().casefold()
        registered_email = row["registered_email"].strip().casefold()
        supplied_phone = "".join(phone.split())
        registered_phone = "".join(row["registered_phone"].split())

        email_ok = bool(supplied_email) and supplied_email == registered_email
        phone_ok = bool(supplied_phone) and supplied_phone == registered_phone

        if not (email_ok or phone_ok):
            return (
                "VERIFICATION_FAILED: The supplied email/phone did not match "
                "the order record. Do not disclose any order details. Offer "
                "human support if the customer cannot verify."
            )

        # Never return registered contact fields or internal_note.
        safe = {field: row.get(field, "") for field in PUBLIC_FIELDS if field in df.columns}
        details = "\n".join(
            f"{key}: {value}" for key, value in safe.items() if str(value).strip()
        )
        return "IDENTITY_VERIFIED. Customer-facing order details:\n" + details
    except Exception as exc:
        return f"Order lookup error: {type(exc).__name__}: {exc}"

class OrderInput(BaseModel):
    order_id: str = Field(..., description="Customer's ShopEase order ID.")
    email: str = Field("", description="Registered email supplied by customer, if available.")
    phone: str = Field("", description="Registered phone supplied by customer, if available.")

class OrderLookupTool(BaseTool):
    name: str = "Order Details Lookup"
    description: str = (
        "Look up a ShopEase order. Requires order ID and at least one registered "
        "email or phone for verification. Never disclose data if verification fails. "
        "Never reveal internal_note or registered contact details."
    )
    args_schema: Type[BaseModel] = OrderInput

    def _run(self, order_id: str, email: str = "", phone: str = "") -> str:
        return lookup_order(order_id, email, phone)

order_lookup_tool = OrderLookupTool()
