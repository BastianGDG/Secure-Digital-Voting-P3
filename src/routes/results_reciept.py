from flask import Blueprint, render_template
from config import limiter
from tools import parties, abbreviations
from tally import count

results_reciept_bp = Blueprint("results_reciept", __name__)

@results_reciept_bp.get("/reciept")
@limiter.limit("10 per minute")
def confirmation():
    return render_template(
        "confirmation.html"
    )

@results_reciept_bp.get("/results")
def results():
    result_party, result_member, party_sum = count()

    return render_template(
        "results.html",
        result_party = result_party,
        parties = parties,
        abbreviations = abbreviations,
        result_member = result_member,
        party_sum = party_sum
    )