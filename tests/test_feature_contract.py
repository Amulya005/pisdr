"""Feature-contract tests: training and inference share ONE schema.
dataco_feature_frame is the single builder both sides use."""
import pandas as pd
import pytest

from pisdr.features import (DATACO_INPUT_FIELDS, FEATURES_DATACO,
                            dataco_feature_frame)

RECORD = {
    "order_date": "2017-06-15",
    "Days for shipment (scheduled)": 4,
    "Order Item Quantity": 2,
    "Order Item Discount Rate": 0.1,
    "Order Item Total": 120.5,
    "Product Price": 60.25,
    "Type": "DEBIT",
    "Shipping Mode": "Standard Class",
    "Customer Segment": "Consumer",
    "Market": "Europe",
    "Order Region": "Northern Europe",
    "Category Name": "Sporting Goods",
    "Department Name": "Fitness",
}


def test_frame_columns_match_training_contract_exactly():
    X = dataco_feature_frame(RECORD)
    assert list(X.columns) == FEATURES_DATACO


def test_time_features_derived_from_order_date():
    X = dataco_feature_frame(RECORD)
    assert X.iloc[0]["month"] == 6
    assert X.iloc[0]["dow"] == pd.Timestamp("2017-06-15").day_of_week


def test_missing_field_raises_with_field_name():
    bad = {k: v for k, v in RECORD.items() if k != "Market"}
    with pytest.raises(ValueError, match="Market"):
        dataco_feature_frame(bad)


def test_batch_records():
    X = dataco_feature_frame([RECORD, RECORD])
    assert len(X) == 2


def test_empty_records_raise():
    with pytest.raises(ValueError):
        dataco_feature_frame([])


def test_input_fields_cover_frame_inputs():
    # Every model feature is either a raw input field or derived
    # (month/dow from order_date) - nothing else may be required.
    derived = {"month", "dow"}
    assert set(FEATURES_DATACO) <= set(DATACO_INPUT_FIELDS) | derived
