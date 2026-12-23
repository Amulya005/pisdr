"""Score booking-time requests using one trusted PISDR artifact per batch."""
from pisdr.api import ShipmentRequest
from pisdr.artifact import load_artifact
from pisdr.features import dataco_feature_frame
from pisdr.recovery import plan, probability
from pisdr.uncertainty import classify_sets


def recommend(rows, *, directory, slots, budget, objective="net"):
    """rows pairs each Offer with its own raw DataCo booking. No positional joins."""
    offers, records, ids = [], [], set()
    for quote, booking in rows:
        if quote.shipment in ids:
            raise ValueError("Duplicate shipment ID")
        request = ShipmentRequest.model_validate(booking)
        if request.quantity != quote.units:
            raise ValueError("Quote and booking quantities disagree")
        records.append(request.model_dump(mode="json", by_alias=True))
        ids.add(quote.shipment)
        offers.append(quote)
    if not offers:
        raise ValueError("Empty batch")
    bundle, metadata = load_artifact(directory, expected_schema_version=1)
    probabilities = bundle["model"].predict_proba(dataco_feature_frame(records))[:, 1]
    labels = classify_sets(probabilities, float(bundle["conformal_q"]))
    predictions = {
        o.shipment: {"late_probability": probability(float(p)), "prediction_set": str(label)}
        for o, p, label in zip(offers, probabilities, labels, strict=True)
    }
    decision = plan(offers, predictions, slots=slots, budget=budget, objective=objective)
    return {"model": metadata["model_name"], "predictions": predictions, "decision": decision}
