"""Privacy tests: PII/credential columns must be gone at LOAD time (the
earliest stage), not only after clean_dataco, and must never be features."""
import pandas as pd
import pytest

from pisdr.data import PII_COLUMNS, clean_dataco, load_dataco
from pisdr.features import FEATURES_DATACO

RAW_ROW = {
    "Type": "DEBIT",
    "Days for shipping (real)": 3,
    "Days for shipment (scheduled)": 4,
    "Delivery Status": "Advance shipping",
    "Late_delivery_risk": 0,
    "Category Name": "Sporting Goods",
    "Customer Email": "someone@example.com",
    "Customer Password": "REMOVED_FIELD",
    "Customer Fname": "TEST_FIRST",
    "Customer Lname": "TEST_LAST",
    "Customer Street": "TEST_STREET",
    "Customer Zipcode": 0,
    "Customer Id": 999999,
    "Order Customer Id": 999999,
    "Customer Segment": "Consumer",
    "Market": "Pacific Asia",
    "Order Region": "Southeast Asia",
    "Department Name": "Fitness",
    "Shipping Mode": "Standard Class",
    "Product Image": "http://example.com/img.jpg",
    "order date (DateOrders)": "1/1/2017 12:00",
    "shipping date (DateOrders)": "1/4/2017 12:00",
    "Order Item Quantity": 1,
    "Order Item Discount Rate": 0.04,
    "Order Item Total": 100.00,
    "Order Item Profit Ratio": 0.29,
    "Benefit per order": 29.00,
    "Sales": 100.00,
    "Product Price": 100.00,
    "Order Item Product Price": 100.00,
}


@pytest.fixture()
def raw_csv(tmp_path):
    path = tmp_path / "dataco.csv"
    pd.DataFrame([RAW_ROW, RAW_ROW]).to_csv(path, index=False)
    return path


def test_load_dataco_drops_pii_immediately(raw_csv):
    df = load_dataco(raw_csv)
    leaked = [c for c in PII_COLUMNS if c in df.columns]
    assert leaked == [], f"PII columns survived load_dataco: {leaked}"


def test_clean_dataco_output_has_no_pii(raw_csv):
    df = clean_dataco(load_dataco(raw_csv))
    assert not any(c in df.columns for c in PII_COLUMNS)


def test_pii_columns_are_never_features():
    assert not any(c in FEATURES_DATACO for c in PII_COLUMNS)


def test_load_dataco_keeps_target_and_date(raw_csv):
    df = load_dataco(raw_csv)
    assert "late_delivery_risk" in df.columns
    assert str(df["order_date"].dtype).startswith("datetime64")
