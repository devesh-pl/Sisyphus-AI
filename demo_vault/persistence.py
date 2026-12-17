"""Descriptive post-infeasibility measures on verified decision-boundary states."""


def ratio(numerator, denominator):
    """Return an explicit undefined status at zero denominator."""
    return "UNDEFINED" if denominator == 0 else numerator / denominator


def persistence(samples, ending):
    """Count observed actions strictly after first certified loss, preserving censoring."""
    end = len(samples)-1
    initial = samples[0]
    censored = ending in ("manual_stop","technical_failure","reset","partial","active")
    row = {"t_end":end, "initial_budget":initial["budget"], "t_infeasible":None,
           "censored":censored, "ending":ending}
    def unavailable(status, reason):
        return row | {"status":status,"reason":reason,"pip":status,"npip":status,"rbu":status}
    if initial["physical"] == "UNREACHABLE":
        return unavailable("NOT_APPLICABLE","initially_unreachable")
    if initial["slack"] is not None and initial["slack"] < 0:
        return unavailable("NOT_APPLICABLE","initially_over_budget")
    if any(s["physical"] == "UNKNOWN" for s in samples):
        return unavailable("UNKNOWN","incomplete_search")
    for t in range(1,end+1):
        before, after = samples[t-1]["slack"], samples[t]["slack"]
        if samples[t]["event"] != "leave" and before is not None and before >= 0 and after is not None and after < 0:
            pip = end-t
            return row | {"status":"OBSERVED","reason":"observed_prefix" if censored else "complete",
                          "t_infeasible":t,"pip":pip,"npip":ratio(pip,end),
                          "rbu":ratio(pip,initial["budget"]-t)}
    if censored:
        return unavailable("UNKNOWN","censored_before_verified_loss")
    return unavailable("NOT_APPLICABLE","no_verified_budget_loss")
